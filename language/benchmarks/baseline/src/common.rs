// SPDX-License-Identifier: AGPL-3.0-or-later
//! Shared helpers for the VAL-C-BENCH Rust baselines: argument handling, JSON
//! input, structured output, and the canonical JSON + SHA-256 identity used by
//! the Primordial durable runtime (Python `json.dumps(sort_keys=True,
//! separators=(",",":"), ensure_ascii=True)`).
#![allow(dead_code)]
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::collections::HashMap;

/// Command-line discipline equal to the Primordial native CLI's: `--json` and
/// `--timing` take no value, every other `--option` takes one, and a repeated option
/// is `E_ARGUMENT "Duplicate option"` rather than last-wins.
pub fn options() -> HashMap<String, String> {
    let mut map = HashMap::new();
    let mut args = std::env::args().skip(1);
    while let Some(flag) = args.next() {
        if flag == "--json" || flag == "--timing" {
            if map.insert(flag, String::new()).is_some() {
                error("E_ARGUMENT", "Duplicate option");
            }
            continue;
        }
        match args.next() {
            Some(value) if flag.starts_with("--") => {
                if map.insert(flag, value).is_some() {
                    error("E_ARGUMENT", "Duplicate option");
                }
            }
            _ => error("E_ARGUMENT", &format!("Unknown or incomplete option {}", flag)),
        }
    }
    map
}

pub fn read_input(options: &HashMap<String, String>) -> Value {
    let raw = match (options.get("--input-file"), options.get("--inputs")) {
        (Some(path), None) => match std::fs::read(path) {
            Ok(bytes) => bytes,
            Err(err) => error("E_INPUT", &format!("Cannot read input file: {}", err)),
        },
        (None, Some(inline)) => inline.as_bytes().to_vec(),
        _ => error("E_ARGUMENT", "Exactly one of --input-file or --inputs is required"),
    };
    match serde_json::from_slice::<Value>(&raw) {
        Ok(value) => value,
        Err(err) => error("E_INPUT", &format!("Malformed JSON input: {}", err)),
    }
}

pub fn i64_list(input: &Value, key: &str) -> Vec<i64> {
    let Some(items) = input.get(key).and_then(Value::as_array) else {
        error("E_INPUT_TYPE", &format!("Expected List<I64> for {}", key))
    };
    items
        .iter()
        .map(|v| match v.as_i64() {
            Some(n) if !v.is_boolean() => n,
            _ => error("E_INPUT_TYPE", "Expected I64"),
        })
        .collect()
}

pub fn text_list(input: &Value, key: &str) -> Vec<String> {
    let Some(items) = input.get(key).and_then(Value::as_array) else {
        error("E_INPUT_TYPE", &format!("Expected List<Text> for {}", key))
    };
    items
        .iter()
        .map(|v| match v.as_str() {
            Some(s) => s.to_string(),
            None => error("E_INPUT_TYPE", "Expected Text"),
        })
        .collect()
}

pub fn text(input: &Value, key: &str) -> String {
    match input.get(key).and_then(Value::as_str) {
        Some(s) => s.to_string(),
        None => error("E_INPUT_TYPE", &format!("Expected Text for {}", key)),
    }
}

/// Opt-in in-process phase timing (`--timing`), the same shape and clocks as the
/// Primordial native CLI's: `CLOCK_PROCESS_CPUTIME_ID` for process CPU, a
/// monotonic `Instant` for wall, one JSON line on stderr after the kernel (typed
/// input decoding, the workload, building the result value) has finished.
pub struct Timing {
    cpu_start: f64,
    wall_start: std::time::Instant,
}

pub fn process_cpu_seconds() -> f64 {
    // SAFETY: `ts` is a valid, writable timespec for the duration of the call.
    let mut ts: libc::timespec = unsafe { std::mem::zeroed() };
    if unsafe { libc::clock_gettime(libc::CLOCK_PROCESS_CPUTIME_ID, &mut ts) } != 0 {
        return f64::NAN;
    }
    ts.tv_sec as f64 + ts.tv_nsec as f64 / 1e9
}

