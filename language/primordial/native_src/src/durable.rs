// SPDX-License-Identifier: Apache-2.0
//! Schema2 journal compatible with the reference host. No database lock spans
//! provider execution, foreign invocation, or a child join.
use crate::{
    artifacts::{self, failure, handle, opaque, outcome},
    capabilities::Capabilities,
    children::TaskGroup,
    codec::{canonical, digest, parse_strict, quote, sha256, sha256_parts},
    diagnostic::{fail, Control, Diagnostic, NResult},
    execution::Host,
    foreign::{validate_plain, Registry},
    mailbox,
    process::{subscription_environment, Budget, Cancellation},
    providers::{Provider, ProviderResult},
};
use rusqlite::{params, Connection, OptionalExtension};
use serde_json::{json, Map as JsonMap, Value};
use std::{
    collections::{BTreeMap, BTreeSet, HashSet},
    fs::{self, File, OpenOptions},
    io::Read,
    os::unix::{ffi::OsStrExt, fs::OpenOptionsExt, process::CommandExt},
    path::{Path, PathBuf},
    process::{Command, Stdio},
    sync::{Arc, Mutex, OnceLock},
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};

/// Hosts open in this process, by token (reference: `general_runtime._LIVE_HOSTS`): a holder in
/// this process is alive exactly while its host is open, so sequential runs in one process can
/// retry a model call and concurrent children in one process cannot duplicate each other's.
static LIVE_HOSTS: OnceLock<Mutex<HashSet<String>>> = OnceLock::new();
fn live_hosts() -> &'static Mutex<HashSet<String>> {
    LIVE_HOSTS.get_or_init(|| Mutex::new(HashSet::new()))
}
/// Liveness of the host that issued an intent, on this machine (reference `holder_alive`): a
/// malformed holder is never retried; an existing process the caller may not signal is alive.
fn holder_alive(holder: &Value) -> bool {
    let pid = match holder.get("pid").and_then(Value::as_i64) {
        Some(pid) if pid > 0 => pid,
        _ => return true,
    };
    let token = match holder.get("token").and_then(Value::as_str) {
        Some(token) => token,
        None => return true,
    };
    if pid == std::process::id() as i64 {
        return live_hosts().lock().unwrap().contains(token);
    }
    let Ok(pid) = libc::pid_t::try_from(pid) else {
        return true; // not a pid this platform can express: alive, never retried (both engines)
    };
    if unsafe { libc::kill(pid, 0) } == 0 {
        return true;
    }
    std::io::Error::last_os_error().raw_os_error() != Some(libc::ESRCH)
}
/// Journaled external-call attempts of a run: one row per intent plus one marker row per retry
/// (`<address>/retry/<n>`), so the budget is a row count (reference `_calls_reserved`).
fn calls_reserved(db: &Connection, run_id: &str) -> NResult<u64> {
    Ok(db
        .prepare_cached("SELECT count(*) FROM g_intents WHERE run=?")?
        .query_row([run_id], |r| r.get(0))?)
}
const RETRY_MARK: &str = "/retry/";
/// The re-issue bounds are host budgets (`Budget::max_provider_faults`, `max_invalid_answers`,
/// defaults 2; B2 step 2, reference `Budget`).
/// Bytes of a rejected answer kept in its marker row, cut on a character boundary (reference
/// INVALID_TEXT_KEPT).
const INVALID_TEXT_KEPT: usize = 4096;
/// Validate a canonical TypeSpec JSON descriptor passed to `derive_typed<T>`.
fn validate_type_spec(spec: &Value) -> NResult<()> {
    let bad = || Diagnostic::new("E_HOST_VALUE", "Malformed derive_typed type descriptor");
    let obj = spec.as_object().ok_or_else(bad)?;
    if obj.len() != 3 || !obj.contains_key("type") || !obj.contains_key("root") || !obj.contains_key("defs") {
        return Err(bad().into());
    }
    let ty_str = obj["type"].as_str().ok_or_else(bad)?;
    if ty_str.is_empty() {
        return Err(bad().into());
    }
    let defs = obj["defs"].as_object().ok_or_else(bad)?;
    fn check_node(node: &Value, defs: &JsonMap<String, Value>, depth: usize) -> NResult<()> {
        if depth > 128 {
            return fail("E_HOST_VALUE", "Type descriptor nesting exceeds 128");
        }
        if let Some(s) = node.as_str() {
            if matches!(s, "I64" | "Bool" | "Text" | "Unit") {
                return Ok(());
            }
            return fail("E_HOST_VALUE", "Unsupported primitive in derive_typed");
        }
        if let Some(o) = node.as_object() {
            if o.len() == 1 {
                if let Some(elem) = o.get("list") {
                    return check_node(elem, defs, depth + 1);
                }
                if let Some(r) = o.get("ref").and_then(Value::as_str) {
                    if defs.contains_key(r) {
                        return Ok(());
                    }
                }
            }
        }
        fail("E_HOST_VALUE", "Malformed type node in derive_typed")
    }
    for body in defs.values() {
        let bo = body.as_object().ok_or_else(bad)?;
        match bo.get("kind").and_then(Value::as_str) {
            Some("record") if bo.len() == 2 => {
                let fields = bo.get("fields").and_then(Value::as_array).ok_or_else(bad)?;
                let mut seen = HashSet::new();
                for item in fields {
                    let pair = item.as_array().filter(|xs| xs.len() == 2).ok_or_else(bad)?;
                    let fname = pair[0].as_str().ok_or_else(bad)?;
                    if !seen.insert(fname) {
                        return Err(bad().into());
                    }
                    check_node(&pair[1], defs, 1)?;
                }
            }
            Some("union") if bo.len() == 2 => {
                let variants = bo
                    .get("variants")
                    .and_then(Value::as_array)
                    .filter(|xs| !xs.is_empty())
                    .ok_or_else(bad)?;
                let mut seen = HashSet::new();
                for item in variants {
                    let pair = item.as_array().filter(|xs| xs.len() == 2).ok_or_else(bad)?;
                    let vname = pair[0].as_str().ok_or_else(bad)?;
                    if !seen.insert(vname) {
                        return Err(bad().into());
                    }
                    let ps = pair[1].as_array().ok_or_else(bad)?;
                    for pt in ps {
                        check_node(pt, defs, 1)?;
                    }
                }
            }
            _ => return Err(bad().into()),
        }
    }
    check_node(&obj["root"], defs, 0)
}

/// Compile a canonical TypeSpec descriptor into a JSON Schema wrapped in `{"answer": ...}`,
/// byte-identical to Python `general_runtime.py::type_spec_to_schema`.
fn type_spec_to_schema(spec: &Value) -> Value {
    let defs = spec["defs"].as_object().unwrap();
    let mut cycle_names: BTreeSet<String> = BTreeSet::new();
    fn find_cycles(
        node: &Value,
        defs: &JsonMap<String, Value>,
        active: &mut BTreeSet<String>,
        cycles: &mut BTreeSet<String>,
    ) {
        if node.is_string() {
            return;
        }
        if let Some(elem) = node.get("list") {
            find_cycles(elem, defs, active, cycles);
            return;
        }
        if let Some(name) = node.get("ref").and_then(Value::as_str) {
            if active.contains(name) {
                cycles.insert(name.to_string());
                return;
            }
            active.insert(name.to_string());
            let body = &defs[name];
            if body["kind"] == "record" {
                for f in body["fields"].as_array().unwrap() {
                    find_cycles(&f[1], defs, active, cycles);
                }
            } else {
                for v in body["variants"].as_array().unwrap() {
                    for p in v[1].as_array().unwrap() {
                        find_cycles(p, defs, active, cycles);
                    }
                }
            }
            active.remove(name);
        }
    }
    let mut active = BTreeSet::new();
    find_cycles(&spec["root"], defs, &mut active, &mut cycle_names);

    let mut schema_defs: JsonMap<String, Value> = JsonMap::new();
    fn convert(
        node: &Value,
        defs: &JsonMap<String, Value>,
        active: &mut BTreeSet<String>,
        cycles: &BTreeSet<String>,
        schema_defs: &mut JsonMap<String, Value>,
    ) -> Value {
        if let Some(s) = node.as_str() {
            return match s {
                "I64" => json!({"type": "integer"}),
                "Bool" => json!({"type": "boolean"}),
                "Text" => json!({"type": "string"}),
                _ => json!({"type": "null"}),
            };
        }
        if let Some(elem) = node.get("list") {
            return json!({"type": "array", "items": convert(elem, defs, active, cycles, schema_defs)});
        }
        let name = node["ref"].as_str().unwrap();
        if active.contains(name) {
            return json!({"$ref": format!("#/$defs/{name}")});
        }
        active.insert(name.to_string());
        let body = &defs[name];
        let res = if body["kind"] == "record" {
            let mut props = JsonMap::new();
            let mut req = Vec::new();
            for f in body["fields"].as_array().unwrap() {
                let fn_ = f[0].as_str().unwrap();
                props.insert(fn_.into(), convert(&f[1], defs, active, cycles, schema_defs));
                req.push(json!(fn_));
            }
            json!({"type": "object", "properties": props, "required": req, "additionalProperties": false})
        } else {
            let variants = body["variants"].as_array().unwrap();
            let all_nullary = variants.iter().all(|v| v[1].as_array().unwrap().is_empty());
            if all_nullary {
                let names: Vec<Value> = variants.iter().map(|v| v[0].clone()).collect();
                json!({"type": "string", "enum": names})
            } else {
                let mut alts = Vec::with_capacity(variants.len());
                for v in variants {
                    let vn = v[0].as_str().unwrap();
                    let ps = v[1].as_array().unwrap();
                    let vals_schema = if ps.is_empty() {
                        json!({"type": "array", "maxItems": 0})
                    } else {
                        let items: Vec<Value> = ps
                            .iter()
                            .map(|p| convert(p, defs, active, cycles, schema_defs))
                            .collect();
                        json!({"type": "array", "prefixItems": items, "minItems": ps.len(), "maxItems": ps.len()})
                    };
                    alts.push(json!({
                        "type": "object",
                        "properties": {"tag": {"const": vn}, "values": vals_schema},
                        "required": ["tag", "values"],
                        "additionalProperties": false
                    }));
                }
                json!({"anyOf": alts})
            }
        };
        active.remove(name);
        if cycles.contains(name) {
            schema_defs.insert(name.to_string(), res.clone());
        }
        res
    }
    let answer = convert(&spec["root"], defs, &mut active, &cycle_names, &mut schema_defs);
    let mut out = json!({"type": "object", "properties": {"answer": answer}, "required": ["answer"], "additionalProperties": false});
    if !cycle_names.is_empty() {
        for name in &cycle_names {
            if !schema_defs.contains_key(name) {
                let v = convert(&json!({"ref": name}), defs, &mut active, &cycle_names, &mut schema_defs);
                schema_defs.insert(name.clone(), v);
            }
        }
        out["$defs"] = Value::Object(schema_defs);
    }
    out
}

