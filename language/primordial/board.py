# SPDX-License-Identifier: AGPL-3.0-or-later
"""Transactional typed append-only stigmergic blackboards; zero-poll Condition wakeups."""
import json
import threading
from .frontend import Diagnostic
from .runtime import canonical, digest

BOARD_DDL = (
    "CREATE TABLE IF NOT EXISTS g_boards ("
    "name TEXT PRIMARY KEY,"
    "capacity INTEGER NOT NULL,"
    "type_hash TEXT NOT NULL,"
    "type_spec TEXT NOT NULL,"
    "next_seq INTEGER NOT NULL)",
    "CREATE TABLE IF NOT EXISTS g_board_entries ("
    "board TEXT REFERENCES g_boards(name),"
    "seq INTEGER NOT NULL,"
    "author TEXT NOT NULL,"
    "kind TEXT NOT NULL,"
    "payload TEXT NOT NULL,"
    "fingerprint TEXT NOT NULL,"
    "PRIMARY KEY(board, seq))",
    "CREATE INDEX IF NOT EXISTS idx_g_board_entries_seq ON g_board_entries(board, seq)",
)


class Boards:
    """Append-only typed boards with monotonic sequence numbers and per-board Condition signaling."""

    def __init__(self, store):
        self.store = store
        self._lock = threading.Lock()
        self._conds = {}

    def _cond(self, name):
        with self._lock:
            cond = self._conds.get(name)
            if cond is None:
                cond = threading.Condition()
                self._conds[name] = cond
            return cond

    def notify(self, name):
        cond = self._cond(name)
        with cond:
            cond.notify_all()

    def wait_signal(self, name, timeout_s):
        cond = self._cond(name)
        with cond:
            cond.wait(timeout_s)

    @staticmethod
    def ensure_tables(db):
        rows = {
            r[0]
            for r in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('g_boards', 'g_board_entries')"
            ).fetchall()
        }
        if rows != {"g_boards", "g_board_entries"}:
            raise Diagnostic(
                "E_STORE_MIGRATION_REQUIRED",
                "Store lacks swarm-2 board tables; run `primordial migrate --store <store> --to swarm-2`",
            )

    @staticmethod
    def validate_label(value, what):
        if not isinstance(value, str) or not 1 <= len(value) <= 256:
            raise Diagnostic("E_ARGUMENT", f"{what} must be 1..256 characters")

    def post_in_tx(self, db, name, capacity, author, kind, payload, type_spec):
        self.validate_label(name, "Board name")
        self.validate_label(author, "Board author")
        self.validate_label(kind, "Board entry kind")
        self.ensure_tables(db)
        spec_json = canonical(type_spec)
        type_hash = digest(spec_json)
        db.execute(
            "INSERT OR IGNORE INTO g_boards VALUES (?,?,?,?,1)",
            (name, capacity, type_hash, spec_json),
        )
        row = db.execute(
            "SELECT capacity, type_hash, next_seq FROM g_boards WHERE name=?",
            (name,),
        ).fetchone()
        if row["type_hash"] != type_hash:
            raise Diagnostic("E_BOARD_TYPE", "Board payload type differs from board's pinned type")
        seq = row["next_seq"]
        if type(seq) is not int or seq < 1:
            raise Diagnostic("E_JOURNAL", "Malformed board sequence")
        effective_cap = min(capacity, row["capacity"])
        if seq > effective_cap:
            raise Diagnostic("E_BACKPRESSURE", "Board capacity reached")
        payload_json = canonical(payload)
        fingerprint = digest(canonical({
            "board": name,
            "seq": seq,
            "author": author,
            "kind": kind,
            "payload": payload,
        }))
        db.execute(
            "INSERT INTO g_board_entries VALUES (?,?,?,?,?,?)",
            (name, seq, author, kind, payload_json, fingerprint),
        )
        db.execute("UPDATE g_boards SET next_seq=next_seq+1 WHERE name=?", (name,))
        return seq

    def read_in_tx(self, db, name, since_seq, limit, type_spec, validate_payload):
        self.validate_label(name, "Board name")
        if type(since_seq) is not int or since_seq < 0:
            raise Diagnostic("E_ARGUMENT", "Board since_seq must be nonnegative")
        if type(limit) is not int or not 1 <= limit <= 10000:
            raise Diagnostic("E_ARGUMENT", "Board limit must be 1..10000")
        self.ensure_tables(db)
        row = db.execute(
            "SELECT type_hash FROM g_boards WHERE name=?",
            (name,),
        ).fetchone()
        if row is None:
            return []
        type_hash = digest(canonical(type_spec))
        if row["type_hash"] != type_hash:
            raise Diagnostic("E_BOARD_TYPE", "Board payload type differs from board's pinned type")
        rows = db.execute(
            "SELECT seq, author, kind, payload, fingerprint FROM g_board_entries "
            "WHERE board=? AND seq > ? ORDER BY seq ASC LIMIT ?",
            (name, since_seq, limit),
        ).fetchall()
        entry_type = "BoardEntry<" + type_spec["type"] + ">"
        out = []
        for r in rows:
            try:
                payload = json.loads(r["payload"])
            except (ValueError, TypeError) as exc:
                raise Diagnostic("E_INTEGRITY", "Malformed board entry payload") from exc
            expected_fp = digest(canonical({
                "board": name,
                "seq": r["seq"],
                "author": r["author"],
                "kind": r["kind"],
                "payload": payload,
            }))
            if r["fingerprint"] != expected_fp:
                raise Diagnostic("E_INTEGRITY", "Board entry fingerprint mismatch")
            validate_payload(payload, type_spec)
            out.append({
                "$type": entry_type,
                "fields": {
                    "seq": r["seq"],
                    "author": r["author"],
                    "kind": r["kind"],
                    "payload": payload,
                },
            })
        return out

    def seq_in_tx(self, db, name):
        self.validate_label(name, "Board name")
        self.ensure_tables(db)
        row = db.execute("SELECT next_seq FROM g_boards WHERE name=?", (name,)).fetchone()
        if row is None:
            return 0
        nxt = row["next_seq"]
        if type(nxt) is not int or nxt < 1:
            raise Diagnostic("E_JOURNAL", "Malformed board sequence")
        return nxt - 1

    def has_entries_in_tx(self, db, name):
        return self.seq_in_tx(db, name) > 0
