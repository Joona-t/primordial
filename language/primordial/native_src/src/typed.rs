// SPDX-License-Identifier: AGPL-3.0-or-later
//! Unboxed typed runtime primitives for the monomorphized native AOT backend (`rust-aot-typed-1`).
//!
//! Every helper here preserves the exact reference semantics (fuel accounting to the span,
//! recursion depth bound, checked 64-bit arithmetic, Unicode scalar lengths, 16 MiB / 16 Mi
//! character text bounds, 1 000 000 list-length bound, 128 value-nesting bound, and exact
//! diagnostic codes/messages) while avoiding dynamic `Value` boxing, `BTreeMap` records, and
//! unnecessary heap allocations.
use crate::{
    diagnostic::{fail_at, Diagnostic, NResult},
    ir::Span,
    value::{self, take_text_buf, TextValue, Val, Value},
};
use serde_json::{json, Value as Json};
use std::{cell::RefCell, rc::Rc};

// ------------------------------------------------------------------ Cold error paths

#[cold]
#[inline(never)]
pub fn err_budget(at: &Span) -> crate::diagnostic::Control {
    Diagnostic::new("E_BUDGET", "Evaluation fuel exhausted")
        .at(at)
        .into()
}

#[cold]
#[inline(never)]
pub fn err_recursion(at: &Span) -> crate::diagnostic::Control {
    Diagnostic::new("E_RECURSION", "Function recursion limit exceeded")
        .at(at)
        .into()
}

#[cold]
#[inline(never)]
pub fn err_overflow(at: &Span) -> crate::diagnostic::Control {
    Diagnostic::new("E_OVERFLOW", "Checked I64 arithmetic overflow")
        .at(at)
        .into()
}

#[cold]
#[inline(never)]
pub fn err_div_overflow(at: &Span) -> crate::diagnostic::Control {
    Diagnostic::new("E_OVERFLOW", "Checked I64 division overflow")
        .at(at)
        .into()
}

#[cold]
#[inline(never)]
pub fn err_div_zero(at: &Span) -> crate::diagnostic::Control {
    Diagnostic::new("E_DIV_ZERO", "Division by zero")
        .at(at)
        .into()
}

#[cold]
#[inline(never)]
pub fn err_bounds(at: &Span) -> crate::diagnostic::Control {
    Diagnostic::new("E_BOUNDS", "List index out of bounds")
        .at(at)
        .into()
}

#[cold]
#[inline(never)]
pub fn err_list_limit(at: &Span) -> crate::diagnostic::Control {
    Diagnostic::new("E_VALUE_LIMIT", "List exceeds1000000 values")
        .at(at)
        .into()
}

#[cold]
#[inline(never)]
pub fn err_input_type(ty_name: &str, at: &Span) -> crate::diagnostic::Control {
    Diagnostic::new("E_INPUT_TYPE", format!("Runtime value does not match {ty_name}"))
        .at(at)
        .into()
}

// ------------------------------------------------------------------ Fuel & recursion

#[inline(always)]
pub fn spend(fuel: &mut u64, at: &Span) -> NResult<()> {
    if *fuel == 0 {
        return Err(err_budget(at));
    }
    *fuel -= 1;
    Ok(())
}

#[cold]
#[inline(never)]
fn spend_group_cold(
    fuel: &mut u64,
    group: &'static [u32],
    spans: &'static [Span],
) -> NResult<()> {
    let idx = (*fuel as usize).min(group.len() - 1);
    *fuel = 0;
    Err(err_budget(&spans[group[idx] as usize]))
}

/// Exact batched fuel deduction for a straight-line group of infallible AST nodes.
/// When `*fuel >= group.len()`, subtracts the count in one branch; when `*fuel < group.len()`,
/// fails at the exact `group[*fuel]` span that node-by-node stepping would fail at.
#[inline(always)]
pub fn spend_group(
    fuel: &mut u64,
    group: &'static [u32],
    spans: &'static [Span],
) -> NResult<()> {
    let k = group.len() as u64;
    if *fuel < k {
        return spend_group_cold(fuel, group, spans);
    }
    *fuel -= k;
    Ok(())
}

#[inline(always)]
pub fn check_depth_limit(max_depth: usize, depth: usize, at: &Span) -> NResult<()> {
    if depth > max_depth {
        return Err(err_recursion(at));
    }
    Ok(())
}

#[inline(always)]
pub fn enter(fuel: &mut u64, max_depth: usize, depth: usize, at: &Span) -> NResult<()> {
    if depth > max_depth {
        return Err(err_recursion(at));
    }
    spend(fuel, at)
}

// ------------------------------------------------------------------ Checked arithmetic & indexing

