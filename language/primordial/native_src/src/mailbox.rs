// SPDX-License-Identifier: AGPL-3.0-or-later
//! Durable mailbox primitives. Caller must hold the journal transaction.
use crate::{
    artifacts,
    codec::digest,
    diagnostic::{fail, Diagnostic, NResult},
};
use rusqlite::{params, Connection, OptionalExtension};
use serde_json::json;
struct BoxState {
    version: Option<i64>,
    next_sequence: Option<i64>,
}
fn get_box(db: &Connection, name: &str, capacity: i64) -> NResult<BoxState> {
    db.execute(
        "INSERT OR IGNORE INTO g_mailboxes VALUES (?,?,0,0)",
        params![name, capacity],
    )?;
    let (actual, version, next_sequence): (i64, Option<i64>, Option<i64>) = db.query_row(
        "SELECT capacity,version,next_sequence FROM g_mailboxes WHERE name=?",
        [name],
        |r| {
            Ok((
                r.get(0)?,
                r.get_ref(1)?.as_i64().ok(),
                r.get_ref(2)?.as_i64().ok(),
            ))
        },
    )?;
    if actual != capacity {
        return fail(
            "E_MAILBOX_CONFIG",
            "Mailbox capacity changed; explicit migration required",
        );
    }
    Ok(BoxState {
        version,
        next_sequence,
    })
}
fn version_matches(state: &BoxState, expected: i64) -> NResult<()> {
    if expected < 0 || state.version != Some(expected) {
        return fail(
            "E_VERSION_CONFLICT",
            "Mailbox version differs from expected version",
        );
    }
    Ok(())
}
pub fn version(db: &Connection, name: &str, capacity: i64) -> NResult<i64> {
    get_box(db, name, capacity)?.version.ok_or_else(|| {
        Diagnostic::new("E_JOURNAL", "Receipt does not match intrinsic return type").into()
    })
}
pub fn send(
    db: &Connection,
    name: &str,
    capacity: i64,
    message_id: &str,
    artifact: &str,
    expected: i64,
) -> NResult<i64> {
    if message_id.is_empty() || message_id.chars().count() > 256 {
        return fail("E_MESSAGE_ID", "Message identity must be 1..256 characters");
    }
    artifacts::load(db, artifact)?;
    let state = get_box(db, name, capacity)?;
    let fingerprint = digest(&json!({"artifact":artifact}));
    let old: Option<(String, String, i64)> = db
        .query_row(
            "SELECT fingerprint,artifact,sequence FROM g_messages WHERE mailbox=? AND message_id=?",
            params![name, message_id],
            |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?)),
        )
        .optional()?;
    if let Some((old_fingerprint, old_artifact, sequence)) = old {
        if old_fingerprint != fingerprint || old_artifact != artifact {
            return fail(
                "E_MESSAGE_CONFLICT",
                "Message identity already names different evidence",
            );
        }
        return Ok(sequence);
    }
    version_matches(&state, expected)?;
    let pending: i64 = db.query_row(
        "SELECT count(*) FROM g_messages WHERE mailbox=? AND consumed=0",
        [name],
        |r| r.get(0),
    )?;
    if pending >= capacity {
        return fail("E_BACKPRESSURE", "Mailbox is full");
    }
    let sequence = state.next_sequence.ok_or_else(|| {
        Diagnostic::new("E_JOURNAL", "Receipt does not match intrinsic return type")
    })?;
    db.execute(
        "INSERT INTO g_messages VALUES (?,?,?,?,?,0)",
        params![name, message_id, sequence, artifact, fingerprint],
    )?;
    db.execute(
        "UPDATE g_mailboxes SET next_sequence=next_sequence+1,version=version+1 WHERE name=?",
        [name],
    )?;
    Ok(sequence)
}
pub fn receive(
    db: &Connection,
    name: &str,
    capacity: i64,
    expected: i64,
) -> NResult<Option<String>> {
    let state = get_box(db, name, capacity)?;
    version_matches(&state, expected)?;
    let next:Option<(String,String,String)>=db.query_row("SELECT message_id,artifact,fingerprint FROM g_messages WHERE mailbox=? AND consumed=0 ORDER BY sequence LIMIT 1",[name],|r|Ok((r.get(0)?,r.get(1)?,r.get(2)?))).optional()?;
    let Some((message_id, artifact, fingerprint)) = next else {
        return Ok(None);
    };
    if fingerprint != digest(&json!({"artifact":artifact})) {
        return fail("E_INTEGRITY", "Mailbox evidence fingerprint mismatch");
    }
    artifacts::load(db, &artifact)?;
    db.execute(
        "UPDATE g_messages SET consumed=1 WHERE mailbox=? AND message_id=?",
        params![name, message_id],
    )?;
    db.execute(
        "UPDATE g_mailboxes SET version=version+1 WHERE name=?",
        [name],
    )?;
    Ok(Some(artifact))
}
