// SPDX-License-Identifier: Apache-2.0
use crate::types::Type;
use serde_json::{json, Value as Json};
use std::{collections::BTreeMap, sync::Arc};

pub type Val = Arc<Value>;
#[derive(Clone, Debug)]
pub struct ListValue {
    pub values: Arc<Vec<Val>>,
    pub start: usize,
    pub len: usize,
}
impl ListValue {
    pub fn new(values: Vec<Val>) -> Self {
        Self {
            len: values.len(),
            values: Arc::new(values),
            start: 0,
        }
    }
    pub fn slice(&self) -> &[Val] {
        &self.values[self.start..self.start + self.len]
    }
    pub fn tail(&self) -> Self {
        Self {
            values: self.values.clone(),
            start: self.start + 1,
            len: self.len - 1,
        }
    }
}
#[derive(Clone, Debug)]
pub enum Value {
    I64(i64),
    Bool(bool),
    Text(Arc<str>),
    Unit,
    List(ListValue),
    Record(Type, BTreeMap<String, Val>),
    Union(Type, String, Vec<Val>),
    Opaque(Type, String),
}
pub fn integer(n: i64) -> Val {
    Arc::new(Value::I64(n))
}
pub fn boolean(b: bool) -> Val {
    Arc::new(Value::Bool(b))
}
pub fn text(s: impl AsRef<str>) -> Val {
    Arc::new(Value::Text(Arc::from(s.as_ref())))
}
pub fn unit() -> Val {
    Arc::new(Value::Unit)
}
pub fn list(xs: Vec<Val>) -> Val {
    Arc::new(Value::List(ListValue::new(xs)))
}
pub fn tagged(ty: Type, tag: &str, values: Vec<Val>) -> Val {
    Arc::new(Value::Union(ty, tag.into(), values))
}
pub fn to_json(value: &Val) -> Json {
    match value.as_ref() {
        Value::I64(n) => json!(n),
        Value::Bool(b) => json!(b),
        Value::Text(s) => json!(s.as_ref()),
        Value::Unit => Json::Null,
        Value::List(xs) => Json::Array(xs.slice().iter().map(to_json).collect()),
        Value::Record(ty, fields) => {
            json!({"$type":ty.to_string(),"fields":fields.iter().map(|(k,v)|(k.clone(),to_json(v))).collect::<BTreeMap<_,_>>()})
        }
        Value::Union(ty, tag, values) => {
            json!({"$type":ty.to_string(),"tag":tag,"values":values.iter().map(to_json).collect::<Vec<_>>()})
        }
        Value::Opaque(ty, id) => json!({"$opaque":ty.to_string(),"id":id}),
    }
}

