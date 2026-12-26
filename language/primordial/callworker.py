# SPDX-License-Identifier: AGPL-3.0-or-later
"""The detached model-call worker (`--detached-calls`, 2026-11-05).

One process per provider call, started by the runtime in its own session so it outlives the
program: it claims the call by inserting a pending row in the results database beside the store (the primary key
makes the claim exclusive, so a call is issued by exactly one worker), runs the provider, and
replaces the row with the response or the provider's fault. The runtime, or the runtime that
restarts after a kill, reads the row and commits the receipt from it; a program killed while
its calls are in flight therefore loses none of them. The config file holds everything the
worker needs, so it depends on no live process.

    python -m primordial.callworker <config.json>

Exit 0: a final row was written. Exit 3: another worker owned the call. Exit 4: bad config.
"""
import json
import os
import sqlite3
import sys
import uuid
from pathlib import Path

from .frontend import Diagnostic
from .general_runtime import acquire_holder_lock, release_holder_lock
from .providers import provider_from_config, subscription_environment
from .runtime import canonical


def open_results(path):
    """The results database next to the store (`<store>.calls/results.sqlite`): claims and
    responses of detached calls. A side database, so the store's declared schema is unchanged."""
    db = sqlite3.connect(path, isolation_level=None, timeout=10, check_same_thread=False)
    db.execute("PRAGMA synchronous=FULL")
    db.execute("CREATE TABLE IF NOT EXISTS call_results (run TEXT,address TEXT,body TEXT NOT NULL,PRIMARY KEY(run,address))")
    return db


def claim(db, run_id, key, holder, claim_token=None):
    """Insert or upgrade the pending row; False when the key is already owned by another worker."""
    db.execute("BEGIN IMMEDIATE")
    try:
        row = db.execute("SELECT body FROM call_results WHERE run=? AND address=?", (run_id, key)).fetchone()
        pending_body = canonical({"pending": True, "holder": holder})
        if row is None:
            db.execute("INSERT INTO call_results VALUES (?,?,?)", (run_id, key, pending_body))
            db.execute("COMMIT")
            return True
        try:
            existing = json.loads(row[0])
        except ValueError:
            db.execute("ROLLBACK")
            return False
        if (
            isinstance(existing, dict)
            and existing.get("pending") is True
            and existing.get("pre_claimed") is True
            and claim_token is not None
            and existing.get("claim_token") == claim_token
        ):
            db.execute("UPDATE call_results SET body=? WHERE run=? AND address=?", (pending_body, run_id, key))
            db.execute("COMMIT")
            return True
        db.execute("ROLLBACK")
        return False
    except sqlite3.IntegrityError:
        db.execute("ROLLBACK")
        return False
    except BaseException:
        db.execute("ROLLBACK")
        raise


def main(argv):
    try:
        config = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        run_id, key, provider = config["run_id"], config["key"], config["provider"]
        adapter = provider_from_config(provider)
    except (IndexError, KeyError, TypeError, ValueError, OSError, Diagnostic):
        return 4
    results_path = Path(os.path.abspath(config["results"]))
    store_parent = results_path.parent.parent if results_path.parent.name.endswith(".calls") else results_path.parent
    token = uuid.uuid4().hex
    try:
        lock_file, lock_path = acquire_holder_lock(store_parent / "store", token)
    except OSError:
        return 4
    holder = {"pid": os.getpid(), "token": token, "lock_file": lock_path}
    db = open_results(config["results"])
    try:
        if not claim(db, run_id, key, holder, config.get("claim_token")):
            return 3
        # The provider learns which program it serves; a fault injector that kills "the program"
        # kills that process, not this worker (eval shim, amendment 8).
        env = dict(subscription_environment(), PRIMORDIAL_PROGRAM_PID=str(config["program_pid"]))
        try:
            result = adapter.derive(config["prompt"], schema=config.get("schema"), env=env)
            body = {"text": result.text, "receipt": result.receipt, "holder": holder}
        except Diagnostic as exc:
            body = {"fault": exc.code, "message": exc.message, "holder": holder}
        db.execute("UPDATE call_results SET body=? WHERE run=? AND address=?", (canonical(body), run_id, key))
        return 0
    finally:
        db.close()
        release_holder_lock(lock_file, lock_path)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
