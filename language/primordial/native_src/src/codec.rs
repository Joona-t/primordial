// SPDX-License-Identifier: AGPL-3.0-or-later
//! Canonical Python ensure_ascii=True, sort_keys=True, separators=(',',':').
use serde_json::Value;
#[cfg(not(target_os = "macos"))]
use sha2::{Digest, Sha256};
use std::fmt::Write;

#[cfg(target_os = "macos")]
mod platform_sha256 {
    #[repr(C)]
    struct CcSha256Ctx {
        count: [u32; 2],
        hash: [u32; 8],
        wbuf: [u32; 16],
    }
    // `CC_SHA256_*` live in macOS `libSystem` (linked into every process by default;
    // zero extra dependencies or frameworks) and dispatch to Apple Silicon ARMv8.2-A
    // SHA-256 hardware instructions.
    extern "C" {
        fn CC_SHA256_Init(c: *mut CcSha256Ctx) -> i32;
        fn CC_SHA256_Update(c: *mut CcSha256Ctx, data: *const core::ffi::c_void, len: u32) -> i32;
        fn CC_SHA256_Final(md: *mut u8, c: *mut CcSha256Ctx) -> i32;
    }
    #[inline]
    pub fn digest_parts(parts: &[&[u8]]) -> [u8; 32] {
        let mut ctx = CcSha256Ctx {
            count: [0; 2],
            hash: [0; 8],
            wbuf: [0; 16],
        };
        let mut out = [0u8; 32];
        // SAFETY: `ctx` matches macOS `<CommonCrypto/CommonDigest.h>` `CC_SHA256_CTX`
        // (`CC_LONG` = `uint32_t`), `out` has 32 writable bytes, and each slice is valid.
        unsafe {
            CC_SHA256_Init(&mut ctx);
            for part in parts {
                for chunk in part.chunks(u32::MAX as usize) {
                    CC_SHA256_Update(&mut ctx, chunk.as_ptr() as *const _, chunk.len() as u32);
                }
            }
            CC_SHA256_Final(out.as_mut_ptr(), &mut ctx);
        }
        out
    }
}

#[cfg(not(target_os = "macos"))]
mod platform_sha256 {
    use super::{Digest, Sha256};
    #[inline]
    pub fn digest_parts(parts: &[&[u8]]) -> [u8; 32] {
        let mut hasher = Sha256::new();
        for part in parts {
            hasher.update(part);
        }
        hasher.finalize().into()
    }
}

#[inline]
pub fn sha256_parts(parts: &[&[u8]]) -> String {
    let raw = platform_sha256::digest_parts(parts);
    let mut out = String::with_capacity(64);
    for byte in raw {
        out.push(HEX[(byte >> 4) as usize] as char);
        out.push(HEX[(byte & 0xf) as usize] as char);
    }
    out
}

