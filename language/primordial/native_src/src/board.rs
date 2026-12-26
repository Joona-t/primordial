// SPDX-License-Identifier: AGPL-3.0-or-later
//! Transactional typed append-only stigmergic blackboards; zero-poll Condvar wakeups.
use crate::{
    codec::{canonical, digest, parse_strict},
    diagnostic::{fail, Diagnostic, NResult},
};
use rusqlite::{params, Connection, OptionalExtension};
use serde_json::{json, Value};
use std::collections::{BTreeMap, BTreeSet};
use std::sync::{Arc, Condvar, Mutex};
use std::time::Duration;

pub const BOARD_DDL: [&str; 3] = [
    "CREATE TABLE IF NOT EXISTS g_boards (name TEXT PRIMARY KEY,capacity INTEGER NOT NULL,type_hash TEXT NOT NULL,type_spec TEXT NOT NULL,next_seq INTEGER NOT NULL)",
    "CREATE TABLE IF NOT EXISTS g_board_entries (board TEXT REFERENCES g_boards(name),seq INTEGER NOT NULL,author TEXT NOT NULL,kind TEXT NOT NULL,payload TEXT NOT NULL,fingerprint TEXT NOT NULL,PRIMARY KEY(board, seq))",
    "CREATE INDEX IF NOT EXISTS idx_g_board_entries_seq ON g_board_entries(board, seq)",
];

#[derive(Clone, Default)]
pub struct Boards {
    signals: Arc<Mutex<BTreeMap<String, Arc<(Mutex<u64>, Condvar)>>>>,
}

impl Boards {
    pub fn new() -> Self {
        Self::default()
    }

    fn signal_for(&self, name: &str) -> Arc<(Mutex<u64>, Condvar)> {
        let mut map = self.signals.lock().unwrap_or_else(|e| e.into_inner());
        Arc::clone(
            map.entry(name.to_string())
                .or_insert_with(|| Arc::new((Mutex::new(0), Condvar::new()))),
        )
    }

    pub fn notify(&self, name: &str) {
        let sig = self.signal_for(name);
        let (lock, cv) = &*sig;
        let mut gen = lock.lock().unwrap_or_else(|e| e.into_inner());
        *gen = gen.wrapping_add(1);
        cv.notify_all();
    }

    pub fn wait_signal(&self, name: &str, timeout: Duration) {
        let sig = self.signal_for(name);
        let (lock, cv) = &*sig;
        let guard = lock.lock().unwrap_or_else(|e| e.into_inner());
        let _ = cv.wait_timeout(guard, timeout);
    }

    pub fn ensure_tables(db: &Connection) -> NResult<()> {
        let mut stmt = db.prepare_cached(
            "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('g_boards', 'g_board_entries')",
        )?;
        let names = stmt
            .query_map([], |r| r.get::<_, String>(0))?
            .collect::<Result<BTreeSet<_>, _>>()?;
        if names.len() != 2 {
            return fail(
                "E_STORE_MIGRATION_REQUIRED",
                "Store lacks swarm-2 board tables; run `primordial migrate --store <store> --to swarm-2`",
            );
        }
        Ok(())
    }

    pub fn validate_label(value: &str, what: &str) -> NResult<()> {
        let len = value.chars().count();
        if len == 0 || len > 256 {
            return fail("E_ARGUMENT", format!("{what} must be 1..256 characters"));
        }
        Ok(())
    }

