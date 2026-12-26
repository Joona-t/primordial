// SPDX-License-Identifier: AGPL-3.0-or-later
//! Durable artifact chain / outbox, equivalent work to `workloads/durable.prm`
//! executed by the Primordial durable runtime: for each event text, in order,
//! remember → derive (240-scalar extractive stub, source-linked) → compact →
//! recover → publish. Same artifact identity (canonical ASCII JSON envelope,
//! SHA-256), same scoped admission against the same capability file, closure
//! validation of every artifact argument, intent committed before the derive
//! "call" and receipt committed with its result, one `BEGIN IMMEDIATE`
//! transaction per operation with `PRAGMA synchronous=FULL`, fresh SQLite file.
//! Dynamic addresses are `entry:main/<event>/<op>` (Primordial's are call-path
//! derived); no fuel accounting. This is a baseline, not a second runtime.
#[path = "../common.rs"]
mod common;
use rusqlite::{params, Connection, OptionalExtension};
use serde_json::{json, Value};
use std::collections::{HashMap, HashSet};

const EFFECTS: &[(&str, &[&str])] = &[
    ("remember", &["store.write"]),
    ("derive", &["store.read", "store.write", "model.call"]),
    ("compact", &["store.read"]),
    ("recover", &["store.read"]),
    ("publish", &["store.read", "outbox.write"]),
];

struct Host {
    db: Connection,
    run_id: String,
    grants: HashMap<String, HashSet<String>>,
    max_calls: i64,
}

fn fail_db<T>(result: rusqlite::Result<T>) -> T {
    match result {
        Ok(value) => value,
        Err(err) => common::error("E_STORE", &format!("SQLite failure: {}", err)),
    }
}

fn artifact_ref(id: &str) -> Value {
    json!({"$opaque": "Artifact<Text>", "id": id})
}

/// Up-front admission, as the Primordial runtimes do before opening a store: every
/// effect the workload declares (the union of the five operations' effects) must have a
/// grant key, otherwise `E_PERMISSION "Host has not granted: …"` and no store file.
fn admit_declared(grants: &HashMap<String, HashSet<String>>) {
    let mut missing: Vec<&str> = EFFECTS
        .iter()
        .flat_map(|(_, effects)| effects.iter().copied())
        .filter(|effect| !grants.contains_key(*effect))
        .collect();
    missing.sort_unstable();
    missing.dedup();
    if !missing.is_empty() {
        common::error("E_PERMISSION", &format!("Host has not granted: {}", missing.join(", ")));
    }
}

impl Host {
    /// Per-operation admission on the resource `default` (or a `*` grant), the same
    /// diagnostic the product's `Capabilities::admit` produces.
    fn admit(&self, op: &str) {
        let effects = EFFECTS.iter().find(|(name, _)| *name == op).map(|(_, e)| *e).unwrap();
        for effect in effects {
            if !self
                .grants
                .get(*effect)
                .is_some_and(|scopes| scopes.contains("default") || scopes.contains("*"))
            {
                common::error("E_PERMISSION", &format!("Host did not grant {} on default", effect));
            }
        }
    }

