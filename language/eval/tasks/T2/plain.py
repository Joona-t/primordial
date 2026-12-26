# SPDX-License-Identifier: AGPL-3.0-or-later
"""T2, plain Python: each chunk summary is checkpointed in sqlite; resume is the same command."""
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
    subjects, size = fixture["subjects"], fixture["chunk_size"]
    db = sqlite3.connect(run / "app.sqlite", isolation_level=None)
    db.execute("CREATE TABLE IF NOT EXISTS outbox (seq INTEGER PRIMARY KEY, key TEXT, text TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS chunks (n INTEGER PRIMARY KEY, text TEXT)")
    if db.execute("SELECT count(*) FROM outbox WHERE key='notes'").fetchone()[0]:
        return 0
    chunks = dict(db.execute("SELECT n, text FROM chunks"))
    for n in range(1, (len(subjects) + size - 1) // size + 1):
        if n in chunks:
            continue
        part = subjects[(n - 1) * size:n * size]
        prompt = (f"#item: chunk-{n}\nYou write release notes. Summarise the commit subjects below as three to five short "
                  "bullet points for users. Plain text, no preamble.\n\n" + "\n".join(part))
        chunks[n] = ask(prompt)
        db.execute("INSERT OR IGNORE INTO chunks (n, text) VALUES (?, ?)", (n, chunks[n]))
    drafts = "\n\n---\n\n".join(chunks[n] for n in sorted(chunks))
    notes = ask("#item: notes\nMerge the three release-note drafts below into one set of notes: drop duplicates, keep the "
                "order newest first, plain text bullets, no preamble.\n\n" + drafts)
    db.execute("INSERT INTO outbox (key, text) SELECT 'notes', ? WHERE NOT EXISTS (SELECT 1 FROM outbox WHERE key='notes')", (notes,))
    db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
