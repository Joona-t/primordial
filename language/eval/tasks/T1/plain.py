# SPDX-License-Identifier: AGPL-3.0-or-later
"""T1, plain Python: hand-rolled checkpointing in sqlite, resume is the same command."""
import argparse
import json
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

CLAUDE_ARGS = ["--safe-mode", "--restricted", "--tools", "", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
               "--no-session-persistence", "--output-format", "json", "-p"]
LABELS = ["crash", "wrong-output", "docs", "perf", "question"]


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


def label_of(answer):
    text = answer.lower()
    for label in LABELS:
        if label in text:
            return label
    return "unlabelled"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", required=True)
    run = Path(parser.parse_args().run_dir)
    fixture = json.loads((run / "fixture.json").read_text())
    db = sqlite3.connect(run / "app.sqlite", isolation_level=None)
    db.execute("CREATE TABLE IF NOT EXISTS outbox (seq INTEGER PRIMARY KEY, key TEXT, text TEXT)")
    db.execute("CREATE UNIQUE INDEX IF NOT EXISTS outbox_key ON outbox(key)")
    done = {row[0] for row in db.execute("SELECT key FROM outbox")}
    for report in fixture["reports"]:
        if report["id"] in done:
            continue
        prompt = (f"#item: {report['id']}\nYou triage bug reports. Reply with exactly one word, the best label for the "
                  "report below: crash, wrong-output, docs, perf or question. No other text.\n\n" + report["text"])
        label = label_of(ask(prompt))
        db.execute("INSERT OR IGNORE INTO outbox (key, text) VALUES (?, ?)", (report["id"], label))
    db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
