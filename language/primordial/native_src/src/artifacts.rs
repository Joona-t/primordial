// SPDX-License-Identifier: AGPL-3.0-or-later
//! Exact canonical artifact envelopes and iterative full source-DAG verification.
use crate::{
    codec::{canonical, digest},
    diagnostic::{fail, Diagnostic, NResult},
};
use rusqlite::{params, Connection, OptionalExtension};
use serde_json::{json, Value};
use std::collections::BTreeSet;

pub fn reference(value: &str) -> bool {
    value.len() == 71
        && value.starts_with("sha256:")
        && value.as_bytes()[7..]
            .iter()
            .all(|c| c.is_ascii_digit() || (*c >= b'a' && *c <= b'f'))
}
pub fn text(value: &Value) -> NResult<&str> {
    let text = value
        .as_str()
        .ok_or_else(|| Diagnostic::new("E_ADAPTER_RESULT", "Expected text from host adapter"))?;
    if text.len() > 1048576 {
        return fail("E_LIMIT", "Text exceeds 1 MiB");
    }
    Ok(text)
}
pub fn opaque(kind: &str, id: &str) -> Value {
    json!({"$opaque":kind,"id":id})
}
pub fn outcome(kind: &str, ok: bool, payload: Value) -> Value {
    json!({"$type":format!("Outcome<{kind}>"),"tag":if ok{"Ok"}else{"Err"},"values":[payload]})
}
pub fn failure(kind: &str, code: &str) -> Value {
    outcome(kind, false, json!(code))
}
pub fn handle<'a>(value: &'a Value, kind: &str) -> NResult<&'a str> {
    let valid = value.as_object().is_some_and(|o| {
        o.len() == 2
            && o.get("$opaque") == Some(&json!(kind))
            && o.get("id").is_some_and(Value::is_string)
    });
    if !valid {
        return fail("E_HOST_VALUE", format!("Malformed opaque {kind}"));
    }
    Ok(value["id"].as_str().unwrap())
}
pub fn load(db: &Connection, reference_id: &str) -> NResult<Value> {
    let (mut visiting, mut verified, mut root) = (BTreeSet::new(), BTreeSet::new(), None);
    let mut stack = vec![(reference_id.to_string(), false)];
    while let Some((current, leaving)) = stack.pop() {
        if !reference(&current) {
            return fail("E_REFERENCE", "Malformed artifact reference");
        }
        if leaving {
            visiting.remove(&current);
            verified.insert(current);
            continue;
        }
        if verified.contains(&current) {
            continue;
        }
        if visiting.contains(&current) {
            return fail("E_PROVENANCE_CYCLE", "Source graph contains a cycle");
        }
        if verified.len() + visiting.len() >= 10000 {
            return fail("E_LIMIT", "Source closure exceeds 10,000 artifacts");
        }
        let encoded: Option<String> = db
            .prepare_cached("SELECT body FROM artifacts WHERE id=?")?
            .query_row([&current], |row| row.get(0))
            .optional()?;
        let encoded = encoded.ok_or_else(|| {
            Diagnostic::new(
                "E_SOURCE_MISSING",
                format!("Artifact unavailable: {current}"),
            )
        })?;
        let body: Value = serde_json::from_str(&encoded).map_err(|_| {
            Diagnostic::new("E_INTEGRITY", format!("Invalid stored JSON: {current}"))
        })?;
        if !body.as_object().is_some_and(|o| {
            o.len() == 2
                && o.get("text").is_some_and(Value::is_string)
                && o.get("sources")
                    .and_then(Value::as_array)
                    .is_some_and(|xs| xs.iter().all(Value::is_string))
        }) {
            return fail(
                "E_INTEGRITY",
                format!("Invalid artifact envelope: {current}"),
            );
        }
        if format!("sha256:{}", digest(&body)) != current {
            return fail("E_INTEGRITY", format!("Artifact hash mismatch: {current}"));
        }
        if root.is_none() {
            root = Some(body.clone());
        }
        visiting.insert(current.clone());
        stack.push((current, true));
        for source in body["sources"].as_array().unwrap().iter().rev() {
            stack.push((source.as_str().unwrap().into(), false));
        }
    }
    root.ok_or_else(|| Diagnostic::new("E_REFERENCE", "Malformed artifact reference").into())
}
pub fn put(db: &Connection, content: &str, sources: &[String]) -> NResult<String> {
    text(&json!(content))?;
    for source in sources {
        load(db, source)?;
    }
    let body = json!({"text":content,"sources":sources});
    let reference = format!("sha256:{}", digest(&body));
    db.prepare_cached("INSERT OR IGNORE INTO artifacts VALUES (?,?)")?
        .execute(params![reference, canonical(&body)])?;
    load(db, &reference)?;
    Ok(reference)
}
pub fn validate_refs(db: &Connection, value: &Value) -> NResult<()> {
    let mut stack = vec![value];
    while let Some(value) = stack.pop() {
        match value {
            Value::Object(object) => {
                if object.get("$opaque") == Some(&json!("Artifact<Text>")) {
                    load(db, handle(value, "Artifact<Text>")?)?;
                }
                stack.extend(object.values());
            }
            Value::Array(items) => stack.extend(items),
            _ => {}
        }
    }
    Ok(())
}