/// Strictly validate and convert a decoded JSON value into Primordial's canonical value
/// representation for `node`, mirroring Python `general_runtime.py::decode_typed_value`.
fn decode_typed_value(
    raw: &Value,
    node: &Value,
    defs: &JsonMap<String, Value>,
    depth: usize,
    canonical_only: bool,
) -> Result<Value, String> {
    if depth > 128 {
        return Err("Runtime value nesting exceeds 128".into());
    }
    if let Some(s) = node.as_str() {
        return match s {
            "I64" => raw
                .as_i64()
                .map(|n| json!(n))
                .ok_or_else(|| "expected I64".into()),
            "Bool" => raw
                .as_bool()
                .map(|b| json!(b))
                .ok_or_else(|| "expected Bool".into()),
            "Text" => {
                let st = raw.as_str().ok_or_else(|| "expected Text".to_string())?;
                artifacts::text(raw).map_err(|_| "Text exceeds limit".to_string())?;
                Ok(json!(st))
            }
            _ => {
                if raw.is_null() {
                    Ok(Value::Null)
                } else {
                    Err("expected Unit null".into())
                }
            }
        };
    }
    if let Some(elem) = node.get("list") {
        let arr = raw.as_array().ok_or_else(|| "expected List array".to_string())?;
        if arr.len() > 1_000_000 {
            return Err("List exceeds 1000000 values".into());
        }
        let mut out = Vec::with_capacity(arr.len());
        for item in arr {
            out.push(decode_typed_value(item, elem, defs, depth + 1, canonical_only)?);
        }
        return Ok(Value::Array(out));
    }
    let name = node["ref"].as_str().unwrap();
    let body = &defs[name];
    if body["kind"] == "record" {
        let obj = raw
            .as_object()
            .ok_or_else(|| format!("expected record object for {name}"))?;
        let fields_obj = if obj.len() == 2
            && obj.get("$type").and_then(Value::as_str) == Some(name)
            && obj.get("fields").and_then(Value::as_object).is_some()
        {
            obj["fields"].as_object().unwrap()
        } else if !canonical_only {
            obj
        } else {
            return Err(format!("expected canonical record for {name}"));
        };
        let expected_fields = body["fields"].as_array().unwrap();
        if fields_obj.len() != expected_fields.len() {
            return Err(format!("record fields mismatch for {name}"));
        }
        let mut out_fields = JsonMap::new();
        for f in expected_fields {
            let fn_ = f[0].as_str().unwrap();
            let fv = fields_obj
                .get(fn_)
                .ok_or_else(|| format!("record fields mismatch for {name}"))?;
            out_fields.insert(
                fn_.into(),
                decode_typed_value(fv, &f[1], defs, depth + 1, canonical_only)?,
            );
        }
        let mut rec = JsonMap::new();
        rec.insert("$type".into(), json!(name));
        rec.insert("fields".into(), Value::Object(out_fields));
        return Ok(Value::Object(rec));
    }
    let variants = body["variants"].as_array().unwrap();
    if !canonical_only {
        if let Some(tag) = raw.as_str() {
            if variants
                .iter()
                .any(|v| v[0].as_str() == Some(tag) && v[1].as_array().unwrap().is_empty())
            {
                return Ok(json!({"$type": name, "tag": tag, "values": []}));
            }
            return Err(format!("unknown nullary union tag for {name}"));
        }
    }
    let obj = raw
        .as_object()
        .ok_or_else(|| format!("expected union value for {name}"))?;
    let (tag, vals) = if obj.len() == 3
        && obj.get("$type").and_then(Value::as_str) == Some(name)
        && obj.contains_key("tag")
        && obj.contains_key("values")
    {
        (&obj["tag"], &obj["values"])
    } else if !canonical_only && obj.len() == 2 && obj.contains_key("tag") && obj.contains_key("values") {
        (&obj["tag"], &obj["values"])
    } else {
        return Err(format!("malformed union object for {name}"));
    };
    let tag_str = tag
        .as_str()
        .ok_or_else(|| format!("union tag or payload mismatch for {name}"))?;
    let vals_arr = vals
        .as_array()
        .ok_or_else(|| format!("union tag or payload mismatch for {name}"))?;
    let expected_ps = variants
        .iter()
        .find(|v| v[0].as_str() == Some(tag_str))
        .map(|v| v[1].as_array().unwrap())
        .ok_or_else(|| format!("union tag or payload mismatch for {name}"))?;
    if vals_arr.len() != expected_ps.len() {
        return Err(format!("union tag or payload mismatch for {name}"));
    }
    let mut decoded = Vec::with_capacity(vals_arr.len());
    for (v, pt) in vals_arr.iter().zip(expected_ps) {
        decoded.push(decode_typed_value(v, pt, defs, depth + 1, canonical_only)?);
    }
    Ok(json!({"$type": name, "tag": tag_str, "values": decoded}))
}

/// The sentence appended to a typed model call's prompt (SPEC-v1; reference `shape_tail`).
fn shape_tail(op: &str, args: &[Value]) -> String {
    match op {
        "derive_i64" => "\n\nReply with a single integer and nothing else.".into(),
        "derive_bool" => "\n\nReply with exactly true or false and nothing else.".into(),
        "derive_typed" => format!(
            "\n\nReply with JSON matching this schema and nothing else: {}",
            canonical(&shape_schema(op, args))
        ),
        "derive_choice" => {
            let options: Vec<&str> = args[1].as_array().map(|xs| xs.iter().filter_map(Value::as_str).collect()).unwrap_or_default();
            format!("\n\nReply with exactly one of these words and nothing else: {}.", options.join(", "))
        }
        _ => String::new(),
    }
}
/// The JSON schema a typed call hands the provider (reference `shape_schema`).
fn shape_schema(op: &str, args: &[Value]) -> Value {
    if op == "derive_typed" {
        return type_spec_to_schema(&args[1]);
    }
    let answer = match op {
        "derive_i64" => json!({"type":"integer"}),
        "derive_bool" => json!({"type":"boolean"}),
        _ => json!({"type":"string","enum":args[1]}),
    };
    json!({"type":"object","properties":{"answer":answer},"required":["answer"],"additionalProperties":false})
}
/// Validate a model answer against the declared shape (reference `shape_value`): the provider's
/// structured JSON object with an `answer` member, or plain text.
/// The language's whitespace set (SPEC-v1 `text_split`); both engines trim exactly this.
fn answer_space(c: char) -> bool {
    matches!(c, ' ' | '\t' | '\n' | '\r' | '\u{0b}' | '\u{0c}')
}
/// The first 4 KiB of a rejected answer, cut on a character boundary (reference `kept_text`).
fn kept_text(text: &str) -> String {
    let mut end = INVALID_TEXT_KEPT.min(text.len());
    while end > 0 && !text.is_char_boundary(end) {
        end -= 1;
    }
    text[..end].to_string()
}
fn shape_value(op: &str, args: &[Value], text: &str) -> Result<Value, String> {
    let mut answer = text.trim_matches(answer_space).to_string();
    if op == "derive_typed" {
        let spec = &args[1];
        let defs = spec["defs"].as_object().unwrap();
        let body: Value = serde_json::from_str(&answer).map_err(|_| "not valid JSON".to_string())?;
        if let Some(o) = body.as_object() {
            if o.len() == 1 && o.contains_key("answer") {
                match decode_typed_value(&o["answer"], &spec["root"], defs, 0, false) {
                    Ok(v) => return Ok(v),
                    Err(inner_err) => {
                        if let Some(rname) = spec["root"].get("ref").and_then(Value::as_str) {
                            let rdef = &defs[rname];
                            if rdef["kind"] == "record" {
                                let fs = rdef["fields"].as_array().unwrap();
                                if fs.len() == 1 && fs[0][0].as_str() == Some("answer") {
                                    return decode_typed_value(&body, &spec["root"], defs, 0, false);
                                }
                            }
                        }
                        return Err(inner_err);
                    }
                }
            }
        }
        return decode_typed_value(&body, &spec["root"], defs, 0, false);
    }
    if answer.starts_with('{') {
        let body: Value = serde_json::from_str(&answer).map_err(|_| "not a JSON object".to_string())?;
        let value = body
            .as_object()
            .and_then(|o| o.get("answer"))
            .ok_or_else(|| "JSON without an answer member".to_string())?;
        match op {
            "derive_i64" => return value.as_i64().map(|v| json!(v)).ok_or_else(|| "answer is not an I64".into()),
            "derive_bool" => return value.as_bool().map(|v| json!(v)).ok_or_else(|| "answer is not a boolean".into()),
            _ => {
                answer = value.as_str().ok_or_else(|| "answer is not text".to_string())?.trim_matches(answer_space).to_string();
            }
        }
    }
    let answer = answer.as_str();
    match op {
        "derive_i64" => {
            let digits = answer.strip_prefix('-').unwrap_or(answer);
            let plain = !digits.is_empty()
                && digits.bytes().all(|b| b.is_ascii_digit())
                && (digits == "0" || !digits.starts_with('0'));
            if !plain {
                return Err("not a single integer".into());
            }
            answer.parse::<i64>().map(|v| json!(v)).map_err(|_| "integer out of I64 range".into())
        }
        "derive_bool" => match answer.to_lowercase().as_str() {
            "true" => Ok(json!(true)),
            "false" => Ok(json!(false)),
            _ => Err("not true or false".into()),
        },
        _ => {
            let options: Vec<&str> = args[1].as_array().map(|xs| xs.iter().filter_map(Value::as_str).collect()).unwrap_or_default();
            if options.contains(&answer) {
                return Ok(json!(answer));
            }
            let lower = answer.to_lowercase();
            let matches: Vec<&&str> = options.iter().filter(|o| o.to_lowercase() == lower).collect();
            if matches.len() == 1 {
                Ok(json!(matches[0]))
            } else {
                Err("not one of the options".into())
            }
        }
    }
}
fn is_retry_marker(address: &str) -> bool {
    address.contains(RETRY_MARK)
}

impl From<rusqlite::Error> for Control {
    fn from(error: rusqlite::Error) -> Self {
        Diagnostic::new("E_HOST_IO", error.to_string()).into()
    }
}
const SEMANTICS: &str = "primordial-general-1";
const FORMAT: &str = "primordial-general-2";
/// Python-style repr of code units: `prefix`, single quotes unless the units hold `'` and no
/// `"`, backslash, the quote, tab, newline and return escaped, every other unit below 0x20 or
/// from 0x7f up to `escape_to` as `\xhh`, and the rest literal.
fn python_repr(units: &[u32], prefix: &str, escape_to: u32) -> String {
    let quote = if units.contains(&('\'' as u32)) && !units.contains(&('"' as u32)) { '"' } else { '\'' };
    let mut out = String::from(prefix);
    out.push(quote);
    for &u in units {
        match u {
            0x5c => out.push_str("\\\\"),
            0x09 => out.push_str("\\t"),
            0x0a => out.push_str("\\n"),
            0x0d => out.push_str("\\r"),
            _ if u == quote as u32 => {
                out.push('\\');
                out.push(quote);
            }
            _ if u < 0x20 || (0x7f..=escape_to).contains(&u) => out.push_str(&format!("\\x{u:02x}")),
            _ => out.push(char::from_u32(u).unwrap_or('\u{fffd}')),
        }
    }
    out.push(quote);
    out
}
/// Python's `repr(bytes)`: `\xNN` for every byte outside printable ASCII.
fn bytes_repr(bytes: &[u8]) -> String {
    python_repr(&bytes.iter().map(|&b| b as u32).collect::<Vec<_>>(), "b", 0xff)
}
/// The reference's `runtime.declaration_repr` for valid text: C0 controls, DEL and the C1
/// controls escaped, every other code point literal. Python's own `repr(str)` also escapes
/// what its Unicode database calls non-printable, which differs between interpreters, so it
/// is not the oracle (durable_policy_revalidation_r2 M1).
fn text_repr(text: &str) -> String {
    python_repr(&text.chars().map(|c| c as u32).collect::<Vec<_>>(), "", 0x9f)
}
/// Open an existing store for reading without creating files: the reference's
/// `general_runtime.read_only_uri` rule (shared with the trace lane). A WAL-mode store
/// (header bytes 18/19 == 2) with no `-shm` and no or an empty `-wal` has no live connection,
/// so it is opened `immutable=1`: no `-wal`/`-shm` is created, and the system SQLite accepts
/// it where it refuses a plain read-only open of such a store ("unable to open database
/// file"; durable_policy_revalidation_r2 W1). Every other store opens plain read-only; a
/// missing file is left to SQLite to refuse, as before.
fn open_read_only(path: &Path) -> NResult<Connection> {
    let side = |suffix: &str| -> PathBuf {
        let mut name = path.as_os_str().to_owned();
        name.push(suffix);
        PathBuf::from(name)
    };
    let mut header = [0u8; 100];
    let wal = File::open(path)
        .and_then(|mut file| file.read_exact(&mut header))
        .map(|_| header.starts_with(b"SQLite format 3\0") && header[18] == 2 && header[19] == 2)
        .unwrap_or(false);
    let wal_empty = fs::metadata(side("-wal")).map(|meta| meta.len() == 0).unwrap_or(true);
    if wal && !side("-shm").exists() && wal_empty {
        let real = fs::canonicalize(path).map_err(|e| Diagnostic::new("E_HOST_IO", e.to_string()))?;
        let mut uri = String::from("file:");
        for &b in real.as_os_str().as_bytes() {
            match b {
                b'A'..=b'Z' | b'a'..=b'z' | b'0'..=b'9' | b'-' | b'.' | b'_' | b'~' | b'/' => uri.push(b as char),
                _ => uri.push_str(&format!("%{b:02X}")),
            }
        }
        uri.push_str("?immutable=1");
        return Ok(Connection::open_with_flags(
            uri,
            rusqlite::OpenFlags::SQLITE_OPEN_READ_ONLY | rusqlite::OpenFlags::SQLITE_OPEN_URI,
        )?);
    }
    Ok(Connection::open_with_flags(path, rusqlite::OpenFlags::SQLITE_OPEN_READ_ONLY)?)
}
/// Refuse a store whose `store_meta` declaration names another engine. Runs after the
/// `user_version` check and before any DDL, inside the caller's transaction, so a refusal
/// rolls back with no page written. A store without `store_meta` (never migrated) or
/// without the row passes unchanged. Same code and order as both Python engines.
fn check_declared_meta(db: &Connection) -> NResult<()> {
    let present: i64 = db.query_row(
        "SELECT count(*) FROM sqlite_master WHERE type='table' AND name='store_meta'",
        [],
        |r| r.get(0),
    )?;
    if present == 0 {
        return Ok(());
    }
    for (key, expected) in [("format", FORMAT), ("semantics", SEMANTICS)] {
        let mut statement = db.prepare("SELECT value FROM store_meta WHERE key=?")?;
        // Read the cell as a ValueRef: converting to an owned Value panics on a TEXT cell
        // whose bytes are not UTF-8 (durable_policy_revalidation_r1 N5). Such a cell is a
        // declaration that is not this engine's, judged like any other, with the bytes
        // shown as the reference shows them (Python bytes repr).
        let declared = statement
            .query_map([key], |row| {
                Ok(match row.get_ref(0)? {
                    rusqlite::types::ValueRef::Text(bytes) if bytes == expected.as_bytes() => None,
                    rusqlite::types::ValueRef::Text(bytes) => Some(match std::str::from_utf8(bytes) {
                        Ok(text) => text_repr(text),
                        Err(_) => bytes_repr(bytes),
                    }),
                    other => Some(format!("{other:?}")),
                })
            })?
            .collect::<Result<Vec<_>, _>>()?;
        if let Some(shown) = declared.into_iter().flatten().next() {
            return fail(
                "E_STORE_SEMANTICS",
                format!("Store declares {key} {shown}; this engine is {expected}. Nothing was changed"),
            );
        }
    }
    Ok(())
}
const DDL:[&str;11]=[
"CREATE TABLE IF NOT EXISTS artifacts (id TEXT PRIMARY KEY,body TEXT NOT NULL)",
"CREATE TABLE IF NOT EXISTS g_runs (id TEXT PRIMARY KEY,identity TEXT NOT NULL,result TEXT)",
"CREATE TABLE IF NOT EXISTS g_events (run TEXT REFERENCES g_runs(id),address TEXT,op TEXT NOT NULL,input_hash TEXT NOT NULL,result TEXT NOT NULL,PRIMARY KEY(run,address))",
"CREATE TABLE IF NOT EXISTS g_intents (run TEXT REFERENCES g_runs(id),address TEXT,identity TEXT NOT NULL,PRIMARY KEY(run,address))",
"CREATE TABLE IF NOT EXISTS g_provider_receipts (run TEXT,address TEXT,body TEXT NOT NULL,PRIMARY KEY(run,address))",
"CREATE TABLE IF NOT EXISTS g_reconciliations (receipt_id TEXT PRIMARY KEY,run TEXT,address TEXT,evidence TEXT NOT NULL,UNIQUE(run,address))",
"CREATE TABLE IF NOT EXISTS g_outbox (run TEXT,address TEXT,artifact TEXT REFERENCES artifacts(id),text TEXT NOT NULL,PRIMARY KEY(run,address))",
"CREATE TABLE IF NOT EXISTS g_state (key TEXT PRIMARY KEY,value TEXT NOT NULL,version INTEGER NOT NULL)",
"CREATE TABLE IF NOT EXISTS g_children (run TEXT,id TEXT,source TEXT NOT NULL,state TEXT NOT NULL,PRIMARY KEY(run,id))",
"CREATE TABLE IF NOT EXISTS g_mailboxes (name TEXT PRIMARY KEY,capacity INTEGER NOT NULL,version INTEGER NOT NULL,next_sequence INTEGER NOT NULL)",
"CREATE TABLE IF NOT EXISTS g_messages (mailbox TEXT REFERENCES g_mailboxes(name),message_id TEXT,sequence INTEGER NOT NULL,artifact TEXT REFERENCES artifacts(id),fingerprint TEXT NOT NULL,consumed INTEGER NOT NULL,PRIMARY KEY(mailbox,message_id),UNIQUE(mailbox,sequence))"];