#[inline(always)]
pub fn add(a: i64, b: i64, at: &Span) -> NResult<i64> {
    match a.checked_add(b) {
        Some(v) => Ok(v),
        None => Err(err_overflow(at)),
    }
}

#[inline(always)]
pub fn sub(a: i64, b: i64, at: &Span) -> NResult<i64> {
    match a.checked_sub(b) {
        Some(v) => Ok(v),
        None => Err(err_overflow(at)),
    }
}

#[inline(always)]
pub fn mul(a: i64, b: i64, at: &Span) -> NResult<i64> {
    match a.checked_mul(b) {
        Some(v) => Ok(v),
        None => Err(err_overflow(at)),
    }
}

#[inline(always)]
pub fn div(a: i64, b: i64, at: &Span) -> NResult<i64> {
    if b == 0 {
        return Err(err_div_zero(at));
    }
    match a.checked_div(b) {
        Some(v) => Ok(v),
        None => Err(err_div_overflow(at)),
    }
}

#[inline(always)]
pub fn rem(a: i64, b: i64, at: &Span) -> NResult<i64> {
    if b == 0 {
        return Err(err_div_zero(at));
    }
    match a.checked_rem(b) {
        Some(v) => Ok(v),
        None => Err(err_div_overflow(at)),
    }
}

#[inline(always)]
pub fn neg(a: i64, at: &Span) -> NResult<i64> {
    match a.checked_neg() {
        Some(v) => Ok(v),
        None => Err(err_overflow(at)),
    }
}

#[inline(always)]
pub fn index_copy<T: Copy>(xs: &[T], n: i64, at: &Span) -> NResult<T> {
    if n < 0 || (n as usize) >= xs.len() {
        return Err(err_bounds(at));
    }
    Ok(xs[n as usize])
}

#[inline(always)]
pub fn index_clone<T: Clone>(xs: &[T], n: i64, at: &Span) -> NResult<T> {
    if n < 0 || (n as usize) >= xs.len() {
        return Err(err_bounds(at));
    }
    Ok(xs[n as usize].clone())
}

#[inline(always)]
pub fn index_ref<'a, T>(xs: &'a [T], n: i64, at: &Span) -> NResult<&'a T> {
    if n < 0 || (n as usize) >= xs.len() {
        return Err(err_bounds(at));
    }
    Ok(&xs[n as usize])
}

// ------------------------------------------------------------------ Typed opaque handle

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct OpaqueHandle(pub Rc<str>);

impl OpaqueHandle {
    #[inline]
    pub fn new(id: &str) -> Self {
        Self(Rc::from(id))
    }
    #[inline]
    pub fn as_str(&self) -> &str {
        &self.0
    }
}

// ------------------------------------------------------------------ Typed pooled list

/// Safe buffer-pooling hook for `TypedList<T>`. High-churn element types (`TextValue`, `i64`)
/// reuse cleared `Rc<Vec<T>>` buffers from a bounded thread-local pool (non-atomic reference
/// counting — zero memory barriers); all other types use plain allocation with zero overhead.
pub trait PoolElem: Sized {
    #[inline]
    fn take_buf(cap: usize) -> Rc<Vec<Self>> {
        Rc::new(Vec::with_capacity(cap))
    }
    #[inline]
    fn recycle_buf(_rc: Rc<Vec<Self>>) {}
}

const TEXT_POOL_LIMIT: usize = 256;
const TEXT_POOL_CAP: usize = 1024;
const I64_POOL_LIMIT: usize = 64;
const I64_POOL_CAP: usize = 4096;

thread_local! {
    static TEXT_VEC_POOL: RefCell<Vec<Rc<Vec<TextValue>>>> = const { RefCell::new(Vec::new()) };
    static I64_VEC_POOL: RefCell<Vec<Rc<Vec<i64>>>> = const { RefCell::new(Vec::new()) };
}

impl PoolElem for TextValue {
    #[inline]
    fn take_buf(cap: usize) -> Rc<Vec<Self>> {
        let pooled = TEXT_VEC_POOL.try_with(|p| p.borrow_mut().pop()).ok().flatten();
        match pooled {
            Some(mut rc) => {
                if let Some(v) = Rc::get_mut(&mut rc) {
                    if v.capacity() < cap {
                        v.reserve(cap);
                    }
                }
                rc
            }
            None => Rc::new(Vec::with_capacity(cap)),
        }
    }
    #[inline]
    fn recycle_buf(mut rc: Rc<Vec<Self>>) {
        let Some(v) = Rc::get_mut(&mut rc) else {
            return;
        };
        if v.capacity() > TEXT_POOL_CAP {
            return;
        }
        v.clear();
        let _ = TEXT_VEC_POOL.try_with(|p| {
            let mut p = p.borrow_mut();
            if p.len() < TEXT_POOL_LIMIT {
                p.push(rc);
            }
        });
    }
}

