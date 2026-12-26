// SPDX-License-Identifier: AGPL-3.0-or-later
//! The detached model-call worker (`--detached-calls`, 2026-11-05; reference: `callworker.py`).
//!
//! One process per provider call, started by the runtime in its own session so it outlives the
//! program: it claims the call by inserting a pending row in the results database beside the
//! store (`<store>.calls/results.sqlite`; the primary key makes the claim exclusive, so a call is
//! issued by exactly one worker), runs the provider, and replaces the row with the response or
//! the provider's fault. The runtime, or the one that restarts after a kill, reads the row and
//! commits the receipt from it. The worker is this same binary invoked as
//! `<binary> --primordial-call-worker <config.json>`; exit 0 wrote a final row, 3 lost the claim,
//! 4 could not read its configuration.
use crate::{
    codec::{canonical, parse_strict, sha256},
    diagnostic::{Control, NResult},
    process::{Budget, Cancellation},
    providers::Provider,
};
use rusqlite::{params, Connection, OptionalExtension};
use serde_json::{json, Value};
use std::{fs, path::Path, time::SystemTime};

pub fn open_results(path: &Path) -> NResult<Connection> {
    let db = Connection::open(path)?;
    db.busy_timeout(std::time::Duration::from_secs(10))?;
    db.execute_batch("PRAGMA synchronous=FULL; CREATE TABLE IF NOT EXISTS call_results (run TEXT,address TEXT,body TEXT NOT NULL,PRIMARY KEY(run,address))")?;
    Ok(db)
}

/// Insert or upgrade the pending row; `false` when the key is already owned by another worker.
fn claim(
    db: &Connection,
    run_id: &str,
    key: &str,
    holder: &Value,
    claim_token: Option<&str>,
) -> NResult<bool> {
    db.execute_batch("BEGIN IMMEDIATE")?;
    let existing: Option<String> = match db
        .query_row(
            "SELECT body FROM call_results WHERE run=? AND address=?",
            params![run_id, key],
            |r| r.get(0),
        )
        .optional()
    {
        Ok(row) => row,
        Err(err) => {
            let _ = db.execute_batch("ROLLBACK");
            return Err(err.into());
        }
    };
    let pending_body = canonical(&json!({"pending": true, "holder": holder}));
    let claimed = match existing {
        None => match db.execute(
            "INSERT INTO call_results VALUES (?,?,?)",
            params![run_id, key, pending_body],
        ) {
            Ok(1) => true,
            Ok(_) => false,
            Err(err) => {
                let _ = db.execute_batch("ROLLBACK");
                return Err(err.into());
            }
        },
        Some(raw) => {
            let matches_preclaim = parse_strict(raw.as_bytes())
                .ok()
                .and_then(|v| v.as_object().cloned())
                .is_some_and(|obj| {
                    obj.get("pending").and_then(Value::as_bool) == Some(true)
                        && obj.get("pre_claimed").and_then(Value::as_bool) == Some(true)
                        && claim_token.is_some()
                        && obj.get("claim_token").and_then(Value::as_str) == claim_token
                });
            if matches_preclaim {
                match db.execute(
                    "UPDATE call_results SET body=? WHERE run=? AND address=?",
                    params![pending_body, run_id, key],
                ) {
                    Ok(1) => true,
                    Ok(_) => false,
                    Err(err) => {
                        let _ = db.execute_batch("ROLLBACK");
                        return Err(err.into());
                    }
                }
            } else {
                false
            }
        }
    };
    if claimed {
        db.execute_batch("COMMIT")?;
    } else {
        let _ = db.execute_batch("ROLLBACK");
    }
    Ok(claimed)
}

pub fn dispatch_worker() -> Option<i32> {
    let args = std::env::args().collect::<Vec<_>>();
    if args.get(1).map(String::as_str) != Some("--primordial-call-worker") {
        return None;
    }
    Some(run(args.get(2).map(String::as_str)))
}

fn run(path: Option<&str>) -> i32 {
    let Some(path) = path else { return 4 };
    let Ok(raw) = fs::read(path) else { return 4 };
    let Ok(config) = parse_strict(&raw) else { return 4 };
    let (Some(results), Some(run_id), Some(key), Some(prompt), Some(options)) = (
        config.get("results").and_then(Value::as_str),
        config.get("run_id").and_then(Value::as_str),
        config.get("key").and_then(Value::as_str),
        config.get("prompt").and_then(Value::as_str),
        config.get("provider"),
    ) else {
        return 4;
    };
    let Ok(provider) = Provider::from_options(options) else { return 4 };
    let timeout = options.get("timeout").and_then(Value::as_f64).unwrap_or(60.0);
    // The budget's deadline must not fall before the provider's own timeout, or the row would
    // say E_DEADLINE where the reference says E_PROVIDER_TIMEOUT (review 4, F1).
    let Ok(budget) = Budget::new(1u64, 1048576u64, timeout + 86400.0) else { return 4 };
    let Ok(db) = open_results(Path::new(results)) else { return 4 };
    let results_path = Path::new(results);
    let results_abs = if results_path.is_absolute() {
        results_path.to_path_buf()
    } else {
        match std::env::current_dir() {
            Ok(cwd) => cwd.join(results_path),
            Err(_) => return 4,
        }
    };
    let results_parent = results_abs.parent().unwrap_or_else(|| Path::new("."));
    let store_parent = if results_parent
        .file_name()
        .and_then(|n| n.to_str())
        .is_some_and(|n| n.ends_with(".calls"))
    {
        results_parent.parent().unwrap_or(results_parent)
    } else {
        results_parent
    };
    let nanos = SystemTime::now()
        .duration_since(SystemTime::UNIX_EPOCH)
        .map(|d| d.as_nanos())
        .unwrap_or(0);
    let token = sha256(format!("{}:{nanos}:{run_id}:{key}", std::process::id()).as_bytes());
    let Ok(holder_lock) = crate::durable::HolderLock::acquire(&store_parent.join("store"), &token) else {
        return 4;
    };
    let holder = json!({
        "pid": std::process::id(),
        "token": token,
        "lock_file": holder_lock.path_str(),
    });
    let claim_token = config.get("claim_token").and_then(Value::as_str);
    match claim(&db, run_id, key, &holder, claim_token) {
        Ok(true) => {}
        Ok(false) => return 3,
        Err(_) => return 4,
    }
    // The provider learns which program it serves; a fault injector that kills "the program"
    // kills that process, not this worker (eval shim, amendment 8).
    if let Some(pid) = config.get("program_pid").and_then(Value::as_u64) {
        crate::process::set_program_pid(pid);
    }
    let schema = config.get("schema").filter(|v| !v.is_null());
    let body = match provider.derive(prompt, schema, &Cancellation::new(), &budget) {
        Ok(result) => json!({"text": result.text, "receipt": result.receipt, "holder": holder}),
        Err(Control::Error(d)) => json!({"fault": d.code, "message": d.message, "holder": holder}),
        Err(_) => json!({"fault": "E_PROVIDER_EXIT", "message": "Provider call did not complete", "holder": holder}),
    };
    let rc = match db.execute(
        "UPDATE call_results SET body=? WHERE run=? AND address=?",
        params![canonical(&body), run_id, key],
    ) {
        Ok(1) => 0,
        _ => 4,
    };
    drop(holder_lock);
    rc
}