    /// Verify the full source closure of an artifact, exactly as the runtime
    /// does on every use: envelope shape, digest equality, source presence,
    /// cycle and closure-size limits. Returns the root envelope.
    fn load(&self, id: &str) -> Value {
        let mut verified: HashSet<String> = HashSet::new();
        let mut stack: Vec<String> = vec![id.to_string()];
        let mut root: Option<Value> = None;
        while let Some(current) = stack.pop() {
            if verified.contains(&current) {
                continue;
            }
            if verified.len() >= 10000 {
                common::error("E_LIMIT", "Source closure exceeds 10,000 artifacts");
            }
            let row: Option<String> = fail_db(
                self.db
                    .query_row("SELECT body FROM artifacts WHERE id=?", params![current], |r| r.get(0))
                    .optional(),
            );
            let Some(body_text) = row else {
                common::error("E_SOURCE_MISSING", &format!("Artifact unavailable: {}", current))
            };
            let body: Value = match serde_json::from_str(&body_text) {
                Ok(v) => v,
                Err(_) => common::error("E_INTEGRITY", &format!("Invalid stored JSON: {}", current)),
            };
            let valid = body.as_object().is_some_and(|m| {
                m.len() == 2
                    && m.get("text").is_some_and(Value::is_string)
                    && m.get("sources").and_then(Value::as_array).is_some_and(|s| s.iter().all(Value::is_string))
            });
            if !valid {
                common::error("E_INTEGRITY", &format!("Invalid artifact envelope: {}", current));
            }
            if format!("sha256:{}", common::digest(&body)) != current {
                common::error("E_INTEGRITY", &format!("Artifact hash mismatch: {}", current));
            }
            for source in body["sources"].as_array().unwrap().iter().rev() {
                let source = source.as_str().unwrap().to_string();
                if stack.contains(&source) {
                    common::error("E_PROVENANCE_CYCLE", "Source graph contains a cycle");
                }
                stack.push(source);
            }
            verified.insert(current);
            if root.is_none() {
                root = Some(body);
            }
        }
        root.unwrap()
    }

    fn put(&self, text: &str, sources: &[String]) -> String {
        for source in sources {
            self.load(source);
        }
        let body = common::canonical(&json!({"text": text, "sources": sources}));
        let id = format!("sha256:{}", common::sha256_hex(&body));
        fail_db(self.db.execute("INSERT OR IGNORE INTO artifacts VALUES (?,?)", params![id, body]));
        self.load(&id);
        id
    }

    fn begin(&self) {
        fail_db(self.db.execute_batch("BEGIN IMMEDIATE"));
    }

    fn commit(&self) {
        fail_db(self.db.execute_batch("COMMIT"));
    }