#[derive(Clone)]
pub struct Journal {
    connection: Arc<Mutex<Connection>>,
}
impl Journal {
    pub fn open(path: &Path) -> NResult<Self> {
        OpenOptions::new()
            .create(true)
            .read(true)
            .write(true)
            .mode(0o600)
            .open(path)
            .map_err(|e| Diagnostic::new("E_HOST_IO", e.to_string()))?;
        let db = Connection::open(path)?;
        db.busy_timeout(Duration::from_secs(10))?;
        db.execute_batch("PRAGMA foreign_keys=ON;PRAGMA synchronous=FULL;")?;
        let journal = Self {
            connection: Arc::new(Mutex::new(db)),
        };
        journal.transaction(|db| {
            let version: i64 = db.query_row("PRAGMA user_version", [], |r| r.get(0))?;
            let tables: i64 = db.query_row(
                "SELECT count(*) FROM sqlite_master WHERE type='table'",
                [],
                |r| r.get(0),
            )?;
            if version != 2 && (version != 0 || tables != 0) {
                return fail(
                    "E_STORE_SCHEMA",
                    "General programs require a schema2 store; legacy stores are unchanged",
                );
            }
            check_declared_meta(db)?;
            for ddl in DDL {
                db.execute(ddl, [])?;
            }
            if version == 0 {
                db.execute_batch("PRAGMA user_version=2")?;
            }
            Ok(())
        })?;
        Ok(journal)
    }
    pub fn transaction<T>(&self, operation: impl FnOnce(&Connection) -> NResult<T>) -> NResult<T> {
        self.transaction_and_then(operation, |_, _| {})
    }
    /// Execute `operation` inside `BEGIN IMMEDIATE ... COMMIT` and invoke `on_commit` strictly
    /// after `COMMIT` succeeds while still holding the journal mutex (never on rollback).
    pub fn transaction_and_then<T>(
        &self,
        operation: impl FnOnce(&Connection) -> NResult<T>,
        on_commit: impl FnOnce(&Connection, &T),
    ) -> NResult<T> {
        let db = self
            .connection
            .lock()
            .map_err(|_| Diagnostic::new("E_HOST_IO", "Journal lock was poisoned"))?;
        db.execute_batch("BEGIN IMMEDIATE")?;
        match operation(&db) {
            Ok(value) => match db.execute_batch("COMMIT") {
                Ok(()) => {
                    on_commit(&db, &value);
                    Ok(value)
                }
                Err(error) => {
                    let _ = db.execute_batch("ROLLBACK");
                    Err(error.into())
                }
            },
            Err(error) => {
                let _ = db.execute_batch("ROLLBACK");
                Err(error)
            }
        }
    }
}
#[derive(Clone, Default)]
struct Fault {
    phase: Option<String>,
    address: Option<String>,
    code: i32,
}
impl Fault {
    fn from_options(options: &Value) -> NResult<Self> {
        let Some(config) = options.get("fault").filter(|v| !v.is_null()) else {
            return Ok(Self::default());
        };
        let phase = config
            .get("phase")
            .and_then(Value::as_str)
            .ok_or_else(|| Diagnostic::new("E_CONFIG", "Fault phase required"))?;
        if ![
            "before_commit",
            "after_commit",
            "after_intent",
            "after_response",
            "after_spawn",
        ]
        .contains(&phase)
        {
            return fail("E_CONFIG", "Unknown fault phase");
        }
        let code = config
            .get("exit_code")
            .and_then(Value::as_i64)
            .filter(|n| *n > 0 && *n <= 255)
            .ok_or_else(|| Diagnostic::new("E_CONFIG", "Fault exit code must be 1..255"))?;
        let address = config
            .get("address")
            .filter(|v| !v.is_null())
            .map(|v| {
                v.as_str()
                    .map(str::to_string)
                    .ok_or_else(|| Diagnostic::new("E_CONFIG", "Fault address must be text"))
            })
            .transpose()?;
        Ok(Self {
            phase: Some(phase.into()),
            address,
            code: code as i32,
        })
    }
    fn hit(&self, phase: &str, address: &str) {
        if self.phase.as_deref() == Some(phase)
            && self
                .address
                .as_deref()
                .is_none_or(|target| target == address)
        {
            std::process::exit(self.code);
        }
    }
}

fn state_json(knowledge: &str, storage: &str, access: &str) -> Value {
    json!({
        "$type": "State",
        "fields": {
            "knowledge": {"$type": "Knowledge", "tag": knowledge, "values": []},
            "storage": {"$type": "Storage", "tag": storage, "values": []},
            "access": {"$type": "Access", "tag": access, "values": []},
        }
    })
}

fn valid_state_json(value: &Value) -> bool {
    let Some(obj) = value.as_object() else {
        return false;
    };
    if obj.len() != 2 || obj.get("$type").and_then(Value::as_str) != Some("State") {
        return false;
    }
    let Some(fields) = obj.get("fields").and_then(Value::as_object) else {
        return false;
    };
    if fields.len() != 3 {
        return false;
    }
    let checks: [(&str, &str, &[&str]); 3] = [
        ("knowledge", "Knowledge", &["Known", "Unknown", "Invalid"]),
        ("storage", "Storage", &["Resident", "Recoverable", "Missing"]),
        ("access", "Access", &["Allowed", "Withheld"]),
    ];
    checks.iter().all(|(key, ty_name, tags)| {
        fields.get(*key).and_then(Value::as_object).is_some_and(|v| {
            v.len() == 3
                && v.get("$type").and_then(Value::as_str) == Some(*ty_name)
                && v.get("tag")
                    .and_then(Value::as_str)
                    .is_some_and(|t| tags.contains(&t))
                && v.get("values")
                    .and_then(Value::as_array)
                    .is_some_and(Vec::is_empty)
        })
    })
}

fn signature(
    op: &str,
) -> Option<(
    &'static [&'static str],
    &'static str,
    &'static [&'static str],
)> {
    Some(match op {
        "remember" => (&["Text"], "Artifact<Text>", &["store.write"]),
        "artifact_text" => (&["Artifact<Text>"], "Text", &["store.read"]),
        "derive" => (
            &["Artifact<Text>"],
            "Artifact<Text>",
            &["store.read", "store.write", "model.call"],
        ),
        "derive_try" => (
            &["Artifact<Text>"],
            "Outcome<Artifact<Text>>",
            &["store.read", "store.write", "model.call"],
        ),
        "derive_i64" => (
            &["Artifact<Text>"],
            "Outcome<I64>",
            &["store.read", "store.write", "model.call"],
        ),
        "derive_bool" => (
            &["Artifact<Text>"],
            "Outcome<Bool>",
            &["store.read", "store.write", "model.call"],
        ),
        "derive_choice" => (
            &["Artifact<Text>", "List<Text>"],
            "Outcome<Text>",
            &["store.read", "store.write", "model.call"],
        ),
        "compact" => (&["Artifact<Text>"], "Recovery<Text>", &["store.read"]),
        "compact_summary" => (
            &["Artifact<Text>", "I64"],
            "Artifact<Text>",
            &["store.read", "store.write"],
        ),
        "recover" => (
            &["Recovery<Text>"],
            "Outcome<Artifact<Text>>",
            &["store.read"],
        ),
        "recovery_state" => (&["Recovery<Text>"], "State", &["store.read"]),
        "publish" => (
            &["Artifact<Text>"],
            "Receipt",
            &["store.read", "outbox.write"],
        ),
        "checkpoint" => (&[], "Unit", &[]),
        "read_text" => (&["Text"], "Outcome<Text>", &["file.read"]),
        "state_get" => (&["Text"], "Outcome<Text>", &["state.read"]),
        "state_observe" => (&["Text"], "State", &["state.read"]),
        "state_version" => (&["Text"], "I64", &["state.read"]),
        "state_put" => (&["Text", "Text", "I64"], "I64", &["state.write"]),
        "spawn_derive" => (
            &["Artifact<Text>"],
            "Child<Artifact<Text>>",
            &["store.read", "store.write", "model.call", "task.spawn"],
        ),
        "await_derive" => (
            &["Child<Artifact<Text>>"],
            "Outcome<Artifact<Text>>",
            &["task.join"],
        ),
        "cancel_child" => (&["Child<Artifact<Text>>"], "Unit", &["task.cancel"]),
        "mailbox_version" => (&["Text"], "I64", &["mailbox.read"]),
        "mailbox_send" => (
            &["Text", "Text", "Artifact<Text>", "I64"],
            "I64",
            &["mailbox.send", "store.read"],
        ),
        "mailbox_receive" => (
            &["Text", "I64"],
            "Outcome<Artifact<Text>>",
            &["mailbox.receive", "store.read"],
        ),
        _ => return None,
    })
}
fn json_decode(text: &str, code: &str, message: &str) -> NResult<Value> {
    // Legal structured values can exceed128 JSON containers. The shared bounded
    // decoder preserves last-key-wins and the configured exact f64 parsing path.
    crate::codec::parse_inputs(text.as_bytes()).map_err(|_| Diagnostic::new(code, message).into())
}

fn integer(value: &Value) -> NResult<i64> {
    value
        .as_i64()
        .ok_or_else(|| Diagnostic::new("E_HOST_VALUE", "Expected I64").into())
}
fn option_u64(options: &Value, key: &str, default: u64) -> NResult<u64> {
    match options.get(key) {
        None => Ok(default),
        Some(value) => value.as_u64().ok_or_else(|| {
            Diagnostic::new("E_BUDGET", "Nonnegative integer budgets required").into()
        }),
    }
}