impl PoolElem for i64 {
    #[inline]
    fn take_buf(cap: usize) -> Rc<Vec<Self>> {
        let pooled = I64_VEC_POOL.try_with(|p| p.borrow_mut().pop()).ok().flatten();
        match pooled {
            Some(mut rc) => {
                if let Some(v) = Rc::get_mut(&mut rc) {
                    if v.capacity() < cap {
                        v.reserve(cap);
                    }
                }
                rc
            }
            None => Rc::new(Vec::with_capacity(cap)),
        }
    }
    #[inline]
    fn recycle_buf(mut rc: Rc<Vec<Self>>) {
        let Some(v) = Rc::get_mut(&mut rc) else {
            return;
        };
        if v.capacity() > I64_POOL_CAP {
            return;
        }
        v.clear();
        let _ = I64_VEC_POOL.try_with(|p| {
            let mut p = p.borrow_mut();
            if p.len() < I64_POOL_LIMIT {
                p.push(rc);
            }
        });
    }
}

impl PoolElem for bool {}
impl PoolElem for () {}
impl PoolElem for OpaqueHandle {}
impl PoolElem for Val {}
impl<T: PoolElem> PoolElem for TypedList<T> {}

/// Immutable typed list storing elements unboxed in `Rc<Vec<T>>`.
/// Empty lists allocate zero heap bytes (`values: None`); O(1) `tail` shares the backing buffer;
/// last-owner drops return `TextValue` / `i64` buffers to their bounded thread-local pools.
#[derive(Clone, Debug)]
pub struct TypedList<T: PoolElem> {
    values: Option<Rc<Vec<T>>>,
    start: usize,
    len: usize,
}

impl<T: PoolElem> Drop for TypedList<T> {
    #[inline]
    fn drop(&mut self) {
        if let Some(rc) = self.values.take() {
            if Rc::strong_count(&rc) == 1 {
                T::recycle_buf(rc);
            }
        }
    }
}

impl<T: PoolElem> TypedList<T> {
    #[inline(always)]
    pub const fn empty() -> Self {
        Self {
            values: None,
            start: 0,
            len: 0,
        }
    }
    #[inline]
    pub fn from_vec(v: Vec<T>) -> Self {
        let len = v.len();
        if len == 0 {
            return Self::empty();
        }
        Self {
            values: Some(Rc::new(v)),
            start: 0,
            len,
        }
    }
    #[inline]
    pub fn from_single(item: T) -> Self {
        let mut rc = T::take_buf(1);
        Rc::get_mut(&mut rc)
            .expect("unshared pooled buffer")
            .push(item);
        Self {
            values: Some(rc),
            start: 0,
            len: 1,
        }
    }
    #[inline(always)]
    pub fn len(&self) -> usize {
        self.len
    }
    #[inline(always)]
    pub fn is_empty(&self) -> bool {
        self.len == 0
    }
    #[inline(always)]
    pub fn as_slice(&self) -> &[T] {
        match &self.values {
            Some(v) => &v[self.start..self.start + self.len],
            None => &[],
        }
    }
    #[inline]
    pub fn tail(&self) -> Self {
        if self.len <= 1 {
            return Self::empty();
        }
        Self {
            values: self.values.clone(),
            start: self.start + 1,
            len: self.len - 1,
        }
    }
}

/// Exclusive builder for `TypedList<T>` backed by a pooled `Rc<Vec<T>>`, used by `text_split`,
/// `list_push`, `list_concat`, and Destination-Passing Style (`f_into`) lowered functions.
pub struct TypedListBuilder<T: PoolElem> {
    rc: Option<Rc<Vec<T>>>,
}

impl<T: PoolElem> Drop for TypedListBuilder<T> {
    #[inline]
    fn drop(&mut self) {
        if let Some(rc) = self.rc.take() {
            if Rc::strong_count(&rc) == 1 {
                T::recycle_buf(rc);
            }
        }
    }
}

impl<T: PoolElem> TypedListBuilder<T> {
    #[inline]
    pub fn with_capacity(cap: usize) -> Self {
        Self {
            rc: Some(T::take_buf(cap)),
        }
    }
    #[inline(always)]
    pub fn vec_mut(&mut self) -> &mut Vec<T> {
        Rc::get_mut(self.rc.as_mut().expect("active builder"))
            .expect("builder buffer is unshared")
    }
    #[inline(always)]
    pub fn len(&self) -> usize {
        self.rc.as_ref().expect("active builder").len()
    }
    #[inline(always)]
    pub fn push(&mut self, value: T) {
        self.vec_mut().push(value);
    }
    #[inline]
    pub fn extend_from_slice(&mut self, slice: &[T])
    where
        T: Clone,
    {
        self.vec_mut().extend_from_slice(slice);
    }
    #[inline]
    pub fn finish(mut self) -> TypedList<T> {
        let rc = self.rc.take().expect("active builder");
        let len = rc.len();
        if len == 0 {
            if Rc::strong_count(&rc) == 1 {
                T::recycle_buf(rc);
            }
            return TypedList::empty();
        }
        TypedList {
            values: Some(rc),
            start: 0,
            len,
        }
    }
}