    fn saved(&self, address: &str, op: &str, args: &Value) -> Option<Value> {
        let row: Option<(String, String, String)> = fail_db(
            self.db
                .query_row(
                    "SELECT op,input_hash,result FROM g_events WHERE run=? AND address=?",
                    params![self.run_id, address],
                    |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?)),
                )
                .optional(),
        );
        row.map(|(saved_op, hash, result)| {
            if saved_op != op || hash != common::digest(args) {
                common::error("E_EVENT_MISMATCH", "Dynamic event address reused with different operation/input");
            }
            serde_json::from_str(&result).unwrap_or_else(|_| common::error("E_JOURNAL", "Malformed general receipt"))
        })
    }

    fn save(&self, address: &str, op: &str, args: &Value, result: &Value) {
        fail_db(self.db.execute(
            "INSERT INTO g_events VALUES (?,?,?,?,?)",
            params![self.run_id, address, op, common::digest(args), common::canonical(result)],
        ));
    }

    fn validate_refs(&self, args: &Value) {
        self.begin();
        for arg in args.as_array().unwrap() {
            if arg.get("$opaque").and_then(Value::as_str) == Some("Artifact<Text>") {
                self.load(arg["id"].as_str().unwrap());
            }
        }
        self.commit();
    }

    /// One journaled local operation: admission, argument closure validation,
    /// then replay-or-perform plus receipt in a single transaction.
    fn local(&self, address: &str, op: &str, args: Value, perform: impl Fn(&Host) -> Value) -> Value {
        self.admit(op);
        if op != "recover" {
            self.validate_refs(&args);
        }
        self.begin();
        if let Some(saved) = self.saved(address, op, &args) {
            self.commit();
            return saved;
        }
        let result = perform(self);
        self.save(address, op, &args, &result);
        self.commit();
        result
    }

    fn remember(&self, address: &str, text: &str) -> String {
        let result = self.local(address, "remember", json!([text]), |host| artifact_ref(&host.put(text, &[])));
        result["id"].as_str().unwrap().to_string()
    }

    fn derive(&self, address: &str, source: &str) -> String {
        self.admit("derive");
        let args = json!([artifact_ref(source)]);
        self.validate_refs(&args);
        // Intent transaction: committed before the adapter runs.
        self.begin();
        if let Some(saved) = self.saved(address, "derive", &args) {
            self.commit();
            return saved["id"].as_str().unwrap().to_string();
        }
        let pending: Option<String> = fail_db(
            self.db
                .query_row("SELECT identity FROM g_intents WHERE run=? AND address=?", params![self.run_id, address], |r| r.get(0))
                .optional(),
        );
        if pending.is_some() {
            common::error("E_EFFECT_UNCERTAIN", "External intent has no receipt; no automatic retry");
        }
        let body = self.load(source);
        let reserved: i64 = fail_db(self.db.query_row("SELECT count(*) FROM g_intents WHERE run=?", params![self.run_id], |r| r.get(0)));
        if reserved >= self.max_calls {
            common::error("E_BUDGET", "Durable run model-call budget exhausted");
        }
        let intent = json!({
            "run_id": self.run_id, "program": "rust-baseline-1", "address": address,
            "adapter": "extractive-stub-v1", "input_hash": common::digest(&args), "source": source,
            "idempotency_key": common::digest(&json!([self.run_id, address, "rust-baseline-1"]))
        });
        fail_db(self.db.execute("INSERT INTO g_intents VALUES (?,?,?)", params![self.run_id, address, common::canonical(&intent)]));
        self.commit();
        // The offline extractive stub: a 240-scalar prefix. No model, no network.
        let derived_text: String = body["text"].as_str().unwrap().chars().take(240).collect();
        // Receipt transaction: artifact, event receipt and provider receipt together.
        self.begin();
        if self.saved(address, "derive", &args).is_some() {
            common::error("E_RECONCILE_CONFLICT", "Intent was reconciled while provider was running");
        }
        let id = self.put(&derived_text, &[source.to_string()]);
        let result = artifact_ref(&id);
        self.save(address, "derive", &args, &result);
        fail_db(self.db.execute("INSERT INTO g_provider_receipts VALUES (?,?,?)", params![self.run_id, address, "null"]));
        self.commit();
        id
    }

    fn compact(&self, address: &str, artifact: &str) -> String {
        let result = self.local(address, "compact", json!([artifact_ref(artifact)]), |host| {
            host.load(artifact);
            json!({"$opaque": "Recovery<Text>", "id": artifact})
        });
        result["id"].as_str().unwrap().to_string()
    }

    fn recover(&self, address: &str, handle: &str) -> Result<String, String> {
        let args = json!([{"$opaque": "Recovery<Text>", "id": handle}]);
        let result = self.local(address, "recover", args, |host| {
            host.load(handle);
            json!({"$type": "Outcome<Artifact<Text>>", "tag": "Ok", "values": [artifact_ref(handle)]})
        });
        if result["tag"] == "Ok" {
            Ok(result["values"][0]["id"].as_str().unwrap().to_string())
        } else {
            Err(result["values"][0].as_str().unwrap_or("").to_string())
        }
    }

    fn publish(&self, address: &str, artifact: &str) -> String {
        let result = self.local(address, "publish", json!([artifact_ref(artifact)]), |host| {
            let body = host.load(artifact);
            fail_db(host.db.execute(
                "INSERT INTO g_outbox VALUES (?,?,?,?)",
                params![host.run_id, address, artifact, body["text"].as_str().unwrap()],
            ));
            json!({"$opaque": "Receipt", "id": common::digest(&json!([host.run_id, address, artifact]))})
        });
        result["id"].as_str().unwrap().to_string()
    }
}