#[derive(Clone)]
struct SharedRuntime {
    journal: Journal,
    run_id: String,
    /// Pre-canonicalized static run fragments so per-call intent creation avoids cloning and
    /// re-canonicalizing the full run identity (which embeds run inputs) on every model/foreign call.
    identity_canonical: Arc<String>,
    run_id_quoted: Arc<String>,
    provider_id_quoted: Arc<String>,
    holder_canonical: Arc<String>,
    /// SQLite `PRAGMA data_version`-guarded incremental cache of `committed_output` bytes.
    /// Any write by another connection or process increments `PRAGMA data_version`, automatically
    /// invalidating the cache and triggering a full scan + artifact/receipt verification.
    committed_cache: Arc<Mutex<Option<(i64, u64)>>>,
    capabilities: Capabilities,
    child_capabilities: Capabilities,
    provider: Provider,
    budget: Budget,
    cancellation: Cancellation,
    registry: Option<Registry>,
    fault: Fault,
    /// pid plus a per-host token, recorded in every model-call intent this host issues.
    holder: Value,
    /// Detached calls (`--detached-calls`): each model call runs in a worker that outlives this
    /// process and writes its own response row (`callworker.rs`); the rows live in a results
    /// database beside the store, so the store's declared schema is untouched.
    detached: bool,
    provider_options: Value,
    store_path: PathBuf,
    results: Arc<Mutex<Option<Connection>>>,
}
/// A row that settles the call at restart: an answer, or a pending claim whose worker is alive.
/// A fault row or a dead worker's claim takes the normal retry path instead (review 4, F2:
/// otherwise a fault that cannot be re-issued was permanent), whose marker also fences a second
/// runtime restarting at the same time (F3).
fn row_settles(row: Option<&Value>) -> bool {
    match row {
        None => false,
        Some(row) => {
            row.get("text").is_some()
                || (row.get("pending").is_some() && holder_alive(row.get("holder").unwrap_or(&Value::Null)))
        }
    }
}
/// Row key of a call: the intent's address for the first, the marker's for a re-issue.
fn call_key(address: &str, number: usize) -> String {
    if number == 1 {
        address.to_string()
    } else {
        format!("{address}{RETRY_MARK}{number}")
    }
}
impl SharedRuntime {
    fn calls_dir(&self) -> NResult<PathBuf> {
        // Absolute whatever the host gave: the worker runs with this directory as its cwd and is
        // handed the config path and the results path from here (live run-002, 2026-11-05: a
        // repo-relative --store left every worker unable to read its config; exit 4, no call).
        let store = if self.store_path.is_absolute() {
            self.store_path.clone()
        } else {
            std::env::current_dir()
                .map_err(|_| Diagnostic::new("E_HOST_IO", "Current directory unavailable"))?
                .join(&self.store_path)
        };
        let name = format!("{}.calls", store.file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default());
        let dir = store.with_file_name(name);
        fs::create_dir_all(&dir).map_err(|_| Diagnostic::new("E_HOST_IO", "Detached call directory could not be created"))?;
        Ok(dir)
    }
    fn call_row(&self, key: &str) -> NResult<Option<Value>> {
        let mut guard = self.results.lock().map_err(|_| Diagnostic::new("E_HOST_IO", "Results database lock poisoned"))?;
        if guard.is_none() {
            *guard = Some(crate::callworker::open_results(&self.calls_dir()?.join("results.sqlite"))?);
        }
        let row: Option<String> = guard
            .as_ref()
            .unwrap()
            .prepare_cached("SELECT body FROM call_results WHERE run=? AND address=?")?
            .query_row(params![self.run_id, key], |r| r.get(0))
            .optional()?;
        match row {
            None => Ok(None),
            Some(raw) => Ok(Some(parse_strict(raw.as_bytes()).map_err(|_| Diagnostic::new("E_JOURNAL", "Malformed call row"))?)),
        }
    }
    /// One provider call: in this process, or (`--detached-calls`) in a worker that outlives it.
    /// The call's number is one more than the markers journaled for the address, so a re-issue
    /// after a marker gets a fresh row and a restart finds the row of the call in flight.
    fn call(&self, prompt: &str, address: &str, schema: Option<&Value>, token: &Cancellation) -> NResult<ProviderResult> {
        if !self.detached {
            return self.provider.derive(prompt, schema, token, &self.budget);
        }
        let number = self.journal.transaction(|db| {
            let pattern = format!("{address}{RETRY_MARK}%");
            let count: i64 = db
                .prepare_cached("SELECT count(*) FROM g_intents WHERE run=? AND address LIKE ?")?
                .query_row(params![self.run_id, pattern], |r| r.get(0))?;
            Ok(count as usize + 1)
        })?;
        let key = call_key(address, number);
        let mut worker = None;
        let calls = self.calls_dir()?;
        let stem = digest(&json!([self.run_id, key]));
        let config = calls.join(format!("{stem}.json"));
        if self.call_row(&key)?.is_none() {
            let body = json!({"results": calls.join("results.sqlite"), "run_id": self.run_id, "key": key, "prompt": prompt,
                              "schema": schema, "provider": self.provider_options, "program_pid": std::process::id()});
            fs::write(&config, canonical(&body)).map_err(|_| Diagnostic::new("E_HOST_IO", "Detached call configuration could not be written"))?;
            let log = OpenOptions::new()
                .create(true)
                .append(true)
                .open(calls.join(format!("{stem}.log")))
                .map_err(|_| Diagnostic::new("E_HOST_IO", "Detached call log could not be opened"))?;
            let exe = std::env::current_exe().map_err(|_| Diagnostic::new("E_HOST_IO", "Own executable path unavailable"))?;
            let mut command = Command::new(exe);
            command
                .arg("--primordial-call-worker")
                .arg(&config)
                .current_dir(&calls)
                .env_clear()
                .envs(subscription_environment())
                .stdin(Stdio::null())
                .stdout(Stdio::null())
                .stderr(log);
            unsafe {
                command.pre_exec(|| {
                    if libc::setsid() == -1 {
                        Err(std::io::Error::last_os_error())
                    } else {
                        Ok(())
                    }
                });
            }
            worker = Some(command.spawn().map_err(|_| Diagnostic::new("E_PROVIDER_CONFIG", "Detached call worker could not be started"))?);
        }
        let timeout = self.provider.timeout().unwrap_or(60.0);
        // One second of grace for the worker's own timeout row; `--timeout` is also the run's
        // deadline, so a run never outlives a timed-out call: the restart re-issues it.
        let deadline = Instant::now() + Duration::from_secs_f64(timeout + 1.0);
        loop {
            let row = self.call_row(&key)?;
            if let Some(row) = &row {
                if row.get("text").is_some() || row.get("fault").is_some() {
                    // The worker exits right after writing its row: reap it when it is ours, and
                    // remove the call's config and log whoever started it (the prompt is in the store
                    // already; review 4, F7, F9; review 5, F1: a restart left them).
                    if let Some(mut child) = worker.take() {
                        let _ = child.wait();
                    }
                    let _ = fs::remove_file(&config);
                    let _ = fs::remove_file(calls.join(format!("{stem}.log")));
                }
                if let Some(text) = row.get("text").and_then(Value::as_str) {
                    return Ok(ProviderResult { text: text.to_string(), receipt: row.get("receipt").cloned().unwrap_or(Value::Null) });
                }
                if let Some(code) = row.get("fault").and_then(Value::as_str) {
                    let message = row.get("message").and_then(Value::as_str).unwrap_or("Provider failed in the detached worker");
                    return fail(code, message);
                }
            }
            // A worker this process started is reaped here (a killed child is a zombie, which a
            // signal probe counts as alive); an orphan from an earlier run is probed by its pid.
            let gone = match worker.as_mut() {
                Some(child) => child.try_wait().map_err(|_| Diagnostic::new("E_HOST_IO", "Detached call worker could not be polled"))?.is_some(),
                None => row.as_ref().is_some_and(|r| !holder_alive(r.get("holder").unwrap_or(&Value::Null))),
            };
            if gone && self.call_row(&key)? == row {
                return fail("E_PROVIDER_EXIT", "Detached call worker exited without a response");
            }
            if Instant::now() > deadline {
                // A provider fault. Under the CLI the run deadline is the same number, so charging
                // the marker ends this run E_DEADLINE with the intent uncertain and the fault row in
                // place; the restart, with a fresh deadline, re-issues it (review 4, F4; review 5, F2).
                return fail("E_PROVIDER_TIMEOUT", "Detached call worker did not answer within the provider timeout");
            }
            if token.is_set() {
                return fail("E_CANCELLED", "Task cancelled");
            }
            std::thread::sleep(Duration::from_millis(20));
        }
    }
    fn admit(
        &self,
        op: &str,
        args: &[Value],
        declared: &[String],
        caps: &Capabilities,
        token: &Cancellation,
    ) -> NResult<()> {
        if let Some(endpoint) = self.registry.as_ref().and_then(|r| r.endpoints.get(op)) {
            endpoint.validate_args(args)?;
            for (effect, resource) in endpoint.scopes() {
                let resource = resource.as_str().ok_or_else(|| {
                    Diagnostic::new("E_FOREIGN_CONFIG", "Endpoint scope must be a resource name")
                })?;
                caps.admit(effect, resource, Some(declared))?;
            }
            self.budget.check(token)?;
            return Ok(());
        }
        if op == "derive_typed" {
            if args.len() != 2 {
                return fail("E_HOST_VALUE", "Intrinsic arity mismatch");
            }
            handle(&args[0], "Artifact<Text>")?;
            validate_type_spec(&args[1])?;
            for effect in ["store.read", "store.write", "model.call"] {
                caps.admit(effect, "default", Some(declared))?;
            }
            return self.budget.check(token);
        }
        let (params, _, effects) = signature(op).ok_or_else(|| {
            Diagnostic::new("E_INTRINSIC", format!("Host does not implement {op}"))
        })?;
        if args.len() != params.len() {
            return fail("E_HOST_VALUE", "Intrinsic arity mismatch");
        }
        for (value, kind) in args.iter().zip(params) {
            match *kind {
                "Text" => {
                    artifacts::text(value)?;
                }
                "I64" => {
                    integer(value)?;
                }
                "List<Text>" => {
                    let items = value.as_array().ok_or_else(|| {
                        Diagnostic::new("E_HOST_VALUE", "Expected List<Text>")
                    })?;
                    for item in items {
                        artifacts::text(item)?;
                    }
                }
                _ => {
                    handle(value, kind)?;
                }
            }
        }
        if op == "state_observe" {
            if !declared.iter().any(|name| name == "state.read") {
                return fail("E_EFFECT", "Task did not declare state.read");
            }
            if !caps.grants.contains_key("state.read") {
                return fail(
                    "E_PERMISSION",
                    format!("Host did not grant state.read on {}", args[0].as_str().unwrap()),
                );
            }
            return self.budget.check(token);
        }
        for effect in effects {
            let resource = if ["file.", "state.", "mailbox."]
                .iter()
                .any(|prefix| effect.starts_with(prefix))
            {
                args[0].as_str().unwrap()
            } else {
                "default"
            };
            caps.admit(effect, resource, Some(declared))?;
        }
        self.budget.check(token)
    }
    fn validate_result(
        &self,
        db: &Connection,
        op: &str,
        result: &Value,
        args: Option<&[Value]>,
    ) -> NResult<()> {
        if let Some(endpoint) = self.registry.as_ref().and_then(|r| r.endpoints.get(op)) {
            return validate_plain(result, &endpoint.result);
        }
        if op == "derive_typed" {
            let spec = args
                .and_then(|a| a.get(1))
                .ok_or_else(|| Diagnostic::new("E_JOURNAL", "Missing derive_typed type descriptor"))?;
            let ty_name = spec["type"]
                .as_str()
                .ok_or_else(|| Diagnostic::new("E_JOURNAL", "Malformed derive_typed type descriptor"))?;
            let kind = format!("Outcome<{ty_name}>");
            let shape = result.as_object().is_some_and(|o| {
                o.len() == 3
                    && o.get("$type").and_then(Value::as_str) == Some(kind.as_str())
                    && o.get("tag")
                        .and_then(Value::as_str)
                        .is_some_and(|tag| tag == "Ok" || tag == "Err")
                    && o.get("values")
                        .and_then(Value::as_array)
                        .is_some_and(|xs| xs.len() == 1)
            });
            let valid = if !shape {
                false
            } else {
                let payload = &result["values"][0];
                if result["tag"] == "Err" {
                    payload.is_string()
                } else {
                    let defs = spec["defs"].as_object().unwrap();
                    decode_typed_value(payload, &spec["root"], defs, 0, true).is_ok()
                }
            };
            if !valid {
                return fail("E_JOURNAL", "Receipt does not match intrinsic return type");
            }
            return artifacts::validate_refs(db, result);
        }
        let (_, kind, _) = signature(op)
            .ok_or_else(|| Diagnostic::new("E_JOURNAL", "Unknown receipt operation"))?;
        let valid = match kind {
            "Text" => {
                artifacts::text(result)?;
                true
            }
            "Unit" => result.is_null(),
            "I64" => result.as_i64().is_some(),
            "State" => valid_state_json(result),
            _ if kind.starts_with("Outcome<") => {
                let shape = result.as_object().is_some_and(|o| {
                    o.len() == 3
                        && o.get("$type") == Some(&json!(kind))
                        && o.get("tag")
                            .and_then(Value::as_str)
                            .is_some_and(|tag| tag == "Ok" || tag == "Err")
                        && o.get("values")
                            .and_then(Value::as_array)
                            .is_some_and(|xs| xs.len() == 1)
                });
                if !shape {
                    false
                } else {
                    let payload = &result["values"][0];
                    if result["tag"] == "Err" || kind == "Outcome<Text>" {
                        payload.is_string()
                    } else if kind == "Outcome<I64>" {
                        payload.is_i64()
                    } else if kind == "Outcome<Bool>" {
                        payload.is_boolean()
                    } else {
                        handle(payload, "Artifact<Text>")?;
                        true
                    }
                }
            }
            _ => {
                let id = handle(result, kind)?;
                if kind == "Artifact<Text>" || kind == "Recovery<Text>" {
                    artifacts::reference(id)
                } else if kind == "Child<Artifact<Text>>" {
                    id.starts_with(&format!("{}:", self.run_id))
                } else {
                    true
                }
            }
        };
        if !valid {
            return fail("E_JOURNAL", "Receipt does not match intrinsic return type");
        }
        artifacts::validate_refs(db, result)
    }
    fn saved(
        &self,
        db: &Connection,
        address: &str,
        op: &str,
        args: &[Value],
    ) -> NResult<Option<Value>> {
        // Prepared statements are cached on the connection (rusqlite `prepare_cached`): the
        // SQL text, the rows and the transaction shape are unchanged, only the per-call parse
        // of the statement is saved (design/native-performance.md).
        let old: Option<(String, String, String)> = db
            .prepare_cached("SELECT op,input_hash,result FROM g_events WHERE run=? AND address=?")?
            .query_row(params![self.run_id, address], |r| {
                Ok((r.get(0)?, r.get(1)?, r.get(2)?))
            })
            .optional()?;
        let Some((old_op, input_hash, encoded)) = old else {
            return Ok(None);
        };
        if old_op != op || input_hash != digest(&json!(args)) {
            return fail(
                "E_EVENT_MISMATCH",
                "Dynamic event address reused with different operation/input",
            );
        }
        let result = json_decode(&encoded, "E_JOURNAL", "Malformed general receipt")?;
        self.validate_result(db, op, &result, Some(args))?;
        Ok(Some(result))
    }
    fn save(
        &self,
        db: &Connection,
        address: &str,
        op: &str,
        args: &[Value],
        result: &Value,
    ) -> NResult<()> {
        self.validate_result(db, op, result, Some(args))?;
        db.prepare_cached("INSERT INTO g_events VALUES (?,?,?,?,?)")?
            .execute(params![
                self.run_id,
                address,
                op,
                digest(&json!(args)),
                canonical(result)
            ])?;
        self.fault.hit("before_commit", address);
        Ok(())
    }
    fn idempotency_key(&self, address_quoted: &str) -> String {
        sha256_parts(&[
            b"[",
            self.run_id_quoted.as_bytes(),
            b",",
            address_quoted.as_bytes(),
            b",",
            self.identity_canonical.as_bytes(),
            b"]",
        ])
    }
    /// Exact sorted canonical JSON for a model-call intent (`adapter < address < holder <
    /// idempotency_key < input_hash < operation? < program < run_id < source`), byte-identical
    /// to `canonical(&intent)` without cloning or re-canonicalizing `self.identity`.
    fn derive_intent_canonical(
        &self,
        address: &str,
        op: &str,
        args: &[Value],
        source_id: &str,
    ) -> String {
        let addr_q = quote(address);
        let idem = self.idempotency_key(&addr_q);
        let in_hash = digest(&json!(args));
        let src_q = quote(source_id);
        let mut out = String::with_capacity(self.identity_canonical.len() + 384);
        out.push_str("{\"adapter\":");
        out.push_str(&self.provider_id_quoted);
        out.push_str(",\"address\":");
        out.push_str(&addr_q);
        out.push_str(",\"holder\":");
        out.push_str(&self.holder_canonical);
        out.push_str(",\"idempotency_key\":\"");
        out.push_str(&idem);
        out.push_str("\",\"input_hash\":\"");
        out.push_str(&in_hash);
        out.push('"');
        if op != "derive" {
            out.push_str(",\"operation\":");
            out.push_str(&quote(op));
        }
        out.push_str(",\"program\":");
        out.push_str(&self.identity_canonical);
        out.push_str(",\"run_id\":");
        out.push_str(&self.run_id_quoted);
        out.push_str(",\"source\":");
        out.push_str(&src_q);
        out.push('}');
        out
    }
    /// Exact sorted canonical JSON for a foreign-call intent (`address < endpoint <
    /// idempotency_key < input_hash < kind < operation < program < run_id`).
    fn foreign_intent_canonical(
        &self,
        address: &str,
        op: &str,
        args: &[Value],
        endpoint_descriptor: &Value,
    ) -> String {
        let addr_q = quote(address);
        let idem = self.idempotency_key(&addr_q);
        let in_hash = digest(&json!(args));
        let ep_can = canonical(endpoint_descriptor);
        let mut out = String::with_capacity(self.identity_canonical.len() + ep_can.len() + 384);
        out.push_str("{\"address\":");
        out.push_str(&addr_q);
        out.push_str(",\"endpoint\":");
        out.push_str(&ep_can);
        out.push_str(",\"idempotency_key\":\"");
        out.push_str(&idem);
        out.push_str("\",\"input_hash\":\"");
        out.push_str(&in_hash);
        out.push_str("\",\"kind\":\"foreign\",\"operation\":");
        out.push_str(&quote(op));
        out.push_str(",\"program\":");
        out.push_str(&self.identity_canonical);
        out.push_str(",\"run_id\":");
        out.push_str(&self.run_id_quoted);
        out.push('}');
        out
    }
    fn note_committed_output(&self, delta: u64) {
        let mut guard = self.committed_cache.lock().unwrap();
        if let Some((ver, total)) = *guard {
            *guard = total.checked_add(delta).map(|next| (ver, next));
        }
    }
    fn committed_output(&self, db: &Connection) -> NResult<u64> {
        let ver: i64 = db.query_row("PRAGMA data_version", [], |r| r.get(0))?;
        if let Some((cached_ver, cached_total)) = *self.committed_cache.lock().unwrap() {
            if cached_ver == ver {
                return Ok(cached_total);
            }
        }
        let total = self.committed_output_scan(db)?;
        *self.committed_cache.lock().unwrap() = Some((ver, total));
        Ok(total)
    }
    fn committed_output_scan(&self, db: &Connection) -> NResult<u64> {
        let mut total = 0u64;
        let mut statement =
            db.prepare_cached("SELECT result FROM g_events WHERE run=? AND op='derive'")?;
        let values = statement
            .query_map([&self.run_id], |r| r.get::<_, String>(0))?
            .collect::<Result<Vec<_>, _>>()?;
        for encoded in values {
            let value = json_decode(&encoded, "E_JOURNAL", "Malformed prior model receipt")?;
            let source = artifacts::load(db, handle(&value, "Artifact<Text>")?)?;
            total = total
                .checked_add(source["text"].as_str().unwrap().len() as u64)
                .ok_or_else(|| Diagnostic::new("E_BUDGET", "Output accounting overflow"))?;
        }
        {
            // Typed model calls keep the raw answer as an artifact named in the receipt; it counts too.
            let mut statement = db.prepare_cached(
                "SELECT body FROM g_provider_receipts WHERE run=? AND body LIKE '%\"answer_artifact\"%'",
            )?;
            let bodies = statement
                .query_map([&self.run_id], |r| r.get::<_, String>(0))?
                .collect::<Result<Vec<_>, _>>()?;
            for body in bodies {
                let receipt = json_decode(&body, "E_JOURNAL", "Malformed prior model receipt")?;
                let id = receipt["answer_artifact"]
                    .as_str()
                    .ok_or_else(|| Diagnostic::new("E_JOURNAL", "Malformed prior model receipt"))?;
                let source = artifacts::load(db, id)?;
                total = total
                    .checked_add(source["text"].as_str().unwrap().len() as u64)
                    .ok_or_else(|| Diagnostic::new("E_BUDGET", "Output accounting overflow"))?;
            }
        }
        if self.registry.is_some() {
            let mut statement = db
                .prepare_cached("SELECT op,result FROM g_events WHERE run=? AND op LIKE 'foreign_%'")?;
            let values = statement
                .query_map([&self.run_id], |r| {
                    Ok((r.get::<_, String>(0)?, r.get::<_, String>(1)?))
                })?
                .collect::<Result<Vec<_>, _>>()?;
            for (op, encoded) in values {
                let value = json_decode(
                    &encoded,
                    "E_JOURNAL",
                    "Malformed foreign observation receipt",
                )?;
                self.validate_result(db, &op, &value, None)?;
                total = total
                    .checked_add(encoded.len() as u64)
                    .ok_or_else(|| Diagnostic::new("E_BUDGET", "Output accounting overflow"))?;
            }
        }
        Ok(total)
    }
    /// Reserves one intent row inside the caller's transaction. `exhausted` is the caller's
    /// `E_BUDGET` text: the reference words the derive and foreign budgets differently
    /// (`general_runtime.py` `_derive` / `_foreign`), and the binary must say the same.
    /// One marker row `<address>/retry/<n>` for a re-issue in this process (`invalid-answer` or
    /// `provider-fault`), counted against the call budget when `charge` (reference `_journal_marker`).
    fn journal_marker(
        &self,
        address: &str,
        kind: &str,
        reason: &str,
        text: Option<String>,
        charge: bool,
        token: &Cancellation,
    ) -> NResult<()> {
        self.journal.transaction(|db| {
            // The marker is the reservation for the re-issue: the budget is checked before it is
            // written (reference `_journal_marker`).
            if charge && calls_reserved(db, &self.run_id)? >= self.budget.max_calls {
                return fail("E_BUDGET", "Durable run model-call budget exhausted");
            }
            let n: u64 = db
                .prepare_cached("SELECT count(*) FROM g_intents WHERE run=? AND address LIKE ?")?
                .query_row(params![self.run_id, format!("{address}{RETRY_MARK}%")], |r| r.get(0))?;
            let mut marker = json!({"kind":kind,"of":address,"attempt":n + 2,"holder":self.holder,"reason":reason});
            if let Some(kept) = &text {
                marker["text"] = json!(kept);
            }
            db.prepare_cached("INSERT INTO g_intents VALUES (?,?,?)")?.execute(params![
                self.run_id,
                format!("{address}{RETRY_MARK}{}", n + 2),
                canonical(&marker)
            ])?;
            if charge {
                self.budget.charge_call(token)?;
            }
            Ok(())
        })
    }
    /// `retry` is the model-call rule (owner, 2026-11-04; reference `_derive`): an intent without
    /// a receipt whose holder is gone is re-issued, counted as one more attempt against the call
    /// budget; a live holder's call is never duplicated. Foreign calls keep at-most-once.
    fn reserve(
        &self,
        db: &Connection,
        address: &str,
        intent_canonical: &str,
        token: &Cancellation,
        exhausted: &'static str,
        retry: bool,
    ) -> NResult<()> {
        let old: Option<String> = db
            .prepare_cached("SELECT identity FROM g_intents WHERE run=? AND address=?")?
            .query_row(params![self.run_id, address], |r| r.get(0))
            .optional()?;
        if let Some(raw) = old {
            if !retry {
                return fail(
                    "E_EFFECT_UNCERTAIN",
                    "Foreign intent has no receipt; no automatic retry",
                );
            }
            let base: Value = parse_strict(raw.as_bytes())
                .map_err(|_| Diagnostic::new("E_JOURNAL", "Malformed intent"))?;
            if !base.is_object() {
                return fail("E_JOURNAL", "Malformed intent");
            }
            let mut statement = db.prepare_cached(
                "SELECT identity FROM g_intents WHERE run=? AND address LIKE ? ORDER BY rowid",
            )?;
            let pattern = format!("{address}{RETRY_MARK}%");
            let markers = statement
                .query_map(params![self.run_id, pattern], |r| r.get::<_, String>(0))?
                .collect::<Result<Vec<_>, _>>()?;
            let mut holder = base.get("holder").cloned().unwrap_or(Value::Null);
            if let Some(last) = markers.last() {
                let marker: Value = parse_strict(last.as_bytes())
                    .map_err(|_| Diagnostic::new("E_JOURNAL", "Malformed intent"))?;
                holder = marker.get("holder").cloned().unwrap_or(Value::Null);
            }
            if holder_alive(&holder) {
                return fail(
                    "E_EFFECT_UNCERTAIN",
                    "External intent has no receipt and its runner may be alive; no retry",
                );
            }
            // A detached call that answered, or is still running in its worker, is not re-issued:
            // the call loop commits its row (or waits for it). Nothing is lost to the kill and
            // nothing is duplicated; the budget was charged with the intent.
            if self.detached && row_settles(self.call_row(&call_key(address, markers.len() + 1))?.as_ref()) {
                return Ok(());
            }
            if calls_reserved(db, &self.run_id)? >= self.budget.max_calls {
                return fail("E_BUDGET", exhausted);
            }
            self.budget.charge_call(token)?;
            let attempt = markers.len() as u64 + 2;
            let marker = json!({"kind":"retry","of":address,"attempt":attempt,"holder":self.holder});
            db.prepare_cached("INSERT INTO g_intents VALUES (?,?,?)")?.execute(params![
                self.run_id,
                format!("{address}{RETRY_MARK}{attempt}"),
                canonical(&marker)
            ])?;
            return Ok(());
        }
        if calls_reserved(db, &self.run_id)? >= self.budget.max_calls {
            return fail("E_BUDGET", exhausted);
        }
        self.budget.charge_call(token)?;
        db.prepare_cached("INSERT INTO g_intents VALUES (?,?,?)")?
            .execute(params![self.run_id, address, intent_canonical])?;
        Ok(())
    }
    fn output_admission(&self, db: &Connection, size: usize, token: &Cancellation) -> NResult<()> {
        if self
            .committed_output(db)?
            .checked_add(size as u64)
            .is_none_or(|total| total > self.budget.max_output)
        {
            return fail("E_BUDGET", "Durable run output budget exhausted");
        }
        self.budget.charge_output(size, token)
    }
    /// One model call: `derive` (text result) or a typed derive (`op` in TYPED_DERIVE with its
    /// `args`); intent, retry-at-restart, receipt and replay mechanics are shared (reference `_derive`).
    fn derive(
        &self,
        artifact: &Value,
        address: &str,
        declared: &[String],
        token: &Cancellation,
        child: bool,
        op: &str,
        args: &[Value],
    ) -> NResult<Value> {
        let caps = if child {
            &self.child_capabilities
        } else {
            &self.capabilities
        };
        self.admit(op, args, declared, caps, token)?;
        let mut saved = None;
        let source = self.journal.transaction(|db| {
            if let Some(result) = self.saved(db, address, op, args)? {
                saved = Some(result);
                return Ok(Value::Null);
            }
            let src_id = handle(artifact, "Artifact<Text>")?;
            let source = artifacts::load(db, src_id)?;
            let intent = self.derive_intent_canonical(address, op, args, src_id);
            self.reserve(
                db,
                address,
                &intent,
                token,
                "Durable run model-call budget exhausted",
                true,
            )?;
            Ok(source)
        })?;
        if let Some(saved) = saved {
            return Ok(saved);
        }
        self.fault.hit("after_intent", address);
        let untyped = matches!(op, "derive" | "derive_try");
        let prompt = if untyped {
            source["text"].as_str().unwrap().to_string()
        } else {
            format!("{}{}", source["text"].as_str().unwrap(), shape_tail(op, args))
        };
        let mut shaped: Option<(bool, Value)> = None;
        let mut terminal_fault: Option<String> = None;
        let mut faults = 0usize;
        let mut attempt = 0usize;
        let mut last_reason: Option<String> = None;
        let max_invalid = self.budget.max_invalid_answers as usize;
        // Exits by `break` (an answer accepted, or the last rejected one) or by a raised
        // diagnostic; the bound is applied where `attempt` moves (review 3, F1). The loop's
        // value is the response that is committed.
        let response = loop {
            let schema = if untyped { None } else { Some(shape_schema(op, args)) };
            let called = self.call(&prompt, address, schema.as_ref(), token);
            if let Err(Control::Error(d)) = &called {
                // B2 step 1 (2026-11-04): a provider failure before any response is re-issued in this
                // process up to MAX_PROVIDER_FAULT times, journaled as a `provider-fault` marker and
                // counted against the call budget; anything after a response stays uncertain.
                // The prefix is assembled so the diagnostics registry scan does not read it as a code.
                if d.code.starts_with(concat!("E_", "PROVIDER_")) {
                    if faults < self.budget.max_provider_faults as usize {
                        faults += 1;
                        self.journal_marker(address, "provider-fault", &d.code, None, true, token)?;
                        continue;
                    } else if op == "derive_try" {
                        terminal_fault = Some(d.code.clone());
                        break None;
                    }
                }
            }
            let observed = (|| {
                let response = called?;
                artifacts::text(&json!(response.text))?;
                self.fault.hit("after_response", address);
                Ok(response)
            })()
            .map_err(|_: Control| {
                Diagnostic::new(
                    "E_EFFECT_UNCERTAIN",
                    "External call lacks a committed valid receipt; intent retained, retried on the next run",
                )
            })?;
            let text = observed.text.clone();
            if untyped {
                break Some(observed);
            }
            match shape_value(op, args, &text) {
                Ok(value) => {
                    shaped = Some((true, value));
                    break Some(observed);
                }
                Err(reason) => {
                    shaped = Some((false, json!("E_MODEL_SHAPE")));
                    last_reason = Some(reason.clone());
                    attempt += 1;
                    if attempt > max_invalid {
                        // The last rejected answer is not re-issued, so it is no marker: the
                        // receipt records it (review 2, F5).
                        break Some(observed);
                    }
                    // A rejected answer that will be re-issued is journaled, charged and re-issued.
                    self.journal_marker(address, "invalid-answer", &reason, Some(kept_text(&text)), true, token)?;
                }
            }
        };
        if let Some(code) = terminal_fault {
            let result = self.journal.transaction(|db| {
                if self.saved(db, address, op, args)?.is_some() {
                    return fail(
                        "E_RECONCILE_CONFLICT",
                        "Intent was reconciled while provider was running",
                    );
                }
                let result = failure("Artifact<Text>", &code);
                self.save(db, address, op, args, &result)?;
                let receipt = json!({"shape": "Err", "reason": code, "fault_attempts": faults + 1});
                db.prepare_cached("INSERT INTO g_provider_receipts VALUES (?,?,?)")?
                    .execute(params![self.run_id, address, canonical(&receipt)])?;
                Ok(result)
            })?;
            self.fault.hit("after_commit", address);
            return Ok(result);
        }
        let response = response.unwrap();
        let committed_len = response.text.len() as u64;
        let result = self
            .journal
            .transaction_and_then(
                |db| {
                    if self.saved(db, address, op, args)?.is_some() {
                        return fail(
                            "E_RECONCILE_CONFLICT",
                            "Intent was reconciled while provider was running",
                        );
                    }
                    self.output_admission(db, response.text.len(), token)?;
                    let id = artifacts::put(
                        db,
                        &response.text,
                        &[handle(artifact, "Artifact<Text>")?.into()],
                    )?;
                    let result = if op == "derive" {
                        opaque("Artifact<Text>", &id)
                    } else if op == "derive_try" {
                        outcome("Artifact<Text>", true, opaque("Artifact<Text>", &id))
                    } else if op == "derive_typed" {
                        let (ok, payload) = shaped.clone().unwrap();
                        outcome(args[1]["type"].as_str().unwrap(), ok, payload)
                    } else {
                        let (ok, payload) = shaped.clone().unwrap();
                        let kind = signature(op).unwrap().1;
                        outcome(&kind[8..kind.len() - 1], ok, payload)
                    };
                    self.save(db, address, op, args, &result)?;
                    // A non-object provider receipt is wrapped for every operation, as the reference
                    // does (review 3, F2: the stub's null receipt was journaled bare for `derive`).
                    let mut receipt = response.receipt.clone();
                    if !receipt.is_object() {
                        receipt = json!({"observation": receipt});
                    }
                    if op == "derive_try" {
                        receipt["answer_artifact"] = json!(id);
                        receipt["shape"] = json!("Ok");
                    } else if op != "derive" {
                        receipt["answer_artifact"] = json!(id);
                        let ok = shaped.as_ref().unwrap().0;
                        receipt["shape"] = json!(if ok { "Ok" } else { "Err" });
                        if !ok {
                            receipt["reason"] = json!(last_reason.clone().unwrap_or_default());
                        }
                    }
                    db.prepare_cached("INSERT INTO g_provider_receipts VALUES (?,?,?)")?
                        .execute(params![self.run_id, address, canonical(&receipt)])?;
                    Ok(result)
                },
                |_, _| self.note_committed_output(committed_len),
            )
            .map_err(|error| match &error {
                Control::Error(d) if d.code == "E_RECONCILE_CONFLICT" => error,
                _ => Diagnostic::new(
                    "E_EFFECT_UNCERTAIN",
                    "External response could not be committed within host limits; intent retained, retried on the next run",
                )
                .into(),
            })?;
        self.fault.hit("after_commit", address);
        Ok(result)
    }
    fn foreign(&self, op: &str, args: &[Value], address: &str) -> NResult<Value> {
        let registry = self.registry.as_ref().unwrap();
        let endpoint = &registry.endpoints[op];
        endpoint.verify_files()?;
        let saved = self.journal.transaction(|db| {
            if let Some(result) = self.saved(db, address, op, args)? {
                return Ok(Some(result));
            }
            let intent = self.foreign_intent_canonical(address, op, args, &endpoint.descriptor);
            self.reserve(
                db,
                address,
                &intent,
                &self.cancellation,
                "Durable external-call budget exhausted",
                false,
            )?;
            Ok(None)
        })?;
        if let Some(result) = saved {
            return Ok(result);
        }
        self.fault.hit("after_intent", address);
        let result = (|| {
            let result = endpoint.invoke(args, &self.cancellation, &self.budget)?;
            self.fault.hit("after_response", address);
            let encoded_len = canonical(&result).len();
            self.journal.transaction_and_then(
                |db| {
                    if self.saved(db, address, op, args)?.is_some() {
                        return fail("E_RECONCILE_CONFLICT", "Foreign event was already completed");
                    }
                    self.output_admission(db, encoded_len, &self.cancellation)?;
                    self.save(db, address, op, args, &result)?;
                    let receipt = json!({"kind":"foreign-observation","operation":op,"registry":registry.identity,"value_hash":digest(&result),"verified_provenance":false,"opaque_external_effects":true});
                    db.prepare_cached("INSERT INTO g_provider_receipts VALUES (?,?,?)")?
                        .execute(params![self.run_id, address, canonical(&receipt)])?;
                    Ok(())
                },
                |_, _| self.note_committed_output(encoded_len as u64),
            )?;
            Ok(result)
        })()
        .map_err(|_: Control| {
            Diagnostic::new(
                "E_EFFECT_UNCERTAIN",
                "Foreign invocation lacks a committed valid observation; intent retained",
            )
        })?;
        self.fault.hit("after_commit", address);
        Ok(result)
    }
}