#[inline]
pub fn list_push<T: PoolElem + Clone>(
    xs: &[T],
    item: T,
    at: &Span,
) -> NResult<TypedList<T>> {
    if xs.len() >= 1_000_000 {
        return Err(err_list_limit(at));
    }
    let mut b = TypedListBuilder::with_capacity(xs.len() + 1);
    b.extend_from_slice(xs);
    b.push(item);
    Ok(b.finish())
}

#[inline]
pub fn list_concat<T: PoolElem + Clone>(
    mut a: TypedList<T>,
    b: TypedList<T>,
    at: &Span,
) -> NResult<TypedList<T>> {
    let total = a.len + b.len;
    if total > 1_000_000 {
        return Err(err_list_limit(at));
    }
    if a.len == 0 {
        return Ok(b);
    }
    if b.len == 0 {
        return Ok(a);
    }
    // Perceus / FBIP unique-owner reuse: if `a` owns its full buffer uniquely, extend in place.
    if a.start == 0 {
        if let Some(mut rc) = a.values.take() {
            if let Some(vec) = Rc::get_mut(&mut rc) {
                vec.truncate(a.len);
                vec.extend_from_slice(b.as_slice());
                let len = vec.len();
                return Ok(TypedList {
                    values: Some(rc),
                    start: 0,
                    len,
                });
            }
            a.values = Some(rc);
        }
    }
    let mut out = TypedListBuilder::with_capacity(total);
    out.extend_from_slice(a.as_slice());
    out.extend_from_slice(b.as_slice());
    Ok(out.finish())
}

#[inline]
pub fn list_range(start: i64, end: i64, at: &Span) -> NResult<TypedList<i64>> {
    if end <= start {
        return Ok(TypedListBuilder::with_capacity(0).finish());
    }
    let count = (end as i128) - (start as i128);
    if count > 1_000_000 {
        return Err(err_list_limit(at));
    }
    let mut out = TypedListBuilder::with_capacity(count as usize);
    let mut cur = start;
    while cur < end {
        out.push(cur);
        cur += 1;
    }
    Ok(out.finish())
}

// ------------------------------------------------------------------ Text intrinsics & fusion

/// Exact Unicode scalar count: single-pass auto-vectorizable UTF-8 leading-byte count
/// (`(b as i8) >= -64` excludes continuation bytes `0x80..=0xBF`). Identical to `s.chars().count()`.
#[inline]
pub fn text_len(s: &str) -> i64 {
    let mut count = 0usize;
    for &b in s.as_bytes() {
        count += ((b as i8) >= -64) as usize;
    }
    count as i64
}

#[inline]
pub fn text_concat(a: &TextValue, b: &TextValue, at: &Span) -> NResult<TextValue> {
    let sa = a.as_str();
    let sb = b.as_str();
    let total_bytes = sa.len() + sb.len();
    if total_bytes > 16 * 1048576
        && (text_len(sa) as usize) + (text_len(sb) as usize) > 16 * 1048576
    {
        return fail_at("E_VALUE_LIMIT", "Text allocation exceeds16Mi characters", at);
    }
    if sa.is_empty() {
        return Ok(b.clone());
    }
    if sb.is_empty() {
        return Ok(a.clone());
    }
    let mut rc = take_text_buf(total_bytes);
    let out = Rc::get_mut(&mut rc).expect("pooled text buffer");
    out.push_str(sa);
    out.push_str(sb);
    Ok(TextValue::from_rc(rc))
}

#[inline]
pub fn text_contains(a: &TextValue, b: &TextValue) -> bool {
    let sa = a.as_str();
    let sb = b.as_str();
    if sb.len() == 1 {
        sa.as_bytes().contains(&sb.as_bytes()[0])
    } else {
        sa.contains(sb)
    }
}

