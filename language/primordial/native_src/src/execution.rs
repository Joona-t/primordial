// SPDX-License-Identifier: AGPL-3.0-or-later
//! Runtime helpers called by direct generated Rust code, never an AST evaluator.
use crate::{
    diagnostic::{fail_at, Diagnostic, NResult},
    ir::Span,
    types::Type,
    value::{
        self, as_bool, as_i64, as_list, as_text, boolean, integer, tagged, text, ListBuilder, Val,
        Value,
    },
    verify::VerifiedProgram,
};
use serde_json::{json, Map as JsonMap, Value as Json};
use std::collections::{BTreeMap, HashMap};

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
    /// One unit of fuel per evaluated node and per function entry, exactly as the reference
    /// spends it; `#[inline]` because the runtime crate is linked without LTO and this is
    /// called at every node of generated code.
    #[inline]
    pub fn spend(&mut self, at: &Span) -> NResult<()> {
        if self.fuel == 0 {
            return fail_at("E_BUDGET", "Evaluation fuel exhausted", at);
        }
        self.fuel -= 1;
        Ok(())
    }
    #[inline]
    pub fn enter(&mut self, depth: usize, at: &Span) -> NResult<()> {
        if depth > self.max_depth {
            return fail_at("E_RECURSION", "Function recursion limit exceeded", at);
        }
        self.spend(at)
    }
    /// Direct host invocation from typed generated code without `Val` boxing.
    pub fn invoke_host_json(
        &mut self,
        name: &str,
        args: &[Json],
        at: &Span,
        address: &Frame,
        effects: &[&str],
    ) -> NResult<Json> {
        let host = self.host.as_deref_mut().ok_or_else(|| {
            Diagnostic::new(
                "E_HOST_REQUIRED",
                format!("{name} requires a granted host runtime"),
            )
            .at(at)
        })?;
        let effs: Vec<String> = effects.iter().map(|s| (*s).to_string()).collect();
        host.invoke(name, args, &address.render(), &effs)
    }
    pub fn intrinsic(
        &mut self,
        name: &str,
        args: &[Val],
        tas: &[Type],
        result: &Type,
        at: &Span,
        address: &Frame,
        effects: &[String],
    ) -> NResult<Val> {
        let val = match name {
            "text_len" => integer(crate::typed::text_len(as_text(&args[0]))),
            "text_concat" => Value::Text(crate::typed::text_concat(
                value::as_text_value(&args[0]),
                value::as_text_value(&args[1]),
                at,
            )?),
            "text_contains" => boolean(crate::typed::text_contains(
                value::as_text_value(&args[0]),
                value::as_text_value(&args[1]),
            )),
            "text_split" => {
                let source = value::as_text_value(&args[0]);
                let a = source.as_str();
                let sep = as_text(&args[1]);
                if sep.is_empty() {
                    return fail_at("E_ARGUMENT", "text_split separator cannot be empty", at);
                }
                // One pass: the pieces share the source buffer (no copy per piece) and the
                // 1 000 000-value bound is judged as the same count the reference judges.
                let mut pieces = ListBuilder::with_capacity(0);
                for piece in a.split(sep) {
                    if pieces.len() >= 1_000_000 {
                        return fail_at("E_VALUE_LIMIT", "Split exceeds1000000 values", at);
                    }
                    pieces.push(Value::Text(source.piece(piece)));
                }
                pieces.finish()
            }
            "text_join" => {
                let xs = as_list(&args[0]).slice();
                let sep = as_text(&args[1]);
                // Byte total first (scalars never outnumber bytes); the exact scalar count,
                // with the reference's running check, only when the bytes exceed the bound.
                let bytes = xs.len().saturating_sub(1) * sep.len()
                    + xs.iter().map(|x| as_text(x).len()).sum::<usize>();
                if bytes > 16 * 1048576 {
                    let mut size = xs.len().saturating_sub(1) * sep.chars().count();
                    for x in xs {
                        size += as_text(x).chars().count();
                        if size > 16 * 1048576 {
                            return fail_at(
                                "E_VALUE_LIMIT",
                                "Joined text exceeds16Mi characters",
                                at,
                            );
                        }
                    }
                }
                let mut out = String::with_capacity(bytes);
                for (i, x) in xs.iter().enumerate() {
                    if i > 0 {
                        out.push_str(sep);
                    }
                    out.push_str(as_text(x));
                }
                text(out)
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
                let mut out = ListBuilder::with_capacity(xs.len() + 1);
                out.extend_from_slice(xs);
                out.push(args[1].clone());
                out.finish()
            }
            "list_concat" => {
                let a = as_list(&args[0]).slice();
                let b = as_list(&args[1]).slice();
                if a.len() + b.len() > 1_000_000 {
                    return fail_at("E_VALUE_LIMIT", "List exceeds1000000 values", at);
                }
                let mut out = ListBuilder::with_capacity(a.len() + b.len());
                out.extend_from_slice(a);
                out.extend_from_slice(b);
                out.finish()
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
            "list_range" => {
                let start = as_i64(&args[0]);
                let end = as_i64(&args[1]);
                if end <= start {
                    ListBuilder::with_capacity(0).finish()
                } else {
                    let count = (end as i128) - (start as i128);
                    if count > 1_000_000 {
                        return fail_at("E_VALUE_LIMIT", "List exceeds1000000 values", at);
                    }
                    let mut out = ListBuilder::with_capacity(count as usize);
                    let mut cur = start;
                    while cur < end {
                        out.push(integer(cur));
                        cur += 1;
                    }
                    out.finish()
                }
            }
            "state_available" => {
                let wanted = [
                    ("knowledge", "Known"),
                    ("storage", "Resident"),
                    ("access", "Allowed"),
                ];
                boolean(wanted.iter().all(|(key,tag)|matches!(&value::field(&args[0],key),Value::Union(u) if u.tag==*tag)))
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
                            if let Value::Union(u) = &val {
                                order.iter().position(|x| *x == u.tag).unwrap()
                            } else {
                                unreachable!()
                            }
                        })
                        .max()
                        .unwrap();
                    fields.insert(
                        std::sync::Arc::<str>::from(key),
                        tagged(Type::simple(ty), order[rank], vec![]),
                    );
                }
                value::record(Type::simple("State"), fields)
            }
            "state_join_all" => {
                let xs = as_list(&args[0]).slice();
                let mut fields = BTreeMap::new();
                for (key, ty, order) in [
                    ("knowledge", "Knowledge", ["Known", "Unknown", "Invalid"].as_slice()),
                    ("storage", "Storage", ["Resident", "Recoverable", "Missing"].as_slice()),
                    ("access", "Access", ["Allowed", "Withheld"].as_slice()),
                ] {
                    let rank = xs
                        .iter()
                        .map(|arg| {
                            let val = value::field(arg, key);
                            if let Value::Union(u) = &val {
                                order.iter().position(|x| *x == u.tag).unwrap()
                            } else {
                                unreachable!()
                            }
                        })
                        .max()
                        .unwrap_or(0);
                    fields.insert(
                        std::sync::Arc::<str>::from(key),
                        tagged(Type::simple(ty), order[rank], vec![]),
                    );
                }
                value::record(Type::simple("State"), fields)
            }
            "state_merge" => {
                let mut fields = BTreeMap::new();
                for (key, ty, order) in [
                    ("knowledge", "Knowledge", ["Unknown", "Known", "Invalid"].as_slice()),
                    ("storage", "Storage", ["Missing", "Recoverable", "Resident"].as_slice()),
                    ("access", "Access", ["Allowed", "Withheld"].as_slice()),
                ] {
                    let rank = args
                        .iter()
                        .map(|arg| {
                            let val = value::field(arg, key);
                            if let Value::Union(u) = &val {
                                order.iter().position(|x| *x == u.tag).unwrap()
                            } else {
                                unreachable!()
                            }
                        })
                        .max()
                        .unwrap();
                    fields.insert(
                        std::sync::Arc::<str>::from(key),
                        tagged(Type::simple(ty), order[rank], vec![]),
                    );
                }
                value::record(Type::simple("State"), fields)
            }
            "state_merge_all" => {
                let xs = as_list(&args[0]).slice();
                let mut fields = BTreeMap::new();
                for (key, ty, order) in [
                    ("knowledge", "Knowledge", ["Unknown", "Known", "Invalid"].as_slice()),
                    ("storage", "Storage", ["Missing", "Recoverable", "Resident"].as_slice()),
                    ("access", "Access", ["Allowed", "Withheld"].as_slice()),
                ] {
                    let rank = xs
                        .iter()
                        .map(|arg| {
                            let val = value::field(arg, key);
                            if let Value::Union(u) = &val {
                                order.iter().position(|x| *x == u.tag).unwrap()
                            } else {
                                unreachable!()
                            }
                        })
                        .max()
                        .unwrap_or(0);
                    fields.insert(
                        std::sync::Arc::<str>::from(key),
                        tagged(Type::simple(ty), order[rank], vec![]),
                    );
                }
                value::record(Type::simple("State"), fields)
            }
            _ => {
                let host = self.host.as_deref_mut().ok_or_else(|| {
                    Diagnostic::new(
                        "E_HOST_REQUIRED",
                        format!("{name} requires a granted host runtime"),
                    )
                    .at(at)
                })?;
                // The event address is rendered only here, where a host reads it; a pure
                // program never pays for the string (design/native-performance.md).
                let mut jargs: Vec<Json> = args.iter().map(value::to_json).collect();
                if matches!(name, "derive_typed" | "derive_typed_on") {
                    let spec = build_type_spec(&tas[0], self.program, at, false)?;
                    jargs.push(spec);
                } else if matches!(
                    name,
                    "board_post"
                        | "board_read"
                        | "board_wait"
                        | "await_child"
                        | "await_all"
                        | "await_any"
                        | "cancel_task"
                        | "cancel_all"
                ) {
                    let spec = build_type_spec(&tas[0], self.program, at, true)?;
                    jargs.push(spec);
                }
                let result_json = host.invoke(name, &jargs, &address.render(), effects)?;
                value::from_json(&result_json, result, self.program, at, 0, true)?
            }
        };
        value::validate(&val, result, self.program, at, 0)?;
        Ok(val)
    }
}

