# SPDX-License-Identifier: AGPL-3.0-or-later
"""T6, plain Python: six concurrent model calls with per-note sqlite checkpoints, then the merge."""
import argparse
import json
import sqlite3
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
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
    db = sqlite3.connect(run / "app.sqlite", isolation_level=None, check_same_thread=False)
    lock = threading.Lock()
    db.execute("CREATE TABLE IF NOT EXISTS outbox (seq INTEGER PRIMARY KEY, key TEXT, text TEXT)")
    db.execute("CREATE UNIQUE INDEX IF NOT EXISTS outbox_key ON outbox(key)")
    done = {k: t for k, t in db.execute("SELECT key, text FROM outbox")}
    if "merged" in done:
        return 0

    def summarise(doc):
        if doc["id"] in done:
            return done[doc["id"]]
        text = ask(f"#item: {doc['id']}\nSummarise the design note below in one sentence. Plain text, no preamble.\n\n" + doc["text"])
        with lock:
            db.execute("INSERT OR IGNORE INTO outbox (key, text) VALUES (?, ?)", (doc["id"], text))
        return text

    with ThreadPoolExecutor(max_workers=6) as pool:
        summaries = list(pool.map(summarise, fixture["docs"]))
    merged = ask("#item: merged\nMerge the sentences below into one short paragraph. Plain text, no preamble.\n\n" + "\n".join(summaries))
    db.execute("INSERT OR IGNORE INTO outbox (key, text) VALUES ('merged', ?)", (merged,))
    db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