pub struct DurableHost {
    shared: SharedRuntime,
    group: TaskGroup,
    child_operations: BTreeMap<String, (Value, Vec<String>)>,
    pub completed: u64,
}
/// The run identity predicate, shared by `DurableHost::open` and the CLI, which applies
/// it before the lock policy so a malformed id is `E_RUN_ID` whether or not a lock is given.
pub fn validate_run_id(run_id: &str) -> NResult<()> {
    if run_id.is_empty()
        || run_id.len() > 128
        || !run_id.as_bytes()[0].is_ascii_alphanumeric()
        || !run_id
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b == b'.' || b == b'_' || b == b'-')
    {
        return fail("E_RUN_ID", "Invalid run identity");
    }
    Ok(())
}
/// Read-only: does this store already hold a `g_runs` identity row for `run_id`? A missing
/// file, a file without a `g_runs` table or no row all mean the run would be minted. Nothing
/// is created: the connection is opened read-only (`open_read_only`) and only when the file
/// exists (the same predicate as the reference's `general_runtime.run_exists`).
pub fn run_exists(path: &Path, run_id: &str) -> NResult<bool> {
    if !path.is_file() {
        return Ok(false);
    }
    let db = open_read_only(path)?;
    let table: Option<String> = db
        .query_row(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='g_runs'",
            [],
            |r| r.get(0),
        )
        .optional()?;
    if table.is_none() {
        return Ok(false);
    }
    let row: Option<i64> = db
        .query_row("SELECT 1 FROM g_runs WHERE id=?", [run_id], |r| r.get(0))
        .optional()?;
    Ok(row.is_some())
}
impl DurableHost {
    pub fn open(identity: &Value, options: &Value) -> NResult<Self> {
        let path = options
            .get("store")
            .and_then(Value::as_str)
            .ok_or_else(|| Diagnostic::new("E_ARGUMENT", "Durable store path required"))?;
        let run_id = options
            .get("run_id")
            .and_then(Value::as_str)
            .ok_or_else(|| Diagnostic::new("E_RUN_ID", "Invalid run identity"))?;
        validate_run_id(run_id)?;
        let empty = json!({});
        let capabilities =
            Capabilities::from_config(options.get("capabilities").unwrap_or(&empty))?;
        let child_capabilities = match options.get("child_grants").filter(|v| !v.is_null()) {
            Some(grants) => capabilities.delegate(grants)?,
            None => capabilities.clone(),
        };
        let provider_options = options.get("provider").cloned().unwrap_or(json!({"kind":"stub"}));
        let provider = Provider::from_options(&provider_options)?;
        let detached = options.get("detached_calls").and_then(Value::as_bool).unwrap_or(false);
        if detached && matches!(provider, Provider::Stub) {
            return fail("E_ARGUMENT", "--detached-calls requires a live provider");
        }
        let registry = options
            .get("foreign_registry")
            .filter(|v| !v.is_null())
            .map(Registry::from_config)
            .transpose()?;
        if identity.get("semantics") != Some(&json!(SEMANTICS))
            || identity.get("adapter") != Some(&json!(provider.identity()))
            || identity.get("foreign_registry")
                != registry
                    .as_ref()
                    .map(|r| &r.identity)
                    .map(|s| json!(s))
                    .as_ref()
        {
            return fail(
                "E_RUN_MISMATCH",
                "Native runtime identity differs from selected host configuration",
            );
        }
        let config = options.get("budget").unwrap_or(&empty);
        let seconds = match config.get("seconds") {
            None => 60.0,
            Some(value) => value
                .as_f64()
                .ok_or_else(|| Diagnostic::new("E_BUDGET", "Positive deadline required"))?,
        };
        let mut budget = Budget::new(
            option_u64(config, "calls", 100)?,
            option_u64(config, "output_bytes", 1048576)?,
            seconds,
        )?;
        budget.max_provider_faults = option_u64(config, "provider_faults", 2)?;
        budget.max_invalid_answers = option_u64(config, "invalid_answers", 2)?;
        let cancellation = Cancellation::new();
        let fault = Fault::from_options(options)?;
        let journal = Journal::open(Path::new(path))?;
        let nanos = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map(|d| d.as_nanos() as u64)
            .unwrap_or(0);
        let token = digest(&json!([std::process::id(), nanos, path, run_id]));
        live_hosts().lock().unwrap().insert(token.clone());
        let holder = json!({"pid": std::process::id(), "token": token});
        let identity_canonical = Arc::new(canonical(identity));
        let run_id_quoted = Arc::new(quote(run_id));
        let provider_id_quoted = Arc::new(quote(provider.identity()));
        let holder_canonical = Arc::new(canonical(&holder));
        let shared = SharedRuntime {
            journal,
            run_id: run_id.into(),
            identity_canonical: Arc::clone(&identity_canonical),
            run_id_quoted,
            provider_id_quoted,
            holder_canonical,
            committed_cache: Arc::new(Mutex::new(None)),
            capabilities,
            child_capabilities,
            provider,
            budget: budget.clone(),
            cancellation: cancellation.clone(),
            registry,
            fault,
            holder,
            detached,
            provider_options,
            store_path: PathBuf::from(path),
            results: Arc::new(Mutex::new(None)),
        };
        shared.journal.transaction(|db| {
            let encoded = shared.identity_canonical.as_str();
            let old: Option<String> = db
                .query_row("SELECT identity FROM g_runs WHERE id=?", [run_id], |r| {
                    r.get(0)
                })
                .optional()?;
            if old.as_ref().is_some_and(|old| old != encoded) {
                return fail(
                    "E_RUN_MISMATCH",
                    "Run source/modules/inputs/entry/semantics/adapter differ",
                );
            }
            if old.is_none() {
                db.execute(
                    "INSERT INTO g_runs VALUES (?,?,NULL)",
                    params![run_id, encoded],
                )?;
            }
            let previous: u64 = calls_reserved(db, run_id)?;
            budget.sync_from_committed(previous, shared.committed_output(db)?);
            Ok(())
        })?;
        Ok(Self {
            shared,
            group: TaskGroup::new(budget, cancellation, 8)?,
            child_operations: BTreeMap::new(),
            completed: 0,
        })
    }
    fn spawn(&mut self, artifact: &Value, address: &str, declared: &[String]) -> NResult<Value> {
        let identifier = format!("{}:{}", self.shared.run_id, sha256(address.as_bytes()));
        let (result, state, terminal) = self.shared.journal.transaction(|db| {
            let saved = self
                .shared
                .saved(db, address, "spawn_derive", &[artifact.clone()])?;
            let source = handle(artifact, "Artifact<Text>")?;
            artifacts::load(db, source)?;
            let result = match saved {
                Some(result) => result,
                None => {
                    let result = opaque("Child<Artifact<Text>>", &identifier);
                    db.execute(
                        "INSERT INTO g_children VALUES (?,?,?,'active')",
                        params![self.shared.run_id, identifier, source],
                    )?;
                    self.shared
                        .save(db, address, "spawn_derive", &[artifact.clone()], &result)?;
                    result
                }
            };
            let row: Option<(String, String)> = db
                .query_row(
                    "SELECT source,state FROM g_children WHERE run=? AND id=?",
                    params![self.shared.run_id, identifier],
                    |r| Ok((r.get(0)?, r.get(1)?)),
                )
                .optional()?;
            let (old_source, state) = row.ok_or_else(|| {
                Diagnostic::new("E_JOURNAL", "Missing/mismatched structured child")
            })?;
            if old_source != source {
                return fail("E_JOURNAL", "Missing/mismatched structured child");
            }
            let mut statement = db.prepare(
                "SELECT result FROM g_events WHERE run=? AND op='await_derive' AND input_hash=?",
            )?;
            let terminal = statement
                .query_map(params![self.shared.run_id, digest(&json!([result]))], |r| {
                    r.get::<_, String>(0)
                })?
                .collect::<Result<Vec<_>, _>>()?;
            if terminal.len() > 1 {
                return fail("E_JOURNAL", "Child has multiple consuming await receipts");
            }
            let terminal = terminal
                .first()
                .map(|text| json_decode(text, "E_JOURNAL", "Malformed child terminal receipt"))
                .transpose()?;
            if let Some(terminal) = &terminal {
                self.shared.validate_result(db, "await_derive", terminal, None)?;
            }
            Ok((result, state, terminal))
        })?;
        self.child_operations
            .insert(identifier.clone(), (artifact.clone(), declared.to_vec()));
        if !self.group.contains(&identifier) {
            let shared = self.shared.clone();
            let artifact = artifact.clone();
            let declared = declared.to_vec();
            let child_address = format!("{address}/child");
            self.group.spawn(identifier, move |token| {
                if state == "cancelled" {
                    return fail("E_CANCELLED", "Child was durably cancelled");
                }
                if let Some(terminal) = terminal {
                    if terminal["tag"] == "Err" {
                        return fail(
                            terminal["values"][0].as_str().unwrap(),
                            "Recorded child failure",
                        );
                    }
                    shared.admit(
                        "derive",
                        &[artifact],
                        &declared,
                        &shared.child_capabilities,
                        &token,
                    )?;
                    return Ok(terminal["values"][0].clone());
                }
                shared.derive(&artifact, &child_address, &declared, &token, true, "derive", &[artifact.clone()])
            })?;
            self.shared.fault.hit("after_spawn", address);
        }
        Ok(result)
    }
    fn child(&mut self, op: &str, args: &[Value], address: &str) -> NResult<Value> {
        let identifier = handle(&args[0], "Child<Artifact<Text>>")?;
        if self.group.is_consumed(identifier)? {
            return fail("E_CHILD_CONSUMED", "Child handle already consumed");
        }
        let saved = self.shared.journal.transaction(|db| {
            let saved = self.shared.saved(db, address, op, args)?;
            if let Some(result) = &saved {
                if op == "await_derive" && result["tag"] == "Ok" {
                    let (artifact, declared) = self
                        .child_operations
                        .get(identifier)
                        .ok_or_else(|| Diagnostic::new("E_JOURNAL", "Missing child source"))?;
                    self.shared.admit(
                        "derive",
                        &[artifact.clone()],
                        declared,
                        &self.shared.child_capabilities,
                        &self.shared.cancellation,
                    )?;
                    artifacts::load(db, handle(artifact, "Artifact<Text>")?)?;
                }
            } else if op == "cancel_child" {
                db.execute(
                    "UPDATE g_children SET state='cancelled' WHERE run=? AND id=?",
                    params![self.shared.run_id, identifier],
                )?;
            }
            Ok(saved)
        })?;
        if let Some(saved) = saved {
            self.group.consume(identifier)?;
            return Ok(saved);
        }
        let result = if op == "cancel_child" {
            self.group.cancel_child(identifier)?;
            Value::Null
        } else {
            match self.group.await_child(identifier) {
                Ok(result) => outcome("Artifact<Text>", true, result),
                Err(Control::Error(error)) => failure("Artifact<Text>", &error.code),
                Err(Control::Pause) => return fail("E_CHILD", "Child cannot pause"),
            }
        };
        self.shared
            .journal
            .transaction(|db| self.shared.save(db, address, op, args, &result))?;
        Ok(result)
    }
    fn local(
        &self,
        db: &Connection,
        op: &str,
        args: &[Value],
        address: &str,
        declared: &[String],
    ) -> NResult<Value> {
        match op {
            "remember" => Ok(opaque(
                "Artifact<Text>",
                &artifacts::put(db, args[0].as_str().unwrap(), &[])?,
            )),
            "artifact_text" => {
                Ok(artifacts::load(db, handle(&args[0], "Artifact<Text>")?)?["text"].clone())
            }
            "compact" => {
                let id = handle(&args[0], "Artifact<Text>")?;
                artifacts::load(db, id)?;
                Ok(opaque("Recovery<Text>", id))
            }
            "compact_summary" => {
                let id = handle(&args[0], "Artifact<Text>")?;
                let max_chars = integer(&args[1])?;
                if max_chars < 0 {
                    return fail(
                        "E_ARGUMENT",
                        "compact_summary requires nonnegative max_chars",
                    );
                }
                let body_val = artifacts::load(db, id)?;
                let body = body_val["text"].as_str().unwrap();
                let total = body.chars().count();
                let kept = total.min(max_chars as usize);
                let preview: String = body.chars().take(kept).collect();
                let ellipsis = if total > kept { "..." } else { "" };
                let summary = format!(
                    "[primordial:compacted source={id} chars={kept}/{total}] {preview}{ellipsis}"
                );
                let new_id = artifacts::put(db, &summary, &[id.to_string()])?;
                Ok(opaque("Artifact<Text>", &new_id))
            }
            "recover" => {
                let id = handle(&args[0], "Recovery<Text>")?;
                match artifacts::load(db, id) {
                    Ok(_) => Ok(outcome(
                        "Artifact<Text>",
                        true,
                        opaque("Artifact<Text>", id),
                    )),
                    Err(Control::Error(error)) => Ok(failure("Artifact<Text>", &error.code)),
                    Err(error) => Err(error),
                }
            }
            "recovery_state" => {
                let id = handle(&args[0], "Recovery<Text>")?;
                match artifacts::load(db, id) {
                    Ok(_) => Ok(state_json("Known", "Recoverable", "Allowed")),
                    Err(Control::Error(error)) => {
                        let k = if error.code == "E_INTEGRITY" {
                            "Invalid"
                        } else {
                            "Unknown"
                        };
                        Ok(state_json(k, "Missing", "Allowed"))
                    }
                    Err(error) => Err(error),
                }
            }
            "publish" => {
                let id = handle(&args[0], "Artifact<Text>")?;
                let body = artifacts::load(db, id)?;
                db.prepare_cached("INSERT INTO g_outbox VALUES (?,?,?,?)")?
                    .execute(params![
                        self.shared.run_id,
                        address,
                        id,
                        body["text"].as_str().unwrap()
                    ])?;
                Ok(opaque(
                    "Receipt",
                    &digest(&json!([self.shared.run_id, address, id])),
                ))
            }
            "checkpoint" => {
                if self.group.unconsumed() {
                    return fail("E_CHILD_UNJOINED", "Join/cancel children before checkpoint");
                }
                Ok(Value::Null)
            }
            "read_text" => {
                match self.shared.capabilities.read_file(
                    args[0].as_str().unwrap(),
                    declared,
                    1048576,
                ) {
                    Ok(raw) if raw.len() > 1048576 => Ok(failure("Text", "E_LIMIT")),
                    Ok(raw) => match String::from_utf8(raw) {
                        Ok(text) => Ok(outcome("Text", true, json!(text))),
                        Err(_) => Ok(failure("Text", "E_FILE_READ")),
                    },
                    Err(Control::Error(error)) if error.code == "E_FILE_READ" => {
                        Ok(failure("Text", "E_FILE_READ"))
                    }
                    Err(error) => Err(error),
                }
            }
            "state_observe" => {
                let key = args[0].as_str().unwrap();
                let allowed = self
                    .shared
                    .capabilities
                    .grants
                    .get("state.read")
                    .is_some_and(|set| set.contains("*") || set.contains(key));
                if !allowed {
                    return Ok(state_json("Unknown", "Missing", "Withheld"));
                }
                let present: Option<i64> = db
                    .query_row("SELECT 1 FROM g_state WHERE key=?", [key], |r| r.get(0))
                    .optional()?;
                Ok(if present.is_some() {
                    state_json("Known", "Resident", "Allowed")
                } else {
                    state_json("Unknown", "Missing", "Allowed")
                })
            }
            "state_get" | "state_version" | "state_put" => {
                let key = args[0].as_str().unwrap();
                let row: Option<(String, i64)> = db
                    .query_row(
                        "SELECT value,version FROM g_state WHERE key=?",
                        [key],
                        |r| Ok((r.get(0)?, r.get(1)?)),
                    )
                    .optional()?;
                let version = row.as_ref().map(|(_, version)| *version).unwrap_or(0);
                if op == "state_version" {
                    return Ok(json!(version));
                }
                if op == "state_get" {
                    return Ok(match row {
                        Some((value, _)) => outcome("Text", true, json!(value)),
                        None => failure("Text", "E_STATE_MISSING"),
                    });
                }
                let expected = integer(&args[2])?;
                if expected < 0 || expected != version {
                    return fail(
                        "E_VERSION_CONFLICT",
                        "State version differs from expected version",
                    );
                }
                let next = version
                    .checked_add(1)
                    .ok_or_else(|| Diagnostic::new("E_OVERFLOW", "State version exhausted"))?;
                db.execute("INSERT INTO g_state VALUES (?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value,version=excluded.version",params![key,args[1].as_str().unwrap(),next])?;
                Ok(json!(next))
            }
            "mailbox_version" | "mailbox_send" | "mailbox_receive" => {
                let name = args[0].as_str().unwrap();
                let effect = match op {
                    "mailbox_version" => "mailbox.read",
                    "mailbox_send" => "mailbox.send",
                    _ => "mailbox.receive",
                };
                let capacity = self
                    .shared
                    .capabilities
                    .mailbox_capacity(name, effect, declared)?;
                match op {
                    "mailbox_version" => Ok(json!(mailbox::version(db, name, capacity)?)),
                    "mailbox_send" => Ok(json!(mailbox::send(
                        db,
                        name,
                        capacity,
                        args[1].as_str().unwrap(),
                        handle(&args[2], "Artifact<Text>")?,
                        integer(&args[3])?
                    )?)),
                    _ => Ok(
                        match mailbox::receive(db, name, capacity, integer(&args[1])?)? {
                            Some(id) => {
                                outcome("Artifact<Text>", true, opaque("Artifact<Text>", &id))
                            }
                            None => failure("Artifact<Text>", "E_MAILBOX_EMPTY"),
                        },
                    ),
                }
            }
            _ => fail("E_INTRINSIC", "Unimplemented intrinsic"),
        }
    }
    pub fn finish(&self, result: &Value) -> NResult<Value> {
        if self.group.unconsumed() {
            return fail(
                "E_CHILD_UNJOINED",
                "Task returned without joining/cancelling child",
            );
        }
        self.shared.journal.transaction(|db| {
            artifacts::validate_refs(db, result)?;
            let old: Option<String> = db.query_row(
                "SELECT result FROM g_runs WHERE id=?",
                [&self.shared.run_id],
                |r| r.get(0),
            )?;
            let encoded = canonical(result);
            if old.is_some_and(|old| old != encoded) {
                return fail(
                    "E_REPLAY_RESULT",
                    "Replayed task returned a different result",
                );
            }
            db.execute(
                "UPDATE g_runs SET result=? WHERE id=?",
                params![encoded, self.shared.run_id],
            )?;
            Ok(result.clone())
        })
    }
    pub fn paused(&self) -> Value {
        json!({"status":"paused","run_id":self.shared.run_id,"result":null,"semantics":SEMANTICS})
    }
    pub fn close(&mut self) -> NResult<()> {
        if let Some(token) = self.shared.holder.get("token").and_then(Value::as_str) {
            live_hosts().lock().unwrap().remove(token);
        }
        self.group.close()
    }
}
impl Host for DurableHost {
    fn invoke(
        &mut self,
        op: &str,
        args: &[Value],
        address: &str,
        declared: &[String],
    ) -> NResult<Value> {
        if address.is_empty() || address.chars().count() > 8192 {
            return fail("E_EVENT_ADDRESS", "Invalid dynamic event address");
        }
        self.shared.admit(
            op,
            args,
            declared,
            &self.shared.capabilities,
            &self.shared.cancellation,
        )?;
        if !matches!(op, "recover" | "recovery_state") {
            self.shared
                .journal
                .transaction(|db| artifacts::validate_refs(db, &json!(args)))?;
        }
        if self
            .shared
            .registry
            .as_ref()
            .is_some_and(|r| r.endpoints.contains_key(op))
        {
            return self.shared.foreign(op, args, address);
        }
        match op {
            "derive" | "derive_try" => {
                return self.shared.derive(
                    &args[0],
                    address,
                    declared,
                    &self.shared.cancellation,
                    false,
                    op,
                    args,
                )
            }
            "derive_i64" | "derive_bool" | "derive_choice" | "derive_typed" => {
                if op == "derive_choice" {
                    let options = args[1].as_array();
                    let valid = options.is_some_and(|xs| {
                        !xs.is_empty()
                            && xs.iter().all(|o| o.as_str().is_some_and(|t| !t.trim_matches(answer_space).is_empty() && t == t.trim_matches(answer_space)))
                            && xs.iter().map(|o| o.as_str().unwrap()).collect::<HashSet<_>>().len() == xs.len()
                    });
                    if !valid {
                        return fail("E_ARGUMENT", "derive_choice needs a nonempty list of distinct, trimmed, nonempty options");
                    }
                }
                return self.shared.derive(
                    &args[0],
                    address,
                    declared,
                    &self.shared.cancellation,
                    false,
                    op,
                    args,
                )
            }
            "spawn_derive" => return self.spawn(&args[0], address, declared),
            "await_derive" | "cancel_child" => return self.child(op, args, address),
            _ => {}
        }
        let mut newly_committed = false;
        let result = self.shared.journal.transaction(|db| {
            if let Some(saved) = self.shared.saved(db, address, op, args)? {
                return Ok(saved);
            }
            let result = self.local(db, op, args, address, declared)?;
            self.shared.save(db, address, op, args, &result)?;
            newly_committed = true;
            Ok(result)
        })?;
        if newly_committed {
            self.completed += 1;
            self.shared.fault.hit("after_commit", address);
            if op == "checkpoint" {
                return Err(Control::Pause);
            }
        }
        Ok(result)
    }
}
impl Drop for DurableHost {
    fn drop(&mut self) {
        let _ = self.close();
    }
}