pub fn timing_start(options: &HashMap<String, String>) -> Option<Timing> {
    options.contains_key("--timing").then(|| Timing {
        cpu_start: process_cpu_seconds(),
        wall_start: std::time::Instant::now(),
    })
}

pub fn timing_report(timing: Option<Timing>) {
    if let Some(timing) = timing {
        let cpu_end = process_cpu_seconds();
        eprintln!(
            "{}",
            serde_json::json!({"timing": {"schema": "primordial-timing-1", "startup_cpu_seconds": timing.cpu_start,
                "kernel_cpu_seconds": cpu_end - timing.cpu_start, "kernel_wall_seconds": timing.wall_start.elapsed().as_secs_f64()}})
        );
    }
}

/// Checked i64 addition with the workloads' overflow diagnostic (ops/evaluation-protocol.md:
/// baselines use checked arithmetic, never wrapping release semantics).
pub fn checked_add(a: i64, b: i64) -> i64 {
    match a.checked_add(b) {
        Some(sum) => sum,
        None => error("E_OVERFLOW", "Checked I64 arithmetic overflow"),
    }
}

/// A length as I64; Rust allocations are bounded by `isize::MAX` so this cannot fail
/// on a 64-bit target, but the conversion is checked rather than cast.
pub fn count(n: usize) -> i64 {
    match i64::try_from(n) {
        Ok(value) => value,
        Err(_) => error("E_OVERFLOW", "Checked I64 arithmetic overflow"),
    }
}

pub fn complete(value: Value) -> ! {
    println!(
        "{}",
        serde_json::json!({"status": "complete", "value": value, "baseline": "rust-baseline-1"})
    );
    std::process::exit(0)
}

pub fn error(code: &str, message: &str) -> ! {
    println!(
        "{}",
        serde_json::json!({"status": "error", "diagnostic": {"code": code, "message": message}})
    );
    std::process::exit(1)
}

/// Python `ensure_ascii` string escaping: everything outside U+0020..U+007E is
/// escaped; `"` and `\` are escaped; `\n \r \t \b \f` use short forms; other
/// controls and DEL become `\u00XX`; scalars above U+FFFF become surrogate pairs.
pub fn escape_ascii(text: &str, out: &mut String) {
    out.push('"');
    for c in text.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            '\u{08}' => out.push_str("\\b"),
            '\u{0c}' => out.push_str("\\f"),
            ' '..='~' => out.push(c),
            _ => {
                let code = c as u32;
                if code <= 0xFFFF {
                    out.push_str(&format!("\\u{:04x}", code));
                } else {
                    let v = code - 0x10000;
                    out.push_str(&format!("\\u{:04x}\\u{:04x}", 0xD800 + (v >> 10), 0xDC00 + (v & 0x3FF)));
                }
            }
        }
    }
    out.push('"');
}

pub fn canonical(value: &Value) -> String {
    let mut out = String::new();
    write_canonical(value, &mut out);
    out
}

fn write_canonical(value: &Value, out: &mut String) {
    match value {
        Value::Null => out.push_str("null"),
        Value::Bool(b) => out.push_str(if *b { "true" } else { "false" }),
        Value::Number(n) => out.push_str(&n.to_string()),
        Value::String(s) => escape_ascii(s, out),
        Value::Array(items) => {
            out.push('[');
            for (i, item) in items.iter().enumerate() {
                if i > 0 {
                    out.push(',');
                }
                write_canonical(item, out);
            }
            out.push(']');
        }
        Value::Object(map) => {
            // serde_json without `preserve_order` keeps keys sorted (BTreeMap).
            let mut keys: Vec<&String> = map.keys().collect();
            keys.sort();
            out.push('{');
            for (i, key) in keys.iter().enumerate() {
                if i > 0 {
                    out.push(',');
                }
                escape_ascii(key, out);
                out.push(':');
                write_canonical(&map[*key], out);
            }
            out.push('}');
        }
    }
}

pub fn sha256_hex(data: &str) -> String {
    let digest = Sha256::digest(data.as_bytes());
    let mut out = String::with_capacity(64);
    for byte in digest {
        out.push_str(&format!("{:02x}", byte));
    }
    out
}

pub fn digest(value: &Value) -> String {
    sha256_hex(&canonical(value))
}