#[inline]
pub fn sha256(bytes: &[u8]) -> String {
    sha256_parts(&[bytes])
}
pub fn digest(value: &Value) -> String {
    sha256(canonical(value).as_bytes())
}
pub fn quote(value: &str) -> String {
    let mut out = String::with_capacity(value.len() + 2);
    write_quoted(&mut out, value);
    out
}
const HEX: &[u8; 16] = b"0123456789abcdef";
/// The canonical (Python `json.dumps(ensure_ascii=True)`-compatible) quoting of `value`,
/// appended to `out`. Runs of plain printable ASCII are copied at once; every other scalar is
/// escaped as before (`\uXXXX` per UTF-16 unit, lowercase hex). Same bytes as the former
/// per-character `write!` loop, without the formatting machinery (design/native-performance.md).
fn write_quoted(out: &mut String, value: &str) {
    out.push('"');
    let bytes = value.as_bytes();
    let mut run = 0;
    let mut i = 0;
    while i < bytes.len() {
        let b = bytes[i];
        if (b' '..=b'~').contains(&b) && b != b'"' && b != b'\\' {
            i += 1;
            continue;
        }
        out.push_str(&value[run..i]);
        if b < 0x80 {
            match b {
                b'"' => out.push_str("\\\""),
                b'\\' => out.push_str("\\\\"),
                b'\n' => out.push_str("\\n"),
                b'\r' => out.push_str("\\r"),
                b'\t' => out.push_str("\\t"),
                0x08 => out.push_str("\\b"),
                0x0c => out.push_str("\\f"),
                _ => push_unit(out, b as u16),
            }
            i += 1;
        } else {
            let c = value[i..].chars().next().unwrap();
            let mut units = [0u16; 2];
            for unit in c.encode_utf16(&mut units) {
                push_unit(out, *unit);
            }
            i += c.len_utf8();
        }
        run = i;
    }
    out.push_str(&value[run..]);
    out.push('"');
}
fn push_unit(out: &mut String, unit: u16) {
    out.push_str("\\u");
    for shift in [12, 8, 4, 0] {
        out.push(HEX[((unit >> shift) & 0xf) as usize] as char);
    }
}
fn float(value: f64) -> String {
    if value == 0.0 {
        return if value.is_sign_negative() {
            "-0.0"
        } else {
            "0.0"
        }
        .into();
    }
    let negative = value.is_sign_negative();
    let raw = ryu::Buffer::new().format_finite(value.abs()).to_string();
    let (base, exponent) = raw
        .split_once(['e', 'E'])
        .map(|(b, e)| (b, e.parse::<i32>().unwrap()))
        .unwrap_or((&raw, 0));
    let decimal = base.find('.').unwrap_or(base.len()) as i32 + exponent;
    let digits = base.replace('.', "");
    let first = digits.bytes().position(|c| c != b'0').unwrap();
    let exp = decimal - first as i32 - 1;
    let significant = digits[first..].trim_end_matches('0');
    let mut out = if negative {
        String::from("-")
    } else {
        String::new()
    };
    if !(-4..16).contains(&exp) {
        out.push(significant.as_bytes()[0] as char);
        if significant.len() > 1 {
            out.push('.');
            out.push_str(&significant[1..]);
        }
        write!(
            &mut out,
            "e{}{abs:02}",
            if exp < 0 { "-" } else { "+" },
            abs = exp.abs()
        )
        .unwrap();
    } else if exp < 0 {
        out.push_str("0.");
        out.push_str(&"0".repeat((-exp - 1) as usize));
        out.push_str(significant);
    } else {
        let width = exp as usize + 1;
        if significant.len() <= width {
            out.push_str(significant);
            out.push_str(&"0".repeat(width - significant.len()));
            out.push_str(".0");
        } else {
            out.push_str(&significant[..width]);
            out.push('.');
            out.push_str(&significant[width..]);
        }
    }
    out
}
pub fn canonical(value: &Value) -> String {
    let mut out = String::new();
    write_canonical(&mut out, value);
    out
}
/// `canonical` into one growing buffer: the same text the former recursive `format!`/`join`
/// version produced, without an intermediate `String` per element and per key.
fn write_canonical(out: &mut String, value: &Value) {
    match value {
        Value::Null => out.push_str("null"),
        Value::Bool(v) => out.push_str(if *v { "true" } else { "false" }),
        Value::String(v) => write_quoted(out, v),
        Value::Number(n) => {
            if n.is_f64() {
                out.push_str(&float(n.as_f64().unwrap()));
            } else {
                out.push_str(&n.to_string());
            }
        }
        Value::Array(xs) => {
            out.push('[');
            for (i, x) in xs.iter().enumerate() {
                if i > 0 {
                    out.push(',');
                }
                write_canonical(out, x);
            }
            out.push(']');
        }
        Value::Object(xs) => {
            let mut keys = xs.keys().collect::<Vec<_>>();
            keys.sort();
            out.push('{');
            for (i, k) in keys.iter().enumerate() {
                if i > 0 {
                    out.push(',');
                }
                write_quoted(out, k);
                out.push(':');
                write_canonical(out, &xs[*k]);
            }
            out.push('}');
        }
    }
}

