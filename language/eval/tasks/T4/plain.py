# SPDX-License-Identifier: AGPL-3.0-or-later
"""T4, plain Python: a job is marked consumed in the same sqlite transaction that records its
result; a kill before that transaction leaves the job unconsumed; resume is the same command."""
import argparse
import json
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

CLAUDE_ARGS = ["--safe-mode", "--restricted", "--tools", "", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
               "--no-session-persistence", "--output-format", "json", "-p"]


def ask(prompt, attempts=3):
    last = None
    for _ in range(attempts):
        proc = subprocess.run(["claude"] + CLAUDE_ARGS, input=prompt, capture_output=True, text=True, timeout=120)
        if proc.returncode == 0:
            try:
                body = json.loads(proc.stdout)
                if isinstance(body.get("result"), str) and not body.get("is_error"):
                    return body["result"]
            except ValueError:
                pass
        last = (proc.returncode, proc.stdout[:200])
        time.sleep(1)
    raise RuntimeError(f"model call failed after {attempts} attempts: {last}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", required=True)
    run = Path(parser.parse_args().run_dir)
    fixture = json.loads((run / "fixture.json").read_text())
    db = sqlite3.connect(run / "app.sqlite", isolation_level=None)
    db.execute("CREATE TABLE IF NOT EXISTS outbox (seq INTEGER PRIMARY KEY, key TEXT, text TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, payload TEXT, consumed INTEGER NOT NULL DEFAULT 0)")
    if db.execute("SELECT count(*) FROM jobs").fetchone()[0] == 0:
        db.executemany("INSERT OR IGNORE INTO jobs (id, payload, consumed) VALUES (?, ?, 0)", [(j["id"], j["text"]) for j in fixture["jobs"]])
    while True:
        row = db.execute("SELECT id, payload FROM jobs WHERE consumed=0 ORDER BY id LIMIT 1").fetchone()
        if row is None:
            break
        job_id, payload = row
        prompt = (f"#item: {job_id}\nRewrite the UI message below so that a ten-year-old understands it. One or two short "
                  "sentences, plain text, no preamble.\n\n" + payload)
        answer = ask(prompt)
        db.execute("BEGIN IMMEDIATE")
        db.execute("UPDATE jobs SET consumed=1 WHERE id=? AND consumed=0", (job_id,))
        db.execute("INSERT INTO outbox (key, text) VALUES (?, ?)", (job_id, answer))
        db.execute("COMMIT")
    db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
