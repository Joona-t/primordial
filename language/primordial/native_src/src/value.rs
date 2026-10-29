// SPDX-License-Identifier: Apache-2.0
use crate::types::Type;
use serde_json::{json, Value as Json};
use std::{collections::BTreeMap, sync::Arc};

/// A runtime value. Scalars (`I64`, `Bool`, `Unit`) are stored inline, so producing or
/// cloning one allocates nothing; everything that owns heap data sits behind an `Arc`, so
/// cloning any value is O(1) and sharing is structural (design/native-performance.md,
/// iteration 1). `Val` names the same type: generated code and the runtime ABI keep the
/// name, only the representation changed.
pub type Val = Value;
/// A text value: a range of a shared UTF-8 buffer, so `text_split` yields pieces without
/// copying or allocating per piece (as a `Vec<&str>` would in hand-written Rust). The range
/// always lies on scalar boundaries; `as_str` is the value. Texts are bounded at 16 Mi
/// scalars, so 32-bit offsets suffice.
#[derive(Clone, Debug)]
pub struct TextValue {
    buf: Arc<str>,
    start: u32,
    len: u32,
}
impl TextValue {
    pub fn new(s: &str) -> Self {
        Self {
            buf: Arc::from(s),
            start: 0,
            len: s.len() as u32,
        }
    }
    /// A piece of `self`: `piece` must be a subslice of `self.as_str()` (same allocation).
    pub fn piece(&self, piece: &str) -> Self {
        let base = self.as_str().as_ptr() as usize;
        let offset = piece.as_ptr() as usize - base;
        Self {
            buf: self.buf.clone(),
            start: self.start + offset as u32,
            len: piece.len() as u32,
        }
    }
    #[inline]
    pub fn as_str(&self) -> &str {
        &self.buf[self.start as usize..(self.start + self.len) as usize]
    }
}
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
    #[inline]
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
#[derive(Debug)]
pub struct RecordValue {
    pub ty: Type,
    pub fields: BTreeMap<Arc<str>, Val>,
}
#[derive(Debug)]
pub struct UnionValue {
    pub ty: Type,
    pub tag: String,
    pub values: Vec<Val>,
}
#[derive(Debug)]
pub struct OpaqueValue {
    pub ty: Type,
    pub id: String,
}
#[derive(Clone, Debug)]
pub enum Value {
    I64(i64),
    Bool(bool),
    Text(TextValue),
    Unit,
    List(ListValue),
    Record(Arc<RecordValue>),
    Union(Arc<UnionValue>),
    Opaque(Arc<OpaqueValue>),
}
#[inline]
pub fn integer(n: i64) -> Val {
    Value::I64(n)
}
#[inline]
pub fn boolean(b: bool) -> Val {
    Value::Bool(b)
}
pub fn text(s: impl AsRef<str>) -> Val {
    Value::Text(TextValue::new(s.as_ref()))
}
#[inline]
pub fn unit() -> Val {
    Value::Unit
}
pub fn list(xs: Vec<Val>) -> Val {
    Value::List(ListValue::new(xs))
}
pub fn tagged(ty: Type, tag: &str, values: Vec<Val>) -> Val {
    Value::Union(Arc::new(UnionValue {
        ty,
        tag: tag.into(),
        values,
    }))
}
pub fn record(ty: Type, fields: BTreeMap<Arc<str>, Val>) -> Val {
    Value::Record(Arc::new(RecordValue { ty, fields }))
}
pub fn opaque(ty: Type, id: &str) -> Val {
    Value::Opaque(Arc::new(OpaqueValue { ty, id: id.into() }))
}
pub fn to_json(value: &Val) -> Json {
    match value {
        Value::I64(n) => json!(n),
        Value::Bool(b) => json!(b),
        Value::Text(s) => json!(s.as_str()),
        Value::Unit => Json::Null,
        Value::List(xs) => Json::Array(xs.slice().iter().map(to_json).collect()),
        Value::Record(r) => {
            json!({"$type":r.ty.to_string(),"fields":r.fields.iter().map(|(k,v)|(k.to_string(),to_json(v))).collect::<BTreeMap<_,_>>()})
        }
        Value::Union(u) => {
            json!({"$type":u.ty.to_string(),"tag":u.tag,"values":u.values.iter().map(to_json).collect::<Vec<_>>()})
        }
        Value::Opaque(o) => json!({"$opaque":o.ty.to_string(),"id":o.id}),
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
                value["id"].as_str().map(|s| opaque(ty.clone(), s))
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
                                        Arc::<str>::from(m.name.as_str()),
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
                            Some(record(ty.clone(), fields))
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
/// Whether every element of a list of a scalar element type is valid, judged in one pass
/// over the discriminants (and the 16 MiB text bound). `None` when the element type is not a
/// scalar type or when some element is not valid; the caller then runs the general recursion,
/// which reports the same diagnostic for the same first failing element. A fast path only
/// for success, so no error text or order can differ from the reference's. The caller takes
/// it only while the elements' depth is within the nesting bound: the elements sit at
/// `depth + 1`, and at `depth == 128` the recursion refuses them with `E_VALUE_LIMIT` as the
/// reference does (P1 of `validation/bench_scrutiny_r2_iter1`).
fn scalar_list_valid(xs: &[Val], element: &Type) -> Option<bool> {
    if !element.args.is_empty() {
        return None;
    }
    let ok = match element.name.as_str() {
        "I64" => xs.iter().all(|v| matches!(v, Value::I64(_))),
        "Bool" => xs.iter().all(|v| matches!(v, Value::Bool(_))),
        "Unit" => xs.iter().all(|v| matches!(v, Value::Unit)),
        "Text" => xs
            .iter()
            .all(|v| matches!(v, Value::Text(s) if s.as_str().len() <= 16 * 1048576)),
        _ => return None,
    };
    ok.then_some(true)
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
    match (value, ty.name.as_str()) {
        (Value::I64(_), "I64") | (Value::Bool(_), "Bool") | (Value::Unit, "Unit") => Ok(()),
        (Value::Text(s), "Text") => {
            if s.as_str().len() > 16 * 1048576 {
                fail_at("E_VALUE_LIMIT", "Text exceeds16MiB", at)
            } else {
                Ok(())
            }
        }
        (Value::List(xs), "List") => {
            if xs.len > 1_000_000 {
                return fail_at("E_VALUE_LIMIT", "List exceeds1000000 values", at);
            }
            if depth < 128 && scalar_list_valid(xs.slice(), &ty.args[0]) == Some(true) {
                return Ok(());
            }
            for v in xs.slice() {
                validate(v, &ty.args[0], program, at, depth + 1)?;
            }
            Ok(())
        }
        (Value::Opaque(o), "Artifact" | "Recovery" | "Receipt" | "Child") if o.ty == *ty => Ok(()),
        (Value::Record(r), _) if r.ty == *ty => {
            let decl = program
                .types
                .get(&ty.name)
                .ok_or_else(|| Diagnostic::new("E_INPUT_TYPE", "Unknown runtime record").at(at))?;
            if decl.kind != "record" || r.fields.len() != decl.members.len() {
                return input_error(ty, at);
            }
            let sub = decl
                .type_params
                .iter()
                .cloned()
                .zip(ty.args.iter().cloned())
                .collect();
            for m in &decl.members {
                let v = r.fields.get(m.name.as_str()).ok_or_else(|| {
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
        (Value::Union(u), _) if u.ty == *ty => {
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
                .find(|m| m.name == u.tag)
                .ok_or_else(|| Diagnostic::new("E_INPUT_TYPE", "Unknown runtime tag").at(at))?;
            let ps = m.payload.as_ref().unwrap();
            if ps.len() != u.values.len() {
                return input_error(ty, at);
            }
            let sub = decl
                .type_params
                .iter()
                .cloned()
                .zip(ty.args.iter().cloned())
                .collect();
            for (v, t) in u.values.iter().zip(ps) {
                validate(v, &t.substitute(&sub), program, at, depth + 1)?;
            }
            Ok(())
        }
        _ => input_error(ty, at),
    }
}
#[inline]
pub fn as_i64(value: &Val) -> i64 {
    if let Value::I64(n) = value {
        *n
    } else {
        unreachable!("verified I64")
    }
}
#[inline]
pub fn as_bool(value: &Val) -> bool {
    if let Value::Bool(b) = value {
        *b
    } else {
        unreachable!("verified Bool")
    }
}
#[inline]
pub fn as_text(value: &Val) -> &str {
    if let Value::Text(s) = value {
        s.as_str()
    } else {
        unreachable!("verified Text")
    }
}
#[inline]
pub fn as_text_value(value: &Val) -> &TextValue {
    if let Value::Text(s) = value {
        s
    } else {
        unreachable!("verified Text")
    }
}
#[inline]
pub fn as_list(value: &Val) -> &ListValue {
    if let Value::List(xs) = value {
        xs
    } else {
        unreachable!("verified List")
    }
}
pub fn field(value: &Val, name: &str) -> Val {
    if let Value::Record(r) = value {
        r.fields[name].clone()
    } else {
        unreachable!("verified record")
    }
}
/// The constructor tag a `match` scrutinee selects: `nil`/`cons` for lists, `true`/`false`
/// for booleans, the union's own tag otherwise. Borrowed; nothing is allocated.
pub fn match_tag(value: &Val) -> &str {
    match value {
        Value::List(xs) => {
            if xs.len == 0 {
                "nil"
            } else {
                "cons"
            }
        }
        Value::Bool(b) => {
            if *b {
                "true"
            } else {
                "false"
            }
        }
        Value::Union(u) => &u.tag,
        _ => unreachable!("verified match"),
    }
}
/// The `index`th binding of a selected match arm: head and O(1) tail for `cons`, the
/// payload values of a union constructor. Built only for the arm that runs.
pub fn match_payload(value: &Val, index: usize) -> Val {
    match value {
        Value::List(xs) => {
            if index == 0 {
                xs.slice()[0].clone()
            } else {
                Value::List(xs.tail())
            }
        }
        Value::Union(u) => u.values[index].clone(),
        _ => unreachable!("verified match"),
    }
}