fn main() {
    let options = common::options();
    let input = common::read_input(&options);
    let (Some(store), Some(run_id)) = (options.get("--store"), options.get("--run-id")) else {
        common::error("E_ARGUMENT", "--store and --run-id are required")
    };
    let Some(capabilities) = options.get("--capabilities") else {
        common::error("E_ARGUMENT", "--capabilities is required")
    };
    let caps: Value = match std::fs::read(capabilities).map_err(|e| e.to_string()).and_then(|b| serde_json::from_slice(&b).map_err(|e| e.to_string())) {
        Ok(v) => v,
        Err(err) => common::error("E_CONFIG", &format!("Cannot read capabilities: {}", err)),
    };
    let mut grants: HashMap<String, HashSet<String>> = HashMap::new();
    if let Some(map) = caps.get("grants").and_then(Value::as_object) {
        for (effect, scopes) in map {
            let set = scopes.as_array().map(|a| a.iter().filter_map(Value::as_str).map(str::to_string).collect()).unwrap_or_default();
            grants.insert(effect.clone(), set);
        }
    }
    let max_calls: i64 = match options.get("--max-calls").map(|s| s.parse::<i64>()) {
        None => 100,
        Some(Ok(n)) if n >= 0 => n,
        _ => common::error("E_BUDGET", "Invalid --max-calls"),
    };
    // Declared-effect admission precedes the store, as in both Primordial engines.
    admit_declared(&grants);
    let db = fail_db(Connection::open(store));
    fail_db(db.execute_batch(
        "PRAGMA foreign_keys=ON;PRAGMA synchronous=FULL;\
         CREATE TABLE IF NOT EXISTS artifacts (id TEXT PRIMARY KEY,body TEXT NOT NULL);\
         CREATE TABLE IF NOT EXISTS g_runs (id TEXT PRIMARY KEY,identity TEXT NOT NULL,result TEXT);\
         CREATE TABLE IF NOT EXISTS g_events (run TEXT REFERENCES g_runs(id),address TEXT,op TEXT NOT NULL,input_hash TEXT NOT NULL,result TEXT NOT NULL,PRIMARY KEY(run,address));\
         CREATE TABLE IF NOT EXISTS g_intents (run TEXT REFERENCES g_runs(id),address TEXT,identity TEXT NOT NULL,PRIMARY KEY(run,address));\
         CREATE TABLE IF NOT EXISTS g_provider_receipts (run TEXT,address TEXT,body TEXT NOT NULL,PRIMARY KEY(run,address));\
         CREATE TABLE IF NOT EXISTS g_outbox (run TEXT,address TEXT,artifact TEXT REFERENCES artifacts(id),text TEXT NOT NULL,PRIMARY KEY(run,address));\
         PRAGMA user_version=2;",
    ));
    let host = Host { db, run_id: run_id.clone(), grants, max_calls };
    let identity = json!({"semantics": "rust-baseline-1", "entry": "main", "inputs": common::digest(&input), "adapter": "extractive-stub-v1"});
    host.begin();
    fail_db(host.db.execute("INSERT OR IGNORE INTO g_runs VALUES (?,?,NULL)", params![run_id, common::canonical(&identity)]));
    host.commit();
    // Kernel: typed input decoding and the event loop, after the store is open and the
    // run row exists (the Primordial native CLI decodes typed inputs inside `evaluate`,
    // after `DurableHost::open`) and before the run result is finalized (`host.finish`).
    let timing = common::timing_start(&options);
    let events = common::text_list(&input, "events");
    let mut published: Vec<Value> = Vec::with_capacity(events.len());
    for (index, event) in events.iter().enumerate() {
        let prefix = format!("entry:main/{}", index);
        let source = host.remember(&format!("{}/remember", prefix), event);
        let derived = host.derive(&format!("{}/derive", prefix), &source);
        let handle = host.compact(&format!("{}/compact", prefix), &derived);
        match host.recover(&format!("{}/recover", prefix), &handle) {
            Ok(artifact) => {
                host.publish(&format!("{}/publish", prefix), &artifact);
                published.push(json!(artifact));
            }
            Err(reason) => common::complete(json!({"tag": "Err", "values": [reason]})),
        }
    }
    let result = json!({"tag": "Ok", "values": [published]});
    common::timing_report(timing);
    host.begin();
    fail_db(host.db.execute("UPDATE g_runs SET result=? WHERE id=?", params![common::canonical(&json!(published)), run_id]));
    host.commit();
    common::complete(result)
}
