// SPDX-License-Identifier: Apache-2.0
//! Canonical Python ensure_ascii=True, sort_keys=True, separators=(',',':').
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::fmt::Write;

pub fn sha256(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}
pub fn digest(value: &Value) -> String {
    sha256(canonical(value).as_bytes())
}
pub fn quote(value: &str) -> String {
    let mut out = String::from("\"");
    for c in value.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            '\x08' => out.push_str("\\b"),
            '\x0c' => out.push_str("\\f"),
            c if (' '..='~').contains(&c) => out.push(c),
            c => {
                let mut units = [0u16; 2];
                for unit in c.encode_utf16(&mut units) {
                    write!(&mut out, "\\u{unit:04x}").unwrap();
                }
            }
        }
    }
    out.push('"');
    out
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
    match value {
        Value::Null => "null".into(),
        Value::Bool(v) => v.to_string(),
        Value::String(v) => quote(v),
        Value::Number(n) => {
            if n.is_f64() {
                float(n.as_f64().unwrap())
            } else {
                n.to_string()
            }
        }
        Value::Array(xs) => format!(
            "[{}]",
            xs.iter().map(canonical).collect::<Vec<_>>().join(",")
        ),
        Value::Object(xs) => {
            let mut keys = xs.keys().collect::<Vec<_>>();
            keys.sort();
            format!(
                "{{{}}}",
                keys.iter()
                    .map(|k| format!("{}:{}", quote(k), canonical(&xs[*k])))
                    .collect::<Vec<_>>()
                    .join(",")
            )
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
    parse_json::<false>(raw)
}
fn parse_json<const REJECT: bool>(raw: &[u8]) -> Result<Value, String> {
    use serde::de::{Deserialize, Deserializer, Error, MapAccess, SeqAccess, Visitor};
    use std::fmt;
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