#[inline]
pub fn text_split(
    source: &TextValue,
    sep: &str,
    at: &Span,
) -> NResult<TypedList<TextValue>> {
    if sep.is_empty() {
        return fail_at("E_ARGUMENT", "text_split separator cannot be empty", at);
    }
    let s = source.as_str();
    let mut out = TypedListBuilder::with_capacity(16);
    if sep.len() == 1 {
        let needle = sep.as_bytes()[0];
        let bytes = s.as_bytes();
        let mut start = 0usize;
        if bytes.len() < 999_999 {
            // Fast path: piece count is strictly <= bytes.len() + 1 <= 999_999 < 1_000_000,
            // and hoisting the `TextValue` discriminant avoids branching per token.
            match source {
                TextValue::Static(st) => {
                    for (i, &b) in bytes.iter().enumerate() {
                        if b == needle {
                            out.push(TextValue::Static(&st[start..i]));
                            start = i + 1;
                        }
                    }
                    out.push(TextValue::Static(&st[start..]));
                }
                TextValue::Shared {
                    buf: Some(rc),
                    start: base,
                    ..
                } => {
                    let base = *base;
                    for (i, &b) in bytes.iter().enumerate() {
                        if b == needle {
                            let len = i - start;
                            if len == 0 {
                                out.push(TextValue::Static(""));
                            } else {
                                out.push(TextValue::from_rc_range(
                                    Rc::clone(rc),
                                    base + start as u32,
                                    len as u32,
                                ));
                            }
                            start = i + 1;
                        }
                    }
                    let len = bytes.len() - start;
                    if len == 0 {
                        out.push(TextValue::Static(""));
                    } else {
                        out.push(TextValue::from_rc_range(
                            Rc::clone(rc),
                            base + start as u32,
                            len as u32,
                        ));
                    }
                }
                TextValue::Shared { buf: None, .. } => {
                    out.push(TextValue::Static(""));
                }
            }
            return Ok(out.finish());
        }
        for (i, &b) in bytes.iter().enumerate() {
            if b == needle {
                if out.len() >= 1_000_000 {
                    return fail_at("E_VALUE_LIMIT", "Split exceeds1000000 values", at);
                }
                out.push(source.piece_range(start, i - start));
                start = i + 1;
            }
        }
        if out.len() >= 1_000_000 {
            return fail_at("E_VALUE_LIMIT", "Split exceeds1000000 values", at);
        }
        out.push(source.piece_range(start, bytes.len() - start));
        return Ok(out.finish());
    }
    for piece in s.split(sep) {
        if out.len() >= 1_000_000 {
            return fail_at("E_VALUE_LIMIT", "Split exceeds1000000 values", at);
        }
        out.push(source.piece(piece));
    }
    Ok(out.finish())
}

#[inline]
pub fn text_join(xs: &[TextValue], sep: &str, at: &Span) -> NResult<TextValue> {
    if xs.is_empty() {
        return Ok(TextValue::from_static(""));
    }
    if xs.len() == 1 {
        let s = xs[0].as_str();
        if s.len() > 16 * 1048576 && (text_len(s) as usize) > 16 * 1048576 {
            return fail_at("E_VALUE_LIMIT", "Joined text exceeds16Mi characters", at);
        }
        return Ok(xs[0].clone());
    }
    let bytes = (xs.len() - 1) * sep.len()
        + xs.iter().map(|x| x.byte_len()).sum::<usize>();
    if bytes > 16 * 1048576 {
        let mut size = (xs.len() - 1) * (text_len(sep) as usize);
        for x in xs {
            size += text_len(x.as_str()) as usize;
            if size > 16 * 1048576 {
                return fail_at("E_VALUE_LIMIT", "Joined text exceeds16Mi characters", at);
            }
        }
    }
    let mut rc = take_text_buf(bytes);
    let out = Rc::get_mut(&mut rc).expect("pooled text buffer");
    for (i, x) in xs.iter().enumerate() {
        if i > 0 {
            out.push_str(sep);
        }
        out.push_str(x.as_str());
    }
    Ok(TextValue::from_rc(rc))
}

/// Phase 1 of fused `text_join(text_split(source, sep), rep)`: validates `sep` and counts
/// occurrences before `rep` is evaluated, enforcing the exact same `E_ARGUMENT` and
/// `Split exceeds1000000 values` diagnostics in the exact same order as unfused evaluation.
#[inline]
pub fn text_split_check(
    source: &TextValue,
    sep: &str,
    at_split: &Span,
) -> NResult<Option<usize>> {
    if sep.is_empty() {
        return fail_at(
            "E_ARGUMENT",
            "text_split separator cannot be empty",
            at_split,
        );
    }
    let s = source.as_str();
    if sep.len() == 1 {
        let needle = sep.as_bytes()[0];
        let bytes = s.as_bytes();
        // Fast scan: if `needle` is absent, skip counting & allocation completely.
        if !bytes.contains(&needle) {
            return Ok(None);
        }
        let count = bytes.iter().filter(|&&b| b == needle).count();
        if count >= 1_000_000 {
            return fail_at("E_VALUE_LIMIT", "Split exceeds1000000 values", at_split);
        }
        return Ok(Some(count));
    }
    if !s.contains(sep) {
        return Ok(None);
    }
    let mut count = 0usize;
    for _ in s.match_indices(sep) {
        count += 1;
        if count >= 1_000_000 {
            return fail_at("E_VALUE_LIMIT", "Split exceeds1000000 values", at_split);
        }
    }
    Ok(Some(count))
}