/// Build the canonical self-contained TypeSpec JSON descriptor, matching Python
/// `general/evaluator.py::build_type_spec` byte-for-byte.
pub fn build_type_spec(
    ty: &Type,
    program: &VerifiedProgram,
    at: &Span,
    allow_durable_handles: bool,
) -> NResult<Json> {
    fn walk(
        t: &Type,
        program: &VerifiedProgram,
        defs: &mut JsonMap<String, Json>,
        at: &Span,
        allow_durable_handles: bool,
        depth: usize,
    ) -> NResult<Json> {
        if depth > 128 {
            return fail_at("E_LIMIT", "Type specification nesting exceeds limit", at);
        }
        if matches!(t.name.as_str(), "Artifact" | "Recovery" | "Receipt" | "Child") {
            if allow_durable_handles && t.name != "Child" {
                return Ok(json!({"opaque": t.to_string()}));
            }
            let msg = if allow_durable_handles {
                "Child handles cannot cross task/board boundaries"
            } else {
                "Model result type cannot contain opaque handles"
            };
            return fail_at("E_TYPE", msg, at);
        }
        if matches!(t.name.as_str(), "I64" | "Bool" | "Text" | "Unit") {
            return Ok(json!(t.name));
        }
        if t.name == "List" {
            let elem = walk(&t.args[0], program, defs, at, allow_durable_handles, depth + 1)?;
            return Ok(json!({"list": elem}));
        }
        let decl = program.types.get(&t.name).ok_or_else(|| {
            Diagnostic::new("E_TYPE", format!("Unsupported model result type {t}")).at(at)
        })?;
        let key = t.to_string();
        if !defs.contains_key(&key) {
            defs.insert(key.clone(), Json::Null);
            let sub: HashMap<String, Type> = decl
                .type_params
                .iter()
                .cloned()
                .zip(t.args.iter().cloned())
                .collect();
            let def = if decl.kind == "record" {
                let mut fields = Vec::with_capacity(decl.members.len());
                for m in &decl.members {
                    let ft = m.ty.as_ref().unwrap().substitute(&sub);
                    fields.push(json!([
                        m.name,
                        walk(&ft, program, defs, at, allow_durable_handles, depth + 1)?
                    ]));
                }
                json!({"kind": "record", "fields": fields})
            } else {
                let mut variants = Vec::with_capacity(decl.members.len());
                for m in &decl.members {
                    let mut ps = Vec::new();
                    for pt in m.payload.as_ref().unwrap() {
                        ps.push(walk(
                            &pt.substitute(&sub),
                            program,
                            defs,
                            at,
                            allow_durable_handles,
                            depth + 1,
                        )?);
                    }
                    variants.push(json!([m.name, ps]));
                }
                json!({"kind": "union", "variants": variants})
            };
            defs.insert(key.clone(), def);
        }
        Ok(json!({"ref": key}))
    }
    let mut defs = JsonMap::new();
    let root = walk(ty, program, &mut defs, at, allow_durable_handles, 0)?;
    Ok(json!({"defs": Json::Object(defs), "root": root, "type": ty.to_string()}))
}
pub enum Frame<'a> {
    Root(&'a str),
    ChildRoot(&'a str),
    Call {
        parent: &'a Frame<'a>,
        at: &'a Span,
        n: usize,
    },
}
impl Frame<'_> {
    pub fn render(&self) -> String {
        let mut out = String::new();
        self.write(&mut out);
        out
    }
    fn write(&self, out: &mut String) {
        match self {
            Frame::Root(name) => {
                out.push_str("entry:");
                out.push_str(name);
            }
            Frame::ChildRoot(prefix) => {
                out.push_str(prefix);
            }
            Frame::Call { parent, at, n } => {
                parent.write(out);
                use std::fmt::Write;
                write!(out, "/{}:{}:{}", at.module, at.offset, n).unwrap();
            }
        }
    }
}
/// The checked unary operators of the language, as an enum so generated code names the
/// operation itself instead of handing the runtime a string to compare at run time.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum UnOp {
    Not,
    Neg,
}
/// The checked binary operators (`&&`/`||` are branches in generated code, not calls).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum BinOp {
    Add,
    Sub,
    Mul,
    Div,
    Rem,
    Eq,
    Ne,
    Lt,
    Le,
    Gt,
    Ge,
}
#[inline]
pub fn unary(op: UnOp, a: &Val, at: &Span) -> NResult<Val> {
    match op {
        UnOp::Not => Ok(boolean(!as_bool(a))),
        UnOp::Neg => as_i64(a).checked_neg().map(integer).ok_or_else(|| {
            Diagnostic::new("E_OVERFLOW", "Checked I64 arithmetic overflow")
                .at(at)
                .into()
        }),
    }
}
#[inline]
pub fn binary(op: BinOp, a: &Val, b: &Val, at: &Span) -> NResult<Val> {
    if matches!(
        op,
        BinOp::Add | BinOp::Sub | BinOp::Mul | BinOp::Div | BinOp::Rem
    ) {
        let (x, y) = (as_i64(a), as_i64(b));
        let division = matches!(op, BinOp::Div | BinOp::Rem);
        if division && y == 0 {
            return fail_at("E_DIV_ZERO", "Division by zero", at);
        }
        let result = match op {
            BinOp::Add => x.checked_add(y),
            BinOp::Sub => x.checked_sub(y),
            BinOp::Mul => x.checked_mul(y),
            BinOp::Div => x.checked_div(y),
            BinOp::Rem => x.checked_rem(y),
            _ => unreachable!(),
        };
        return result.map(integer).ok_or_else(|| {
            Diagnostic::new(
                "E_OVERFLOW",
                if division {
                    "Checked I64 division overflow"
                } else {
                    "Checked I64 arithmetic overflow"
                },
            )
            .at(at)
            .into()
        });
    }
    let order = match (a, b) {
        (Value::I64(a), Value::I64(b)) => a.cmp(b),
        (Value::Bool(a), Value::Bool(b)) => a.cmp(b),
        // Byte order of UTF-8 is scalar order and byte equality is scalar equality.
        (Value::Text(a), Value::Text(b)) => a.as_str().as_bytes().cmp(b.as_str().as_bytes()),
        _ => unreachable!("verified comparable scalar"),
    };
    Ok(boolean(match op {
        BinOp::Eq => order.is_eq(),
        BinOp::Ne => !order.is_eq(),
        BinOp::Lt => order.is_lt(),
        BinOp::Le => !order.is_gt(),
        BinOp::Gt => order.is_gt(),
        BinOp::Ge => !order.is_lt(),
        _ => unreachable!("verified comparison"),
    }))
}
#[inline]
pub fn index(xs: &Val, n: &Val, at: &Span) -> NResult<Val> {
    let n = as_i64(n);
    let xs = as_list(xs).slice();
    if n < 0 || n as usize >= xs.len() {
        return fail_at("E_BOUNDS", "List index out of bounds", at);
    }
    Ok(xs[n as usize].clone())
}