/// Read-only inspection, preserving the reference's raw encoded journal columns.
pub fn inspect_general(path: &Path, run_id: &str) -> NResult<Value> {
    let db = open_read_only(path)?;
    db.execute_batch("BEGIN")?;
    let version: i64 = db.query_row("PRAGMA user_version", [], |r| r.get(0))?;
    if version != 2 {
        return fail("E_STORE_SCHEMA", "Expected general schema2 store");
    }
    check_declared_meta(&db)?;
    let run: Option<(String, String, Option<String>)> = db
        .query_row(
            "SELECT id,identity,result FROM g_runs WHERE id=?",
            [run_id],
            |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?)),
        )
        .optional()?;
    let (id, identity, result) =
        run.ok_or_else(|| Diagnostic::new("E_RUN_MISSING", "No general run"))?;
    let mut result = json!({"run":{"id":id,"identity":identity,"result":result}});
    for table in [
        "g_events",
        "g_intents",
        "g_provider_receipts",
        "g_reconciliations",
        "g_outbox",
        "g_children",
    ] {
        let mut statement = db.prepare(&format!("SELECT * FROM {table} WHERE run=?"))?;
        let names = statement
            .column_names()
            .iter()
            .map(|s| s.to_string())
            .collect::<Vec<_>>();
        let rows = statement
            .query_map([run_id], |row| {
                let mut object = serde_json::Map::new();
                for (index, name) in names.iter().enumerate() {
                    let value = match row.get_ref(index)? {
                        rusqlite::types::ValueRef::Null => Value::Null,
                        rusqlite::types::ValueRef::Integer(n) => json!(n),
                        rusqlite::types::ValueRef::Real(n) => json!(n),
                        rusqlite::types::ValueRef::Text(text) => {
                            json!(String::from_utf8_lossy(text))
                        }
                        rusqlite::types::ValueRef::Blob(_) => {
                            return Err(rusqlite::Error::InvalidColumnType(
                                index,
                                name.clone(),
                                rusqlite::types::Type::Blob,
                            ))
                        }
                    };
                    object.insert(name.clone(), value);
                }
                Ok(Value::Object(object))
            })?
            .collect::<Result<Vec<_>, _>>()?;
        result[&table[2..]] = json!(rows);
    }
    // Retry markers (`<address>/retry/<n>`) count against the budget but are not intents.
    let (retries, intents): (Vec<Value>, Vec<Value>) = result["intents"]
        .as_array()
        .cloned()
        .unwrap_or_default()
        .into_iter()
        .partition(|row| row["address"].as_str().is_some_and(is_retry_marker));
    result["retries"] = json!(retries);
    result["intents"] = json!(intents);
    let completed = result["events"]
        .as_array()
        .unwrap()
        .iter()
        .filter_map(|v| v["address"].as_str())
        .collect::<std::collections::BTreeSet<_>>();
    let uncertain = result["intents"]
        .as_array()
        .unwrap()
        .iter()
        .filter_map(|v| v["address"].as_str())
        .filter(|address| !completed.contains(address))
        .map(str::to_string)
        .collect::<Vec<_>>();
    let mut provider_uncertain = uncertain
        .iter()
        .cloned()
        .collect::<std::collections::BTreeSet<_>>();
    for row in result["reconciliations"].as_array().unwrap() {
        let evidence = json_decode(
            row["evidence"].as_str().unwrap(),
            "E_JOURNAL",
            "Malformed reconciliation evidence",
        )?;
        if evidence["authority_kind"] == "operator-attestation" {
            provider_uncertain.insert(row["address"].as_str().unwrap().into());
        }
    }
    result["uncertain"] = json!(uncertain);
    result["provider_uncertain"] = json!(provider_uncertain);
    Ok(result)
}