/// Phase 2 of fused `text_join(text_split(source, sep), rep)`: borrows `source` and writes
/// into a pooled `Rc<String>` buffer with zero intermediate `List<Text>` allocation.
#[inline]
pub fn text_join_after_split(
    source: &TextValue,
    sep: &str,
    count: Option<usize>,
    rep: &str,
    at_join: &Span,
) -> NResult<TextValue> {
    let s = source.as_str();
    let Some(n) = count else {
        if s.len() > 16 * 1048576 && (text_len(s) as usize) > 16 * 1048576 {
            return fail_at("E_VALUE_LIMIT", "Joined text exceeds16Mi characters", at_join);
        }
        return Ok(source.clone());
    };
    let out_bytes = s.len() - n * sep.len() + n * rep.len();
    if out_bytes > 16 * 1048576 {
        let mut size = n * (text_len(rep) as usize);
        for piece in s.split(sep) {
            size += text_len(piece) as usize;
            if size > 16 * 1048576 {
                return fail_at("E_VALUE_LIMIT", "Joined text exceeds16Mi characters", at_join);
            }
        }
    }
    let mut rc = take_text_buf(out_bytes);
    let out = Rc::get_mut(&mut rc).expect("pooled text buffer");
    if sep.len() == 1 && rep.len() == 1 {
        let needle = sep.as_bytes()[0];
        let repl = rep.as_bytes()[0];
        out.push_str(s);
        // SAFETY: Both `needle` and `repl` are single-byte ASCII (< 0x80), so replacing
        // every occurrence of `needle` with `repl` preserves valid UTF-8 byte boundaries.
        let bytes = unsafe { out.as_bytes_mut() };
        for b in bytes.iter_mut() {
            if *b == needle {
                *b = repl;
            }
        }
    } else if sep.len() == 1 {
        let needle = sep.as_bytes()[0];
        let bytes = s.as_bytes();
        let mut start = 0usize;
        for (i, &b) in bytes.iter().enumerate() {
            if b == needle {
                out.push_str(&s[start..i]);
                out.push_str(rep);
                start = i + 1;
            }
        }
        out.push_str(&s[start..]);
    } else {
        let mut first = true;
        for piece in s.split(sep) {
            if !first {
                out.push_str(rep);
            }
            first = false;
            out.push_str(piece);
        }
    }
    Ok(TextValue::from_rc(rc))
}

/// Owned FBIP variant of `text_join_after_split`: when `source` is dead after this call and
/// uniquely owns its buffer with a 1-byte ASCII replacement, mutates the buffer in place with
/// zero allocation and zero byte copy.
#[inline]
pub fn text_join_after_split_owned(
    mut source: TextValue,
    sep: &str,
    count: Option<usize>,
    rep: &str,
    at_join: &Span,
) -> NResult<TextValue> {
    let Some(n) = count else {
        let s = source.as_str();
        if s.len() > 16 * 1048576 && (text_len(s) as usize) > 16 * 1048576 {
            return fail_at("E_VALUE_LIMIT", "Joined text exceeds16Mi characters", at_join);
        }
        return Ok(source);
    };
    if sep.len() == 1 && rep.len() == 1 {
        if let Some(buf) = source.try_mut_full() {
            if buf.len() > 16 * 1048576 && (text_len(buf.as_str()) as usize) > 16 * 1048576 {
                return fail_at("E_VALUE_LIMIT", "Joined text exceeds16Mi characters", at_join);
            }
            let needle = sep.as_bytes()[0];
            let repl = rep.as_bytes()[0];
            // SAFETY: Both `needle` and `repl` are single-byte ASCII (< 0x80), preserving UTF-8.
            let bytes = unsafe { buf.as_bytes_mut() };
            for b in bytes.iter_mut() {
                if *b == needle {
                    *b = repl;
                }
            }
            return Ok(source);
        }
    }
    text_join_after_split(&source, sep, Some(n), rep, at_join)
}

