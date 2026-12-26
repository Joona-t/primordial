// SPDX-License-Identifier: AGPL-3.0-or-later
use crate::types::Type;
use serde_json::{json, Value as Json};
use std::{cell::RefCell, collections::BTreeMap, mem::ManuallyDrop, rc::Rc, sync::Arc};

/// A runtime value. Scalars (`I64`, `Bool`, `Unit`) are stored inline, so producing or
/// cloning one allocates nothing; everything that owns heap data sits behind an `Arc`, so
/// cloning any value is O(1) and sharing is structural (design/native-performance.md,
/// iteration 1). `Val` names the same type: generated code and the runtime ABI keep the
/// name, only the representation changed.
pub type Val = Value;
const TEXT_STR_POOL_LIMIT: usize = 256;
const TEXT_STR_POOL_CAP: usize = 4096;
thread_local! {
    static TEXT_STR_POOL: RefCell<Vec<Rc<String>>> = const { RefCell::new(Vec::new()) };
}

/// Take a cleared `Rc<String>` from the thread-local pool with room for `cap` bytes.
#[inline]
pub fn take_text_buf(cap: usize) -> Rc<String> {
    let pooled = TEXT_STR_POOL.try_with(|p| p.borrow_mut().pop()).ok().flatten();
    match pooled {
        Some(mut rc) => {
            if let Some(s) = Rc::get_mut(&mut rc) {
                if s.capacity() < cap {
                    s.reserve(cap);
                }
            }
            rc
        }
        None => Rc::new(String::with_capacity(cap)),
    }
}

#[inline]
fn recycle_text_buf(mut rc: Rc<String>) {
    let Some(s) = Rc::get_mut(&mut rc) else {
        return;
    };
    if s.capacity() > TEXT_STR_POOL_CAP {
        return;
    }
    s.clear();
    let _ = TEXT_STR_POOL.try_with(|p| {
        let mut p = p.borrow_mut();
        if p.len() < TEXT_STR_POOL_LIMIT {
            p.push(rc);
        }
    });
}