/// A trusted host verifier's explicit provenance verdict. Neither variant is
/// constructible by source programs; adapter authors remain responsible for truth.
#[derive(Clone, Debug)]
pub struct ReceiptAuthority {
    pub kind: String,
    pub authority: String,
}

pub fn verify_operator_attestation(receipt: &Value) -> NResult<ReceiptAuthority> {
    let text = artifacts::text(&receipt["text"])?;
    let evidence = &receipt["evidence"];
    let valid = evidence.as_object().is_some_and(|o| {
        o.len() == 4
            && ["kind", "authority", "statement", "observed_output_sha256"]
                .iter()
                .all(|k| o.contains_key(*k))
            && o["kind"] == "operator-observation"
            && o["authority"]
                .as_str()
                .is_some_and(|s| !s.trim().is_empty())
            && o["statement"]
                .as_str()
                .is_some_and(|s| !s.trim().is_empty())
            && o["observed_output_sha256"] == sha256(text.as_bytes())
    });
    if !valid {
        return fail(
            "E_ATTESTATION",
            "Attestation needs named operator, observation statement and matching output digest",
        );
    }
    Ok(ReceiptAuthority {
        kind: "operator-attestation".into(),
        authority: evidence["authority"].as_str().unwrap().into(),
    })
}

/// Explicit trusted-host extension. No verifier means no reconciliation. The
/// bundled provider exposes no authoritative lookup; operator evidence stays
/// distinct from a host verifier returning a provider-receipt verdict.
pub fn reconcile(
    path: &Path,
    run_id: &str,
    address: &str,
    receipt: &Value,
    verify_receipt: Option<&dyn Fn(&Value) -> NResult<ReceiptAuthority>>,
) -> NResult<Value> {
    let verify_receipt = verify_receipt.ok_or_else(|| {
        Diagnostic::new(
            "E_RECONCILE_UNSUPPORTED",
            "No authoritative receipt verifier; remains uncertain",
        )
    })?;
    let valid = receipt.as_object().is_some_and(|o| {
        o.len() == 4
            && ["receipt_id", "intent", "text", "evidence"]
                .iter()
                .all(|k| o.contains_key(*k))
            && o["receipt_id"].as_str().is_some_and(|s| !s.is_empty())
            && !o["evidence"].is_null()
    });
    if !valid {
        return fail("E_RECEIPT", "Incomplete reconciliation evidence");
    }
    let text = artifacts::text(&receipt["text"])?;
    let journal = Journal::open(path)?;
    journal.transaction(|db| {
        if is_retry_marker(address) {
            return fail("E_RECEIPT_IDENTITY", "A retry marker is not an intent");
        }
        let intent: Option<String> = db.query_row("SELECT identity FROM g_intents WHERE run=? AND address=?", params![run_id, address], |r| r.get(0)).optional()?;
        if intent.as_ref().map(|s| json_decode(s,"E_JOURNAL","Malformed intent")).transpose()?.as_ref() != Some(&receipt["intent"]) { return fail("E_RECEIPT_IDENTITY", "Receipt does not bind this original intent"); }
        let completed: bool = db.query_row("SELECT EXISTS(SELECT 1 FROM g_events WHERE run=? AND address=?)", params![run_id,address], |r| r.get(0))?;
        if completed { return fail("E_RECEIPT_REUSE", "Intent already completed"); }
        let used: bool = db.query_row("SELECT EXISTS(SELECT 1 FROM g_reconciliations WHERE receipt_id=?)", [receipt["receipt_id"].as_str().unwrap()], |r| r.get(0))?;
        if used { return fail("E_RECEIPT_REUSE", "Receipt was already used"); }
        if receipt["intent"]["kind"] == "foreign" { return fail("E_RECONCILE_UNSUPPORTED", "Foreign ABI has no authoritative reconciliation adapter"); }
        let verdict = verify_receipt(receipt)?;
        if !["provider-receipt", "operator-attestation"].contains(&verdict.kind.as_str()) || verdict.authority.is_empty() { return fail("E_RECEIPT_UNVERIFIED", "Receipt authority did not provide an explicit verified verdict"); }
        let provider_verified = verdict.kind == "provider-receipt";
        let source = receipt["intent"]["source"].as_str().ok_or_else(|| Diagnostic::new("E_RECEIPT_IDENTITY", "Original intent has no source"))?;
        let input_hash = receipt["intent"]["input_hash"].as_str().ok_or_else(|| Diagnostic::new("E_RECEIPT_IDENTITY", "Original intent has no input hash"))?;
        let evidence_record = json!({"receipt":receipt,"authority_kind":verdict.kind,"authority":verdict.authority,"provider_verified":provider_verified});
        let reference = artifacts::put(db, text, &[source.into()])?;
        let result = opaque("Artifact<Text>", &reference);
        db.execute("INSERT INTO g_reconciliations VALUES (?,?,?,?)", params![receipt["receipt_id"].as_str().unwrap(),run_id,address,canonical(&evidence_record)])?;
        db.execute("INSERT INTO g_events VALUES (?,?,?,?,?)", params![run_id,address,"derive",input_hash,canonical(&result)])?;
        Ok(json!({"status":if provider_verified {"reconciled"} else {"attested"},"authority_kind":verdict.kind,"provider_verified":provider_verified,"run_id":run_id,"address":address,"result":result}))
    })
}

pub fn reconcile_operator(
    path: &Path,
    run_id: &str,
    address: &str,
    receipt: &Value,
) -> NResult<Value> {
    reconcile(
        path,
        run_id,
        address,
        receipt,
        Some(&verify_operator_attestation),
    )
}