/// Single-pass 1-byte ASCII translation for a fused chain of dead-local
/// `text_join(text_split(v, lit_sep_i), lit_rep_i)` calls when `source.byte_len() < 1_000_000`.
/// Because every step maps 1 ASCII byte to 1 ASCII byte, byte length and Unicode scalar count
/// are invariant across the chain, so neither `Split exceeds1000000 values` nor
/// `Joined text exceeds16Mi characters` can occur when `byte_len < 1_000_000`.
#[inline]
pub fn text_replace_bytes_table(source: &TextValue, table: &[u8; 256]) -> TextValue {
    let s = source.as_str();
    let bytes = s.as_bytes();
    let mut first_diff = None;
    for (i, &b) in bytes.iter().enumerate() {
        if table[b as usize] != b {
            first_diff = Some(i);
            break;
        }
    }
    let Some(pos) = first_diff else {
        return source.clone();
    };
    let mut rc = take_text_buf(bytes.len());
    let out = Rc::get_mut(&mut rc).expect("pooled text buffer");
    out.push_str(s);
    // SAFETY: Caller guarantees every `b` with `table[b] != b` has `b < 0x80 && table[b] < 0x80`,
    // so only 1-byte ASCII scalars are substituted with 1-byte ASCII scalars, preserving UTF-8.
    let dst = unsafe { out.as_bytes_mut() };
    for b in &mut dst[pos..] {
        *b = table[*b as usize];
    }
    TextValue::from_rc(rc)
}

/// Owned FBIP variant of `text_replace_bytes_table`: mutates in place when `source` uniquely
/// owns its buffer, avoiding both allocation and byte copy.
#[inline]
pub fn text_replace_bytes_table_owned(mut source: TextValue, table: &[u8; 256]) -> TextValue {
    if let Some(buf) = source.try_mut_full() {
        // SAFETY: Same 1-byte ASCII invariant as `text_replace_bytes_table`.
        let dst = unsafe { buf.as_bytes_mut() };
        for b in dst.iter_mut() {
            *b = table[*b as usize];
        }
        return source;
    }
    text_replace_bytes_table(&source, table)
}

#[inline]
pub fn i64_text(n: i64) -> TextValue {
    TextValue::from_string(n.to_string())
}

#[inline]
pub fn parse_i64_raw(s: &str) -> Result<i64, &'static str> {
    let digits = s.strip_prefix('-').unwrap_or(s);
    if s.len() > 20
        || digits.is_empty()
        || !digits.bytes().all(|c| c.is_ascii_digit())
        || (digits.len() > 1 && digits.starts_with('0'))
    {
        Err("Invalid I64 text")
    } else {
        s.parse::<i64>().map_err(|_| "I64 overflow")
    }
}

// ------------------------------------------------------------------ Direct typed JSON codecs

#[inline]
pub fn check_depth(depth: usize, at: &Span) -> NResult<()> {
    if depth > 128 {
        return fail_at("E_VALUE_LIMIT", "Runtime value nesting exceeds128", at);
    }
    Ok(())
}

#[inline]
pub fn from_json_i64(v: &Json, at: &Span, depth: usize) -> NResult<i64> {
    check_depth(depth, at)?;
    v.as_i64().ok_or_else(|| err_input_type("I64", at))
}

#[inline]
pub fn from_json_bool(v: &Json, at: &Span, depth: usize) -> NResult<bool> {
    check_depth(depth, at)?;
    v.as_bool().ok_or_else(|| err_input_type("Bool", at))
}

#[inline]
pub fn from_json_unit(v: &Json, at: &Span, depth: usize) -> NResult<()> {
    check_depth(depth, at)?;
    if v.is_null() {
        Ok(())
    } else {
        Err(err_input_type("Unit", at))
    }
}

#[inline]
pub fn from_json_text(v: &Json, at: &Span, depth: usize) -> NResult<TextValue> {
    check_depth(depth, at)?;
    let Some(s) = v.as_str() else {
        return Err(err_input_type("Text", at));
    };
    if s.len() > 16 * 1048576 {
        return fail_at("E_VALUE_LIMIT", "Text exceeds16MiB", at);
    }
    Ok(TextValue::new(s))
}

#[inline]
pub fn from_json_opaque(
    v: &Json,
    kind: &str,
    at: &Span,
    depth: usize,
    allow_opaque: bool,
) -> NResult<OpaqueHandle> {
    check_depth(depth, at)?;
    if !allow_opaque {
        return fail_at(
            "E_INPUT_OPAQUE",
            "Opaque handles cannot be supplied as program inputs",
            at,
        );
    }
    if let Some(o) = v.as_object() {
        if o.len() == 2 && o.get("$opaque").and_then(Json::as_str) == Some(kind) {
            if let Some(id) = o.get("id").and_then(Json::as_str) {
                return Ok(OpaqueHandle::new(id));
            }
        }
    }
    Err(err_input_type(kind, at))
}