/// A text value: either a `'static` literal slice (zero heap allocation, zero reference
/// counting) or a subslice of a thread-local `Rc<String>` buffer (non-atomic reference
/// counting, zero double-copy from `String`, pooled recycling on last-owner drop, and
/// in-place FBIP mutation when uniquely owned). Ranges always lie on scalar boundaries;
/// texts are bounded at 16 Mi scalars, so 32-bit offsets suffice.
#[derive(Clone, Debug)]
pub enum TextValue {
    Static(&'static str),
    Shared {
        buf: Option<Rc<String>>,
        start: u32,
        len: u32,
    },
}
impl Drop for TextValue {
    #[inline]
    fn drop(&mut self) {
        if let Self::Shared { buf, .. } = self {
            if let Some(rc) = buf.take() {
                if Rc::strong_count(&rc) == 1 {
                    recycle_text_buf(rc);
                }
            }
        }
    }
}
impl TextValue {
    #[inline(always)]
    pub const fn from_static(s: &'static str) -> Self {
        Self::Static(s)
    }
    #[inline]
    pub fn new(s: &str) -> Self {
        if s.is_empty() {
            return Self::Static("");
        }
        let mut rc = take_text_buf(s.len());
        Rc::get_mut(&mut rc)
            .expect("pooled text buffer is unshared")
            .push_str(s);
        Self::Shared {
            buf: Some(rc),
            start: 0,
            len: s.len() as u32,
        }
    }
    #[inline]
    pub fn from_string(s: String) -> Self {
        if s.is_empty() {
            return Self::Static("");
        }
        let len = s.len() as u32;
        Self::Shared {
            buf: Some(Rc::new(s)),
            start: 0,
            len,
        }
    }
    #[inline]
    pub fn from_rc(rc: Rc<String>) -> Self {
        if rc.is_empty() {
            if Rc::strong_count(&rc) == 1 {
                recycle_text_buf(rc);
            }
            return Self::Static("");
        }
        let len = rc.len() as u32;
        Self::Shared {
            buf: Some(rc),
            start: 0,
            len,
        }
    }
    #[inline]
    pub fn from_rc_range(rc: Rc<String>, start: u32, len: u32) -> Self {
        if len == 0 {
            return Self::Static("");
        }
        Self::Shared {
            buf: Some(rc),
            start,
            len,
        }
    }
    /// Exclusive mutable access to the full underlying `String` iff this `TextValue` is its
    /// sole owner and spans the entire buffer (Perceus / FBIP in-place reuse).
    #[inline]
    pub fn try_mut_full(&mut self) -> Option<&mut String> {
        if let Self::Shared {
            buf: Some(rc),
            start,
            len,
        } = self
        {
            if *start == 0 && (*len as usize) == rc.len() {
                return Rc::get_mut(rc);
            }
        }
        None
    }
    /// A piece of `self`: `piece` must be a subslice of `self.as_str()` (same allocation).
    #[inline]
    pub fn piece(&self, piece: &str) -> Self {
        if piece.is_empty() {
            return Self::Static("");
        }
        let base = self.as_str().as_ptr() as usize;
        let offset = piece.as_ptr() as usize - base;
        self.piece_range(offset, piece.len())
    }
    #[inline]
    pub fn piece_range(&self, offset: usize, len: usize) -> Self {
        if len == 0 {
            return Self::Static("");
        }
        match self {
            Self::Static(s) => Self::Static(&s[offset..offset + len]),
            Self::Shared { buf, start, .. } => Self::Shared {
                buf: buf.clone(),
                start: *start + offset as u32,
                len: len as u32,
            },
        }
    }
    #[inline(always)]
    pub fn as_str(&self) -> &str {
        match self {
            Self::Static(s) => s,
            Self::Shared { buf, start, len } => match buf {
                Some(b) => &b.as_str()[*start as usize..(*start + *len) as usize],
                None => "",
            },
        }
    }
    #[inline(always)]
    pub fn is_empty(&self) -> bool {
        match self {
            Self::Static(s) => s.is_empty(),
            Self::Shared { len, .. } => *len == 0,
        }
    }
    #[inline(always)]
    pub fn byte_len(&self) -> usize {
        match self {
            Self::Static(s) => s.len(),
            Self::Shared { len, .. } => *len as usize,
        }
    }
}
impl PartialEq for TextValue {
    #[inline(always)]
    fn eq(&self, other: &Self) -> bool {
        if self.byte_len() != other.byte_len() {
            return false;
        }
        self.as_str().as_bytes() == other.as_str().as_bytes()
    }
}
impl Eq for TextValue {}
impl PartialOrd for TextValue {
    #[inline(always)]
    fn partial_cmp(&self, other: &Self) -> Option<std::cmp::Ordering> {
        Some(self.cmp(other))
    }
}
impl Ord for TextValue {
    #[inline(always)]
    fn cmp(&self, other: &Self) -> std::cmp::Ordering {
        self.as_str().as_bytes().cmp(other.as_str().as_bytes())
    }
}
/// A list value: a range of a shared element buffer. The buffer (`Arc<Vec<Val>>`, one heap
/// block for the counts and the `Vec` header, one for the elements) is taken from a per-thread
/// pool and returned to it when the last `ListValue` sharing it drops, so the lists a program
/// builds and discards (split pieces, `list_concat` results, literals) reuse the same few blocks
/// instead of paying the allocator twice per list (design/native-performance.md, iteration 2).
/// Nothing observable changes: elements are dropped at the same moment as before (the buffer is
/// cleared before it is kept), limits and diagnostics are untouched, and a buffer whose capacity
/// exceeds `POOL_CAPACITY` or a pool already holding `POOL_LIMIT` buffers frees it as before.
#[derive(Clone, Debug)]
pub struct ListValue {
    values: ManuallyDrop<Arc<Vec<Val>>>,
    pub start: usize,
    pub len: usize,
}
/// Buffers kept per thread, and the largest element capacity kept: at most 256 x 1024 x 32 B =
/// 8 MiB held by the pool per thread beyond the live values (measured peak RSS moved by 0.2 MiB).
const POOL_LIMIT: usize = 256;
const POOL_CAPACITY: usize = 1024;
thread_local! {
    static POOL: RefCell<Vec<Arc<Vec<Val>>>> = const { RefCell::new(Vec::new()) };
}
/// An empty, exclusively owned buffer with room for `cap` elements: a pooled one if there is
/// one, else freshly allocated.
fn take_buffer(cap: usize) -> Arc<Vec<Val>> {
    let pooled = POOL.try_with(|p| p.borrow_mut().pop()).ok().flatten();
    match pooled {
        Some(mut arc) => {
            Arc::get_mut(&mut arc)
                .expect("pooled list buffers are unshared")
                .reserve(cap);
            arc
        }
        None => Arc::new(Vec::with_capacity(cap)),
    }
}
/// Keep the buffer of a list that has just lost its last owner, if it is worth keeping;
/// otherwise it is freed as before. The elements are dropped first, before the pool is
/// borrowed, so a nested list recycling its own buffer never re-enters an open borrow.
fn recycle(mut arc: Arc<Vec<Val>>) {
    let Some(values) = Arc::get_mut(&mut arc) else {
        return;
    };
    if values.capacity() > POOL_CAPACITY {
        return;
    }
    values.clear();
    let _ = POOL.try_with(|p| {
        let mut p = p.borrow_mut();
        if p.len() < POOL_LIMIT {
            p.push(arc);
        }
    });
}
impl Drop for ListValue {
    #[inline]
    fn drop(&mut self) {
        // SAFETY: `drop` runs once and nothing reads `values` after it is taken.
        let arc = unsafe { ManuallyDrop::take(&mut self.values) };
        // A shared list losing one owner (every cloned argument) costs one load more than a
        // plain `Arc` drop; only the last owner pays for `get_mut` and the pool.
        if Arc::strong_count(&arc) == 1 {
            recycle(arc);
        }
    }
}
impl ListValue {
    /// A list owning `values`; moves them into a pooled buffer when one is available.
    pub fn new(values: Vec<Val>) -> Self {
        let pooled = POOL.try_with(|p| p.borrow_mut().pop()).ok().flatten();
        let values = match pooled {
            Some(mut arc) => {
                Arc::get_mut(&mut arc)
                    .expect("pooled list buffers are unshared")
                    .extend(values);
                arc
            }
            None => Arc::new(values),
        };
        Self {
            len: values.len(),
            values: ManuallyDrop::new(values),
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
/// A list under construction in a pooled buffer; `finish` makes it a value without copying.
pub struct ListBuilder(Arc<Vec<Val>>);
impl ListBuilder {
    pub fn with_capacity(cap: usize) -> Self {
        Self(take_buffer(cap))
    }
    #[inline]
    fn values(&mut self) -> &mut Vec<Val> {
        Arc::get_mut(&mut self.0).expect("a list under construction is unshared")
    }
    #[inline]
    pub fn len(&self) -> usize {
        self.0.len()
    }
    #[inline]
    pub fn push(&mut self, value: Val) {
        self.values().push(value);
    }
    pub fn extend_from_slice(&mut self, values: &[Val]) {
        self.values().extend_from_slice(values);
    }
    pub fn finish(self) -> Val {
        Value::List(ListValue {
            len: self.0.len(),
            values: ManuallyDrop::new(self.0),
            start: 0,
        })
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
pub const fn text_static(s: &'static str) -> Val {
    Value::Text(TextValue::from_static(s))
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