use crate::{
    diagnostic::{fail_at, Diagnostic, NResult},
    ir::Span,
    verify::VerifiedProgram,
};
fn input_error<T>(ty: &Type, at: &Span) -> NResult<T> {
    fail_at(
        "E_INPUT_TYPE",
        format!("Runtime value does not match {ty}"),
        at,
    )
}
fn fields_equal(value: &Json, names: &[&str]) -> bool {
    value
        .as_object()
        .is_some_and(|o| o.len() == names.len() && names.iter().all(|k| o.contains_key(*k)))
}
pub fn from_json(
    value: &Json,
    ty: &Type,
    program: &VerifiedProgram,
    at: &Span,
    depth: usize,
    allow_opaque: bool,
) -> NResult<Val> {
    if depth > 128 {
        return fail_at("E_VALUE_LIMIT", "Runtime value nesting exceeds128", at);
    }
    let result = match ty.name.as_str() {
        "I64" => value.as_i64().map(integer),
        "Bool" => value.as_bool().map(boolean),
        "Text" => {
            if let Some(s) = value.as_str() {
                if s.len() > 16 * 1048576 {
                    return fail_at("E_VALUE_LIMIT", "Text exceeds16MiB", at);
                }
                Some(text(s))
            } else {
                None
            }
        }
        "Unit" => value.is_null().then(unit),
        "List" => {
            if let Some(xs) = value.as_array() {
                if xs.len() > 1_000_000 {
                    return fail_at("E_VALUE_LIMIT", "List exceeds1000000 values", at);
                }
                Some(list(
                    xs.iter()
                        .map(|v| from_json(v, &ty.args[0], program, at, depth + 1, allow_opaque))
                        .collect::<NResult<_>>()?,
                ))
            } else {
                None
            }
        }
        "Artifact" | "Recovery" | "Receipt" | "Child" => {
            if !allow_opaque {
                return fail_at(
                    "E_INPUT_OPAQUE",
                    "Opaque handles cannot be supplied as program inputs",
                    at,
                );
            }
            if fields_equal(value, &["$opaque", "id"])
                && value["$opaque"].as_str() == Some(&ty.to_string())
            {
                value["id"]
                    .as_str()
                    .map(|s| Arc::new(Value::Opaque(ty.clone(), s.into())))
            } else {
                None
            }
        }
        _ => {
            if let Some(decl) = program.types.get(&ty.name) {
                if value["$type"].as_str() != Some(&ty.to_string()) {
                    None
                } else {
                    let sub = decl
                        .type_params
                        .iter()
                        .cloned()
                        .zip(ty.args.iter().cloned())
                        .collect();
                    if decl.kind == "record" {
                        let names = decl
                            .members
                            .iter()
                            .map(|m| m.name.as_str())
                            .collect::<Vec<_>>();
                        if !fields_equal(value, &["$type", "fields"])
                            || !fields_equal(&value["fields"], &names)
                        {
                            None
                        } else {
                            let fields = decl
                                .members
                                .iter()
                                .map(|m| {
                                    Ok((
                                        m.name.clone(),
                                        from_json(
                                            &value["fields"][&m.name],
                                            &m.ty.as_ref().unwrap().substitute(&sub),
                                            program,
                                            at,
                                            depth + 1,
                                            allow_opaque,
                                        )?,
                                    ))
                                })
                                .collect::<NResult<_>>()?;
                            Some(Arc::new(Value::Record(ty.clone(), fields)))
                        }
                    } else if fields_equal(value, &["$type", "tag", "values"]) {
                        if let (Some(tag), Some(xs)) =
                            (value["tag"].as_str(), value["values"].as_array())
                        {
                            if let Some(member) = decl.members.iter().find(|m| m.name == tag) {
                                let ps = member.payload.as_ref().unwrap();
                                if ps.len() != xs.len() {
                                    None
                                } else {
                                    Some(tagged(
                                        ty.clone(),
                                        tag,
                                        xs.iter()
                                            .zip(ps)
                                            .map(|(v, t)| {
                                                from_json(
                                                    v,
                                                    &t.substitute(&sub),
                                                    program,
                                                    at,
                                                    depth + 1,
                                                    allow_opaque,
                                                )
                                            })
                                            .collect::<NResult<_>>()?,
                                    ))
                                }
                            } else {
                                None
                            }
                        } else {
                            None
                        }
                    } else {
                        None
                    }
                }
            } else {
                None
            }
        }
    };
    result.ok_or_else(|| {
        Diagnostic::new("E_INPUT_TYPE", format!("Runtime value does not match {ty}"))
            .at(at)
            .into()
    })
}
pub fn validate(
    value: &Val,
    ty: &Type,
    program: &VerifiedProgram,
    at: &Span,
    depth: usize,
) -> NResult<()> {
    if depth > 128 {
        return fail_at("E_VALUE_LIMIT", "Runtime value nesting exceeds128", at);
    }
    match (value.as_ref(), ty.name.as_str()) {
        (Value::I64(_), "I64") | (Value::Bool(_), "Bool") | (Value::Unit, "Unit") => Ok(()),
        (Value::Text(s), "Text") => {
            if s.len() > 16 * 1048576 {
                fail_at("E_VALUE_LIMIT", "Text exceeds16MiB", at)
            } else {
                Ok(())
            }
        }
        (Value::List(xs), "List") => {
            if xs.len > 1_000_000 {
                return fail_at("E_VALUE_LIMIT", "List exceeds1000000 values", at);
            }
            for v in xs.slice() {
                validate(v, &ty.args[0], program, at, depth + 1)?;
            }
            Ok(())
        }
        (Value::Opaque(t, _), "Artifact" | "Recovery" | "Receipt" | "Child") if t == ty => Ok(()),
        (Value::Record(t, fields), _) if t == ty => {
            let decl = program
                .types
                .get(&ty.name)
                .ok_or_else(|| Diagnostic::new("E_INPUT_TYPE", "Unknown runtime record").at(at))?;
            if decl.kind != "record" || fields.len() != decl.members.len() {
                return input_error(ty, at);
            }
            let sub = decl
                .type_params
                .iter()
                .cloned()
                .zip(ty.args.iter().cloned())
                .collect();
            for m in &decl.members {
                let v = fields.get(&m.name).ok_or_else(|| {
                    Diagnostic::new("E_INPUT_TYPE", "Missing runtime field").at(at)
                })?;
                validate(
                    v,
                    &m.ty.as_ref().unwrap().substitute(&sub),
                    program,
                    at,
                    depth + 1,
                )?;
            }
            Ok(())
        }
        (Value::Union(t, tag, values), _) if t == ty => {
            let decl = program
                .types
                .get(&ty.name)
                .ok_or_else(|| Diagnostic::new("E_INPUT_TYPE", "Unknown runtime union").at(at))?;
            if decl.kind != "union" {
                return input_error(ty, at);
            }
            let m = decl
                .members
                .iter()
                .find(|m| &m.name == tag)
                .ok_or_else(|| Diagnostic::new("E_INPUT_TYPE", "Unknown runtime tag").at(at))?;
            let ps = m.payload.as_ref().unwrap();
            if ps.len() != values.len() {
                return input_error(ty, at);
            }
            let sub = decl
                .type_params
                .iter()
                .cloned()
                .zip(ty.args.iter().cloned())
                .collect();
            for (v, t) in values.iter().zip(ps) {
                validate(v, &t.substitute(&sub), program, at, depth + 1)?;
            }
            Ok(())
        }
        _ => input_error(ty, at),
    }
}
pub fn as_i64(value: &Val) -> i64 {
    if let Value::I64(n) = value.as_ref() {
        *n
    } else {
        unreachable!("verified I64")
    }
}
pub fn as_bool(value: &Val) -> bool {
    if let Value::Bool(b) = value.as_ref() {
        *b
    } else {
        unreachable!("verified Bool")
    }
}
pub fn as_text(value: &Val) -> &str {
    if let Value::Text(s) = value.as_ref() {
        s
    } else {
        unreachable!("verified Text")
    }
}
pub fn as_list(value: &Val) -> &ListValue {
    if let Value::List(xs) = value.as_ref() {
        xs
    } else {
        unreachable!("verified List")
    }
}
pub fn field(value: &Val, name: &str) -> Val {
    if let Value::Record(_, fields) = value.as_ref() {
        fields[name].clone()
    } else {
        unreachable!("verified record")
    }
}
pub fn match_parts(value: &Val) -> (String, Vec<Val>) {
    match value.as_ref() {
        Value::List(xs) => {
            if xs.len == 0 {
                ("nil".into(), vec![])
            } else {
                (
                    "cons".into(),
                    vec![xs.slice()[0].clone(), Arc::new(Value::List(xs.tail()))],
                )
            }
        }
        Value::Bool(b) => (b.to_string(), vec![]),
        Value::Union(_, tag, values) => (tag.clone(), values.clone()),
        _ => unreachable!("verified match"),
    }
}
