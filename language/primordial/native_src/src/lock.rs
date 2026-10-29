// SPDX-License-Identifier: Apache-2.0
//! Lockfile verification for a compiled binary (owner decision 2026-10-27, "Require
//! --lock for new identities"). The document is the one the reference CLI writes
//! (`primordial.lock`, schema `primordial-lock-1`; see lockfile.py `read_lock`): the same
//! integrity checks with the same codes and messages, then the lock must name exactly the
//! closure embedded in this binary. A binary carries no module sources, so the per-module
//! byte hashes are not re-read here; the closure hash is the statement a binary can check.
use crate::{
    codec,
    diagnostic::{fail, Diagnostic, NResult},
    verify::VerifiedProgram,
};
use serde_json::{Map, Value};
use std::{collections::BTreeSet, fs, io::Read};

pub const SCHEMA: &str = "primordial-lock-1";
const MAX_LOCK_BYTES: u64 = 4 * 1048576;

pub fn verify_lock(path: &str, program: &VerifiedProgram) -> NResult<()> {
    let mut bytes = Vec::new();
    fs::File::open(path)
        .and_then(|file| file.take(MAX_LOCK_BYTES + 1).read_to_end(&mut bytes))
        .map_err(|e| Diagnostic::new("E_LOCK_MISSING", format!("Lockfile cannot be read: {e}")))?;
    if bytes.len() as u64 > MAX_LOCK_BYTES {
        return fail("E_LOCK_INVALID", "Lockfile exceeds 4 MiB");
    }
    let document: Value = serde_json::from_slice(&bytes)
        .map_err(|_| Diagnostic::new("E_LOCK_INVALID", "Lockfile is not valid JSON"))?;
    let object = document
        .as_object()
        .ok_or_else(|| Diagnostic::new("E_LOCK_INVALID", "Lockfile must be a JSON object"))?;
    if object.get("schema").and_then(Value::as_str) != Some(SCHEMA) {
        return fail("E_LOCK_SCHEMA", "Unsupported lockfile schema");
    }
    if object.get("semantics").and_then(Value::as_str) != Some(program.ir.semantics.as_str()) {
        return fail(
            "E_LOCK_SCHEMA",
            "Lockfile semantics do not match this implementation",
        );
    }
    let required: BTreeSet<&str> = [
        "schema",
        "semantics",
        "entry",
        "entry_path",
        "modules",
        "closure_hash",
        "lock_hash",
    ]
    .into_iter()
    .collect();
    if object.keys().map(String::as_str).collect::<BTreeSet<_>>() != required {
        return fail("E_LOCK_INVALID", "Lockfile has unexpected or missing fields");
    }
    let body: Map<String, Value> = object
        .iter()
        .filter(|(key, _)| key.as_str() != "lock_hash")
        .map(|(key, value)| (key.clone(), value.clone()))
        .collect();
    let recomputed = codec::sha256(codec::canonical(&Value::Object(body)).as_bytes());
    if object.get("lock_hash").and_then(Value::as_str) != Some(recomputed.as_str()) {
        return fail("E_LOCK_INVALID", "Lockfile hash does not match its content");
    }
    let modules = object
        .get("modules")
        .and_then(Value::as_object)
        .filter(|modules| !modules.is_empty())
        .ok_or_else(|| Diagnostic::new("E_LOCK_INVALID", "Lockfile lists no modules"))?;
    let fields: BTreeSet<&str> = ["path", "sha256", "bytes", "imports"].into_iter().collect();
    for (name, entry) in modules {
        let malformed = || Diagnostic::new("E_LOCK_INVALID", format!("Malformed lock entry for {name}"));
        let entry = entry.as_object().ok_or_else(malformed)?;
        if entry.keys().map(String::as_str).collect::<BTreeSet<_>>() != fields
            || !entry["path"].is_string()
            || !entry["sha256"].is_string()
            || !(entry["bytes"].is_u64() || entry["bytes"].is_i64())
        {
            return Err(malformed().into());
        }
    }
    let entry = object.get("entry").and_then(Value::as_str).unwrap_or("");
    if !modules.contains_key(entry) {
        return fail("E_LOCK_INVALID", "Lockfile entry module is not listed");
    }
    if object.get("closure_hash").and_then(Value::as_str) != Some(program.ir.closure_hash.as_str())
        || entry != program.ir.entry_module
    {
        return fail("E_LOCK_MISMATCH", "Closure hash differs from lock");
    }
    Ok(())
}
