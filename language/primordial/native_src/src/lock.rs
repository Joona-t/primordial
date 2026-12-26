// SPDX-License-Identifier: AGPL-3.0-or-later
//! Lockfile verification for a compiled binary (owner decision 2026-10-27, "Require
//! --lock for new identities"). The document is the one the reference CLI writes
//! (`primordial.lock`, schema `primordial-lock-1`; see lockfile.py `read_lock`): the same
//! integrity checks with the same codes and messages, then the lock must have been written for
//! the entry file this binary was compiled from (`E_LOCK_ENTRY`, the reference's `verify_lock`
//! statement, when `compile` embedded that path), then every statement `verify_lock` makes about
//! a module entry (`bytes` within the source limit, a safe relative `path`, the path the module
//! name and entry path expect, and the module's byte count and sha256) and the module-set and
//! closure-hash statements of `locked_load`, with the reference's words, in the reference's order.
//! Where the reference reads a module file, this engine reads the module's source text out of the
//! embedded IR (`ir.modules[].source`, the file's bytes decoded as strict UTF-8 with no
//! normalization, general/checker.py), so the locked bytes are what the binary carries. The one
//! statement a binary cannot make is about the disk: a locked module outside the embedded closure
//! is `E_LOCK_MISSING` on the reference when its file is absent and `E_LOCK_MISMATCH` "Closure
//! differs from lock" when present; a binary has no package root at run time and always makes
//! the closure statement.
use crate::{
    codec,
    diagnostic::{fail, Diagnostic, NResult},
    verify::VerifiedProgram,
};
use serde_json::{Map, Value};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    io::Read,
};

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

/// Python's `str(sorted_list_of_names)`: module names are identifiers (letters, digits, `_`,
/// `.`), so repr quotes each with single quotes. A hand-written lock can name a module containing
/// `'`, which repr prints in double quotes when the name holds no `"` (lock_corpus_r1 F3); the
/// reference's `str(list)` at `lockfile.py` makes that statement, so the binary spells it the same.
fn python_list<'a>(names: impl Iterator<Item = &'a &'a str>) -> String {
    format!(
        "[{}]",
        names
            .map(|name| {
                if name.contains('\'') && !name.contains('"') {
                    format!("\"{name}\"")
                } else {
                    format!("'{name}'")
                }
            })
            .collect::<Vec<_>>()
            .join(", ")
    )
}

/// `entry_path` is the entry source path relative to the package root as the reference CLI
/// resolved it at `compile` time (`lockfile.resolve_root`); `None` for a binary built through the
/// library without a source path, which then skips the entry-path statement.
pub fn verify_lock(path: &str, program: &VerifiedProgram, entry_path: Option<&str>) -> NResult<()> {
    let hashes: Vec<(&str, usize, String)> = program
        .ir
        .modules
        .iter()
        .map(|m| (m.name.as_str(), m.source.len(), codec::sha256(m.source.as_bytes())))
        .collect();
    let refs: Vec<(&str, usize, &str)> = hashes
        .iter()
        .map(|(n, len, h)| (*n, *len, h.as_str()))
        .collect();
    verify_lock_parts(
        path,
        &program.ir.semantics,
        &program.ir.entry_module,
        &program.ir.closure_hash,
        &refs,
        entry_path,
    )
}

/// Same lockfile verification directly from compile-time verified static metadata
/// `(semantics, entry_module, closure_hash, &[(module_name, source_bytes, source_sha256)])`,
/// avoiding runtime IR JSON parsing on pure typed executions.
pub fn verify_lock_parts(
    path: &str,
    semantics: &str,
    entry_module: &str,
    closure_hash: &str,
    modules_meta: &[(&str, usize, &str)],
    entry_path: Option<&str>,
) -> NResult<()> {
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
    if object.get("semantics").and_then(Value::as_str) != Some(semantics) {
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
        return fail(
            "E_LOCK_INVALID",
            "Lockfile has unexpected or missing fields",
        );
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
        let malformed =
            || Diagnostic::new("E_LOCK_INVALID", format!("Malformed lock entry for {name}"));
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
    // The reference's `verify_lock` module loop, sorted by name (serde_json's Map is a BTreeMap).
    // Where it reads the module file and compares size and sha256, this engine compares the
    // module's embedded source text (the same bytes, see the module doc). A locked module that is
    // not in the embedded closure has no source here and is left to the module-set statement.
    let sources: BTreeMap<&str, (usize, &str)> = modules_meta
        .iter()
        .map(|(name, len, sha)| (*name, (*len, *sha)))
        .collect();
    for (name, module) in modules {
        let relative = module["path"].as_str().unwrap_or("");
        if !safe_relative(relative) {
            return fail(
                "E_LOCK_ESCAPE",
                format!("Lock entry for {name} is not a safe relative path"),
            );
        }
        // A library-built binary (no entry path) skips the entry module's expected-path comparison.
        let expected = if name == entry {
            entry_path.map(str::to_string)
        } else {
            Some(module_relative_path(name))
        };
        if let Some(expected) = expected {
            if relative != expected {
                return fail(
                    "E_LOCK_INVALID",
                    format!("Lock entry for {name} points at {relative} instead of {expected}"),
                );
            }
        }
        if let Some(&(src_len, src_sha)) = sources.get(name.as_str()) {
            if module["bytes"].as_i64() != Some(src_len as i64)
                || module["sha256"].as_str() != Some(src_sha)
            {
                return fail(
                    "E_LOCK_MISMATCH",
                    format!("Locked module {name} has changed"),
                );
            }
        }
    }
    // lockfile.py `locked_load`: the loaded closure is exactly the locked module set, then the
    // closure hash and entry module.
    let locked: BTreeSet<&str> = modules.keys().map(String::as_str).collect();
    let closure: BTreeSet<&str> = sources.keys().copied().collect();
    if locked != closure {
        return fail(
            "E_LOCK_MISMATCH",
            format!(
                "Closure differs from lock; unlocked: {}, unused: {}",
                python_list(closure.difference(&locked)),
                python_list(locked.difference(&closure))
            ),
        );
    }
    if object.get("closure_hash").and_then(Value::as_str) != Some(closure_hash)
        || entry != entry_module
    {
        return fail("E_LOCK_MISMATCH", "Closure hash differs from lock");
    }
    Ok(())
}