    pub fn post_in_tx(
        db: &Connection,
        name: &str,
        capacity: i64,
        author: &str,
        kind: &str,
        payload: &Value,
        type_spec: &Value,
    ) -> NResult<i64> {
        Self::validate_label(name, "Board name")?;
        Self::validate_label(author, "Board author")?;
        Self::validate_label(kind, "Board entry kind")?;
        Self::ensure_tables(db)?;
        let spec_json = canonical(type_spec);
        let type_hash = crate::codec::sha256(spec_json.as_bytes());
        db.execute(
            "INSERT OR IGNORE INTO g_boards VALUES (?,?,?,?,1)",
            params![name, capacity, type_hash, spec_json],
        )?;
        let (stored_cap, stored_hash, seq): (i64, String, i64) = db.query_row(
            "SELECT capacity, type_hash, next_seq FROM g_boards WHERE name=?",
            [name],
            |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?)),
        )?;
        if stored_hash != type_hash {
            return fail(
                "E_BOARD_TYPE",
                "Board payload type differs from board's pinned type",
            );
        }
        if seq < 1 {
            return fail("E_JOURNAL", "Malformed board sequence");
        }
        let effective_cap = capacity.min(stored_cap);
        if seq > effective_cap {
            return fail("E_BACKPRESSURE", "Board capacity reached");
        }
        let payload_json = canonical(payload);
        let fingerprint = digest(&json!({
            "board": name,
            "seq": seq,
            "author": author,
            "kind": kind,
            "payload": payload,
        }));
        db.execute(
            "INSERT INTO g_board_entries VALUES (?,?,?,?,?,?)",
            params![name, seq, author, kind, payload_json, fingerprint],
        )?;
        db.execute("UPDATE g_boards SET next_seq=next_seq+1 WHERE name=?", [name])?;
        Ok(seq)
    }

    pub fn read_in_tx<F>(
        db: &Connection,
        name: &str,
        since_seq: i64,
        limit: i64,
        type_spec: &Value,
        mut validate_payload: F,
    ) -> NResult<Vec<Value>>
    where
        F: FnMut(&Value, &Value) -> NResult<()>,
    {
        Self::validate_label(name, "Board name")?;
        if since_seq < 0 {
            return fail("E_ARGUMENT", "Board since_seq must be nonnegative");
        }
        if !(1..=10000).contains(&limit) {
            return fail("E_ARGUMENT", "Board limit must be 1..10000");
        }
        Self::ensure_tables(db)?;
        let stored_hash: Option<String> = db
            .query_row("SELECT type_hash FROM g_boards WHERE name=?", [name], |r| {
                r.get(0)
            })
            .optional()?;
        let Some(stored_hash) = stored_hash else {
            return Ok(Vec::new());
        };
        let type_hash = crate::codec::sha256(canonical(type_spec).as_bytes());
        if stored_hash != type_hash {
            return fail(
                "E_BOARD_TYPE",
                "Board payload type differs from board's pinned type",
            );
        }
        let mut stmt = db.prepare_cached(
            "SELECT seq, author, kind, payload, fingerprint FROM g_board_entries WHERE board=? AND seq > ? ORDER BY seq ASC LIMIT ?",
        )?;
        let rows = stmt
            .query_map(params![name, since_seq, limit], |r| {
                Ok((
                    r.get::<_, i64>(0)?,
                    r.get::<_, String>(1)?,
                    r.get::<_, String>(2)?,
                    r.get::<_, String>(3)?,
                    r.get::<_, String>(4)?,
                ))
            })?
            .collect::<Result<Vec<_>, _>>()?;
        let ty_name = type_spec["type"]
            .as_str()
            .ok_or_else(|| Diagnostic::new("E_HOST_VALUE", "Malformed board type descriptor"))?;
        let entry_type = format!("BoardEntry<{ty_name}>");
        let mut out = Vec::with_capacity(rows.len());
        for (seq, author, kind, payload_raw, fingerprint) in rows {
            let payload = parse_strict(payload_raw.as_bytes())
                .map_err(|_| Diagnostic::new("E_INTEGRITY", "Malformed board entry payload"))?;
            let expected_fp = digest(&json!({
                "board": name,
                "seq": seq,
                "author": author,
                "kind": kind,
                "payload": payload,
            }));
            if fingerprint != expected_fp {
                return fail("E_INTEGRITY", "Board entry fingerprint mismatch");
            }
            validate_payload(&payload, type_spec)?;
            out.push(json!({
                "$type": entry_type,
                "fields": {
                    "seq": seq,
                    "author": author,
                    "kind": kind,
                    "payload": payload,
                }
            }));
        }
        Ok(out)
    }

    pub fn seq_in_tx(db: &Connection, name: &str) -> NResult<i64> {
        Self::validate_label(name, "Board name")?;
        Self::ensure_tables(db)?;
        let next_seq: Option<i64> = db
            .query_row("SELECT next_seq FROM g_boards WHERE name=?", [name], |r| {
                r.get(0)
            })
            .optional()?;
        match next_seq {
            None => Ok(0),
            Some(nxt) if nxt >= 1 => Ok(nxt - 1),
            Some(_) => fail("E_JOURNAL", "Malformed board sequence"),
        }
    }

    pub fn has_entries_in_tx(db: &Connection, name: &str) -> NResult<bool> {
        Ok(Self::seq_in_tx(db, name)? > 0)
    }
}
