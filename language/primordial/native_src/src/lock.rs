// SPDX-License-Identifier: Apache-2.0
//! Lockfile verification for a compiled binary (owner decision 2026-10-27, "Require
//! --lock for new identities"). The document is the one the reference CLI writes
//! (`primordial.lock`, schema `primordial-lock-1`; see lockfile.py `read_lock`): the same
//! integrity checks with the same codes and messages, then the lock must have been written for
//! the entry file this binary was compiled from (`E_LOCK_ENTRY`, the reference's `verify_lock`
//! statement, when `compile` embedded that path), then it must name exactly the closure embedded
//! in this binary. A binary carries no module sources, so the per-module byte hashes are not
//! re-read here (a lock whose module `sha256` was altered with a recomputed `lock_hash` is the
//! documented native limit, T3/T9); every static statement the reference makes about a module
//! entry (`bytes` within the source limit, a safe relative `path`, the path the module name and
//! entry path expect) is made here with the reference's words, in the reference's order.
use crate::{
    codec,
    diagnostic::{fail, Diagnostic, NResult},
    verify::VerifiedProgram,
};
use serde_json::{Map, Value};
use std::{collections::BTreeSet, fs, io::Read};

pub const SCHEMA: &str = "primordial-lock-1";
const MAX_LOCK_BYTES: u64 = 4 * 1048576;
/// frontend.MAX_SOURCE_BYTES: no module is larger, so a locked size outside 0..=limit describes
/// nothing loadable (lockfile.py `read_lock`).
const MAX_SOURCE_BYTES: i64 = 1048576;

/// lockfile.py `safe_relative`.
fn safe_relative(text: &str) -> bool {
    !text.is_empty()
        && !text.starts_with('/')
        && !text.contains('\\')
        && !text.split('/').any(|part| matches!(part, "" | "." | ".."))
}

/// lockfile.py `module_relative_path`.
fn module_relative_path(name: &str) -> String {
    format!("{}.prm", name.split('.').collect::<Vec<_>>().join("/"))
}

/// `entry_path` is the entry source path relative to the package root as the reference CLI
/// resolved it at `compile` time (`lockfile.resolve_root`); `None` for a binary built through the
/// library without a source path, which then skips the entry-path statement.
pub fn verify_lock(path: &str, program: &VerifiedProgram, entry_path: Option<&str>) -> NResult<()> {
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
            || !entry["bytes"]
                .as_i64()
                .is_some_and(|bytes| (0..=MAX_SOURCE_BYTES).contains(&bytes))
        {
            return Err(malformed().into());
        }
    }
    let entry = object.get("entry").and_then(Value::as_str).unwrap_or("");
    if !modules.contains_key(entry) {
        return fail("E_LOCK_INVALID", "Lockfile entry module is not listed");
    }
    let locked_path = object
        .get("entry_path")
        .and_then(Value::as_str)
        .ok_or_else(|| Diagnostic::new("E_LOCK_INVALID", "Lockfile entry path must be text"))?;
    if let Some(compiled) = entry_path {
        if locked_path != compiled {
            return fail(
                "E_LOCK_ENTRY",
                format!("Lockfile was created for entry {locked_path}, not {compiled}"),
            );
        }
    }
    // The reference's `verify_lock` module loop, sorted by name (serde_json's Map is a BTreeMap), up
    // to the point where it reads the file: a binary has no module bytes to compare, so the loop
    // stops before `E_LOCK_MISSING` / `E_LOCK_MISMATCH "Locked module … has changed"`.
    for (name, module) in modules {
        let relative = module["path"].as_str().unwrap_or("");
        if !safe_relative(relative) {
            return fail(
                "E_LOCK_ESCAPE",
                format!("Lock entry for {name} is not a safe relative path"),
            );
        }
        let expected = if name == entry {
            match entry_path {
                Some(compiled) => compiled.to_string(),
                None => continue,
            }
        } else {
            module_relative_path(name)
        };
        if relative != expected {
            return fail(
                "E_LOCK_INVALID",
                format!("Lock entry for {name} points at {relative} instead of {expected}"),
            );
        }
    }
    if object.get("closure_hash").and_then(Value::as_str) != Some(program.ir.closure_hash.as_str())
        || entry != program.ir.entry_module
    {
        return fail("E_LOCK_MISMATCH", "Closure hash differs from lock");
    }
    Ok(())
}
