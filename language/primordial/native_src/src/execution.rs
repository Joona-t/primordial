// SPDX-License-Identifier: Apache-2.0
//! Runtime helpers called by direct generated Rust code, never an AST evaluator.
use crate::{
    diagnostic::{fail_at, Diagnostic, NResult},
    ir::Span,
    types::Type,
    value::{
        self, as_bool, as_i64, as_list, as_text, boolean, integer, list, tagged, text, Val, Value,
    },
    verify::VerifiedProgram,
};
use serde_json::Value as Json;
use std::{
    collections::{BTreeMap, HashMap},
    sync::Arc,
};

pub trait Host: Send {
    fn invoke(
        &mut self,
        op: &str,
        args: &[Json],
        address: &str,
        effects: &[String],
    ) -> NResult<Json>;
}
pub struct Context<'a> {
    pub program: &'a VerifiedProgram,
    pub fuel: u64,
    pub max_depth: usize,
    pub host: Option<&'a mut dyn Host>,
}
impl<'a> Context<'a> {
    pub fn new(
        program: &'a VerifiedProgram,
        fuel: u64,
        max_depth: usize,
        host: Option<&'a mut dyn Host>,
    ) -> NResult<Self> {
        if fuel == 0 || !(1..=256).contains(&max_depth) {
            return Err(
                Diagnostic::new("E_BUDGET", "Positive fuel and depth1..256 required").into(),
            );
        }
        Ok(Self {
            program,
            fuel,
            max_depth,
            host,
        })
    }
    pub fn spend(&mut self, at: &Span) -> NResult<()> {
        if self.fuel == 0 {
            return fail_at("E_BUDGET", "Evaluation fuel exhausted", at);
        }
        self.fuel -= 1;
        Ok(())
    }
    pub fn enter(&mut self, depth: usize, at: &Span) -> NResult<()> {
        if depth > self.max_depth {
            return fail_at("E_RECURSION", "Function recursion limit exceeded", at);
        }
        self.spend(at)
    }
    pub fn intrinsic(
        &mut self,
        name: &str,
        args: &[Val],
        _tas: &[Type],
        result: &Type,
        at: &Span,
        address: &str,
        effects: &[String],
    ) -> NResult<Val> {
        let val = match name {
            "text_len" => integer(as_text(&args[0]).chars().count() as i64),
            "text_concat" => {
                let a = as_text(&args[0]);
                let b = as_text(&args[1]);
                if a.chars().count() + b.chars().count() > 16 * 1048576 {
                    return fail_at(
                        "E_VALUE_LIMIT",
                        "Text allocation exceeds16Mi characters",
                        at,
                    );
                }
                text(format!("{a}{b}"))
            }
            "text_contains" => boolean(as_text(&args[0]).contains(as_text(&args[1]))),
            "text_split" => {
                let a = as_text(&args[0]);
                let sep = as_text(&args[1]);
                if sep.is_empty() {
                    return fail_at("E_ARGUMENT", "text_split separator cannot be empty", at);
                }
                if a.matches(sep).count() + 1 > 1_000_000 {
                    return fail_at("E_VALUE_LIMIT", "Split exceeds1000000 values", at);
                }
                list(a.split(sep).map(text).collect())
            }
            "text_join" => {
                let xs = as_list(&args[0]).slice();
                let sep = as_text(&args[1]);
                let mut size = xs.len().saturating_sub(1) * sep.chars().count();
                for x in xs {
                    size += as_text(x).chars().count();
                    if size > 16 * 1048576 {
                        return fail_at("E_VALUE_LIMIT", "Joined text exceeds16Mi characters", at);
                    }
                }
                text(xs.iter().map(as_text).collect::<Vec<_>>().join(sep))
            }
            "i64_text" => text(as_i64(&args[0]).to_string()),
            "parse_i64" => {
                let s = as_text(&args[0]);
                let digits = s.strip_prefix('-').unwrap_or(s);
                if s.len() > 20
                    || digits.is_empty()
                    || !digits.bytes().all(|c| c.is_ascii_digit())
                    || (digits.len() > 1 && digits.starts_with('0'))
                {
                    tagged(result.clone(), "Err", vec![text("Invalid I64 text")])
                } else {
                    match s.parse::<i64>() {
                        Ok(n) => tagged(result.clone(), "Ok", vec![integer(n)]),
                        Err(_) => tagged(result.clone(), "Err", vec![text("I64 overflow")]),
                    }
                }
            }
            "list_len" => integer(as_list(&args[0]).len as i64),
            "list_push" => {
                let xs = as_list(&args[0]).slice();
                if xs.len() >= 1_000_000 {
                    return fail_at("E_VALUE_LIMIT", "List exceeds1000000 values", at);
                }
                let mut out = xs.to_vec();
                out.push(args[1].clone());
                list(out)
            }
            "list_concat" => {
                let a = as_list(&args[0]).slice();
                let b = as_list(&args[1]).slice();
                if a.len() + b.len() > 1_000_000 {
                    return fail_at("E_VALUE_LIMIT", "List exceeds1000000 values", at);
                }
                let mut out = Vec::with_capacity(a.len() + b.len());
                out.extend_from_slice(a);
                out.extend_from_slice(b);
                list(out)
            }
            "list_get" => {
                let xs = as_list(&args[0]).slice();
                let n = as_i64(&args[1]);
                if n >= 0 && (n as usize) < xs.len() {
                    tagged(result.clone(), "Ok", vec![xs[n as usize].clone()])
                } else {
                    tagged(
                        result.clone(),
                        "Err",
                        vec![text("List index out of bounds")],
                    )
                }
            }
            "state_available" => {
                let wanted = [
                    ("knowledge", "Known"),
                    ("storage", "Resident"),
                    ("access", "Allowed"),
                ];
                boolean(wanted.iter().all(|(key,tag)|matches!(value::field(&args[0],key).as_ref(),Value::Union(_,actual,_) if actual==tag)))
            }
            "state_join" => {
                let mut fields = BTreeMap::new();
                for (key, ty, order) in [
                    (
                        "knowledge",
                        "Knowledge",
                        vec!["Known", "Unknown", "Invalid"],
                    ),
                    (
                        "storage",
                        "Storage",
                        vec!["Resident", "Recoverable", "Missing"],
                    ),
                    ("access", "Access", vec!["Allowed", "Withheld"]),
                ] {
                    let rank = args
                        .iter()
                        .map(|arg| {
                            let val = value::field(arg, key);
                            if let Value::Union(_, tag, _) = val.as_ref() {
                                order.iter().position(|x| x == tag).unwrap()
                            } else {
                                unreachable!()
                            }
                        })
                        .max()
                        .unwrap();
                    fields.insert(
                        key.to_string(),
                        tagged(Type::simple(ty), order[rank], vec![]),
                    );
                }
                Arc::new(Value::Record(Type::simple("State"), fields))
            }
            _ => {
                let host = self.host.as_deref_mut().ok_or_else(|| {
                    Diagnostic::new(
                        "E_HOST_REQUIRED",
                        format!("{name} requires a granted host runtime"),
                    )
                    .at(at)
                })?;
                let result_json = host.invoke(
                    name,
                    &args.iter().map(value::to_json).collect::<Vec<_>>(),
                    address,
                    effects,
                )?;
                value::from_json(&result_json, result, self.program, at, 0, true)?
            }
        };
        value::validate(&val, result, self.program, at, 0)?;
        Ok(val)
    }
}
pub fn address(path: &str, counts: &mut HashMap<String, usize>, at: &Span) -> String {
    let site = format!("{}:{}", at.module, at.offset);
    let n = counts.entry(site.clone()).or_insert(0);
    let result = format!("{path}/{site}:{n}");
    *n += 1;
    result
}
pub fn unary(op: &str, a: &Val, at: &Span) -> NResult<Val> {
    if op == "!" {
        Ok(boolean(!as_bool(a)))
    } else {
        as_i64(a).checked_neg().map(integer).ok_or_else(|| {
            Diagnostic::new("E_OVERFLOW", "Checked I64 arithmetic overflow")
                .at(at)
                .into()
        })
    }
}
pub fn binary(op: &str, a: &Val, b: &Val, at: &Span) -> NResult<Val> {
    if ["+", "-", "*", "/", "%"].contains(&op) {
        let (x, y) = (as_i64(a), as_i64(b));
        if (op == "/" || op == "%") && y == 0 {
            return fail_at("E_DIV_ZERO", "Division by zero", at);
        }
        let result = match op {
            "+" => x.checked_add(y),
            "-" => x.checked_sub(y),
            "*" => x.checked_mul(y),
            "/" => x.checked_div(y),
            "%" => x.checked_rem(y),
            _ => unreachable!(),
        };
        return result.map(integer).ok_or_else(|| {
            Diagnostic::new(
                "E_OVERFLOW",
                if op == "/" || op == "%" {
                    "Checked I64 division overflow"
                } else {
                    "Checked I64 arithmetic overflow"
                },
            )
            .at(at)
            .into()
        });
    }
    let order = match (a.as_ref(), b.as_ref()) {
        (Value::I64(a), Value::I64(b)) => a.cmp(b),
        (Value::Bool(a), Value::Bool(b)) => a.cmp(b),
        (Value::Text(a), Value::Text(b)) => a.chars().cmp(b.chars()),
        _ => unreachable!("verified comparable scalar"),
    };
    Ok(boolean(match op {
        "==" => order.is_eq(),
        "!=" => !order.is_eq(),
        "<" => order.is_lt(),
        "<=" => !order.is_gt(),
        ">" => order.is_gt(),
        ">=" => !order.is_lt(),
        _ => unreachable!("verified comparison"),
    }))
}
pub fn index(xs: &Val, n: &Val, at: &Span) -> NResult<Val> {
    let n = as_i64(n);
    let xs = as_list(xs).slice();
    if n < 0 || n as usize >= xs.len() {
        return fail_at("E_BOUNDS", "List index out of bounds", at);
    }
    Ok(xs[n as usize].clone())
}