/// Reject duplicate keys/nonfinite syntax before an IR/host trust boundary.
/// A lexical nesting bound precedes recursive serde decoding.
pub fn parse_strict(raw: &[u8]) -> Result<Value, String> {
    parse_json::<true>(raw)
}
/// CLI inputs retain Python JSON last-key-wins behavior; IR/foreign remain strict.
pub fn parse_inputs(raw: &[u8]) -> Result<Value, String> {
    // Fast single-pass path: serde_json's built-in 128-level recursion limit guards normal
    // inputs without a separate pre-scan over `raw`. If nesting exceeds 128 (up to the
    // language's 2048 lexical JSON bound), fall back to `check_json_depth` + unbounded parse.
    match serde_json::from_slice::<Value>(raw) {
        Ok(value) => Ok(value),
        Err(err) if err.to_string().contains("recursion limit exceeded") => parse_json::<false>(raw),
        Err(err) => Err(err.to_string()),
    }
}
fn check_json_depth(raw: &[u8]) -> Result<(), String> {
    let mut depth = 0usize;
    let mut quoted = false;
    let mut escape = false;
    for &byte in raw {
        if quoted {
            if escape {
                escape = false;
            } else if byte == b'\\' {
                escape = true;
            } else if byte == b'"' {
                quoted = false;
            }
        } else {
            match byte {
                b'"' => quoted = true,
                b'{' | b'[' => {
                    depth += 1;
                    if depth > 2048 {
                        return Err("JSON nesting exceeds2048".into());
                    }
                }
                b'}' | b']' => depth = depth.saturating_sub(1),
                _ => {}
            }
        }
    }
    Ok(())
}
fn parse_json<const REJECT: bool>(raw: &[u8]) -> Result<Value, String> {
    use serde::de::{Deserialize, Deserializer, Error, MapAccess, SeqAccess, Visitor};
    use std::fmt;
    check_json_depth(raw)?;
    if !REJECT {
        // Non-strict mode (`parse_inputs`) matches `serde_json::Value`'s native last-key-wins
        // semantics and strict RFC 8259 finite-number grammar directly, avoiding custom-visitor
        // string-copy overhead on large inputs.
        let mut decoder = serde_json::Deserializer::from_slice(raw);
        decoder.disable_recursion_limit();
        let value = Value::deserialize(&mut decoder).map_err(|e| e.to_string())?;
        decoder.end().map_err(|e| e.to_string())?;
        return Ok(value);
    }
    struct Strict<const REJECT: bool>(Value);
    impl<'de, const REJECT: bool> Deserialize<'de> for Strict<REJECT> {
        fn deserialize<D: Deserializer<'de>>(d: D) -> Result<Self, D::Error> {
            struct V<const REJECT: bool>;
            impl<'de, const REJECT: bool> Visitor<'de> for V<REJECT> {
                type Value = Strict<REJECT>;
                fn expecting(&self, f: &mut fmt::Formatter) -> fmt::Result {
                    write!(f, "strict JSON")
                }
                fn visit_bool<E: Error>(self, v: bool) -> Result<Strict<REJECT>, E> {
                    Ok(Strict(Value::Bool(v)))
                }
                fn visit_i64<E: Error>(self, v: i64) -> Result<Strict<REJECT>, E> {
                    Ok(Strict(Value::from(v)))
                }
                fn visit_u64<E: Error>(self, v: u64) -> Result<Strict<REJECT>, E> {
                    Ok(Strict(Value::from(v)))
                }
                fn visit_f64<E: Error>(self, v: f64) -> Result<Strict<REJECT>, E> {
                    serde_json::Number::from_f64(v)
                        .map(|n| Strict(Value::Number(n)))
                        .ok_or_else(|| E::custom("Nonfinite number"))
                }
                fn visit_str<E: Error>(self, v: &str) -> Result<Strict<REJECT>, E> {
                    Ok(Strict(Value::String(v.into())))
                }
                fn visit_string<E: Error>(self, v: String) -> Result<Strict<REJECT>, E> {
                    Ok(Strict(Value::String(v)))
                }
                fn visit_none<E: Error>(self) -> Result<Strict<REJECT>, E> {
                    Ok(Strict(Value::Null))
                }
                fn visit_unit<E: Error>(self) -> Result<Strict<REJECT>, E> {
                    Ok(Strict(Value::Null))
                }
                fn visit_seq<A: SeqAccess<'de>>(
                    self,
                    mut seq: A,
                ) -> Result<Strict<REJECT>, A::Error> {
                    let mut xs = vec![];
                    while let Some(Strict(v)) = seq.next_element::<Strict<REJECT>>()? {
                        xs.push(v);
                    }
                    Ok(Strict(Value::Array(xs)))
                }
                fn visit_map<A: MapAccess<'de>>(
                    self,
                    mut map: A,
                ) -> Result<Strict<REJECT>, A::Error> {
                    let mut xs = serde_json::Map::new();
                    while let Some((k, Strict(v))) = map.next_entry::<String, Strict<REJECT>>()? {
                        if xs.insert(k, v).is_some() && REJECT {
                            return Err(A::Error::custom("Duplicate JSON key"));
                        }
                    }
                    Ok(Strict(Value::Object(xs)))
                }
            }
            d.deserialize_any(V::<REJECT>)
        }
    }
    let mut decoder = serde_json::Deserializer::from_slice(raw);
    decoder.disable_recursion_limit();
    let Strict(value) = Strict::<REJECT>::deserialize(&mut decoder).map_err(|e| e.to_string())?;
    decoder.end().map_err(|e| e.to_string())?;
    Ok(value)
}
