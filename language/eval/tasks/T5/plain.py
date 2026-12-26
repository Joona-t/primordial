# SPDX-License-Identifier: AGPL-3.0-or-later
"""T5, plain Python: the decrement and the 'line applied' record are one sqlite transaction
with a compare-and-swap on the version; resume is the same command."""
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


def amount_of(answer):
    try:
        return int(answer.strip().split()[0].rstrip("."))
    except (ValueError, IndexError):
        return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", required=True)
    run = Path(parser.parse_args().run_dir)
    fixture = json.loads((run / "fixture.json").read_text())
    db = sqlite3.connect(run / "app.sqlite", isolation_level=None)
    db.execute("CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY, value TEXT, version INTEGER)")
    db.execute("CREATE TABLE IF NOT EXISTS applied (item TEXT PRIMARY KEY, amount INTEGER)")
    db.execute("INSERT OR IGNORE INTO state (key, value, version) VALUES ('budget', ?, 1)", (str(fixture["start_cents"]),))
    done = {row[0] for row in db.execute("SELECT item FROM applied")}
    for line in fixture["lines"]:
        if line["id"] in done:
            continue
        prompt = (f"#item: {line['id']}\nYou keep a budget. Reply with the total amount of the expense line below in integer "
                  "cents, digits only, with a leading minus for a refund. No other text.\n\n" + line["text"])
        amount = amount_of(ask(prompt))
        value, version = db.execute("SELECT value, version FROM state WHERE key='budget'").fetchone()
        db.execute("BEGIN IMMEDIATE")
        changed = db.execute("UPDATE state SET value=?, version=version+1 WHERE key='budget' AND version=?",
                             (str(int(value) - amount), version)).rowcount
        if changed != 1:
            db.execute("ROLLBACK")
            raise RuntimeError("version conflict on budget")
        db.execute("INSERT INTO applied (item, amount) VALUES (?, ?)", (line["id"], amount))
        db.execute("COMMIT")
    db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
