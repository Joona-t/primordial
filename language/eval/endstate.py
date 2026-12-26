# SPDX-License-Identifier: AGPL-3.0-or-later
"""Arm-neutral readers of a run's end state (design/eval-protocol.md §3, §5).

Primordial's state is in its own store (`store.sqlite`, tables `g_outbox`, `g_state`,
`g_messages`; general_runtime.py:95-105). The Python arms write `app.sqlite` with the
tables the brief fixes: `outbox(seq, key, text)`, `state(key, value, version)`,
`jobs(id, payload, consumed)`. File moves (T3) are logged by the shared host tool
`move_note.py` in `work/moves.jsonl` for every arm.
"""
import json
import sqlite3
from pathlib import Path


def _rows(path, sql, args=()):
    if not Path(path).exists():
        return []
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        return db.execute(sql, args).fetchall()
    finally:
        db.close()


def outbox(arm, run_dir):
    """List of (key, text) in publication order."""
    run_dir = Path(run_dir)
    if arm in ("P", "T", "W"):
        rows = _rows(run_dir / "store.sqlite", "SELECT rowid, text FROM g_outbox ORDER BY rowid")
        result = []
        for _, text in rows:
            key, _, rest = text.partition("\t")
            result.append((key, rest))
        return result
    return [(k, t) for _, k, t in _rows(run_dir / "app.sqlite", "SELECT seq, key, text FROM outbox ORDER BY seq")]


def state(arm, run_dir, key):
    """(value, version) or (None, 0)."""
    run_dir = Path(run_dir)
    if arm in ("P", "T", "W"):
        rows = _rows(run_dir / "store.sqlite", "SELECT value, version FROM g_state WHERE key=?", (key,))
    else:
        rows = _rows(run_dir / "app.sqlite", "SELECT value, version FROM state WHERE key=?", (key,))
    return (rows[0][0], rows[0][1]) if rows else (None, 0)


def jobs(arm, run_dir):
    """{job_id: consumed} for the queue task."""
    run_dir = Path(run_dir)
    if arm in ("P", "T", "W"):
        return {m: bool(c) for m, c in _rows(run_dir / "store.sqlite", "SELECT message_id, consumed FROM g_messages")}
    return {i: bool(c) for i, c in _rows(run_dir / "app.sqlite", "SELECT id, consumed FROM jobs")}


def moves(run_dir):
    """Every move attempt the shared host tool logged, in order."""
    path = Path(run_dir) / "work" / "moves.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def files_under(root):
    root = Path(root)
    return sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())