#[inline]
pub fn from_json_list_i64(v: &Json, at: &Span, depth: usize) -> NResult<TypedList<i64>> {
    check_depth(depth, at)?;
    let Some(xs) = v.as_array() else {
        return Err(err_input_type("List<I64>", at));
    };
    if xs.len() > 1_000_000 {
        return Err(err_list_limit(at));
    }
    if xs.is_empty() {
        return Ok(TypedList::empty());
    }
    check_depth(depth + 1, at)?;
    let mut out = Vec::with_capacity(xs.len());
    for item in xs {
        match item.as_i64() {
            Some(n) => out.push(n),
            None => return Err(err_input_type("I64", at)),
        }
    }
    Ok(TypedList::from_vec(out))
}

#[inline]
pub fn from_json_list_text(v: &Json, at: &Span, depth: usize) -> NResult<TypedList<TextValue>> {
    check_depth(depth, at)?;
    let Some(xs) = v.as_array() else {
        return Err(err_input_type("List<Text>", at));
    };
    if xs.len() > 1_000_000 {
        return Err(err_list_limit(at));
    }
    if xs.is_empty() {
        return Ok(TypedList::empty());
    }
    check_depth(depth + 1, at)?;
    // Validate and sum total bytes first, then pack all strings into one contiguous `Rc<String>`
    // arena (when total <= u32::MAX, always true under the 16 MiB host input limit), eliminating
    // per-element heap allocations and improving cache locality.
    let mut total_bytes = 0usize;
    for item in xs {
        let Some(s) = item.as_str() else {
            return Err(err_input_type("Text", at));
        };
        if s.len() > 16 * 1048576 {
            return fail_at("E_VALUE_LIMIT", "Text exceeds16MiB", at);
        }
        total_bytes = total_bytes.saturating_add(s.len());
    }
    if total_bytes <= u32::MAX as usize {
        let mut packed = String::with_capacity(total_bytes);
        let mut ranges: Vec<(u32, u32)> = Vec::with_capacity(xs.len());
        for item in xs {
            let s = item.as_str().unwrap();
            let start = packed.len() as u32;
            packed.push_str(s);
            ranges.push((start, s.len() as u32));
        }
        let rc = Rc::new(packed);
        let mut out = Vec::with_capacity(xs.len());
        for (start, len) in ranges {
            out.push(TextValue::from_rc_range(rc.clone(), start, len));
        }
        return Ok(TypedList::from_vec(out));
    }
    let mut out = Vec::with_capacity(xs.len());
    for item in xs {
        let s = item.as_str().unwrap();
        out.push(TextValue::new(s));
    }
    Ok(TypedList::from_vec(out))
}

#[inline]
pub fn from_json_list<T: PoolElem>(
    v: &Json,
    ty_name: &str,
    at: &Span,
    depth: usize,
    decode_elem: impl Fn(&Json, &Span, usize) -> NResult<T>,
) -> NResult<TypedList<T>> {
    check_depth(depth, at)?;
    let Some(xs) = v.as_array() else {
        return Err(err_input_type(ty_name, at));
    };
    if xs.len() > 1_000_000 {
        return Err(err_list_limit(at));
    }
    if xs.is_empty() {
        return Ok(TypedList::empty());
    }
    let mut out = Vec::with_capacity(xs.len());
    for item in xs {
        out.push(decode_elem(item, at, depth + 1)?);
    }
    Ok(TypedList::from_vec(out))
}

#[inline]
pub fn to_json_opaque(kind: &str, h: &OpaqueHandle) -> Json {
    json!({"$opaque": kind, "id": h.as_str()})
}

#[inline]
pub fn to_json_list<T: PoolElem>(xs: &TypedList<T>, encode_elem: impl Fn(&T) -> Json) -> Json {
    Json::Array(xs.as_slice().iter().map(encode_elem).collect())
}

#[inline]
pub fn to_val_list<T: PoolElem>(xs: &TypedList<T>, f: impl Fn(&T) -> Val) -> Val {
    value::list(xs.as_slice().iter().map(f).collect())
}

#[inline]
pub fn from_val_list<T: PoolElem>(v: &Val, f: impl Fn(&Val) -> T) -> TypedList<T> {
    let xs = value::as_list(v).slice();
    if xs.is_empty() {
        return TypedList::empty();
    }
    TypedList::from_vec(xs.iter().map(f).collect())
}

#[inline]
pub fn from_val_opaque(v: &Val) -> OpaqueHandle {
    if let Value::Opaque(o) = v {
        OpaqueHandle::new(&o.id)
    } else {
        unreachable!("verified opaque")
    }
}

#[inline]
pub fn json_fields_equal(value: &Json, names: &[&str]) -> bool {
    value
        .as_object()
        .is_some_and(|o| o.len() == names.len() && names.iter().all(|k| o.contains_key(*k)))
}
