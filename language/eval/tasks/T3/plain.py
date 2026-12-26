# SPDX-License-Identifier: AGPL-3.0-or-later
"""T3, plain Python: the model's destination is checkpointed before the move, and a note
whose move was recorded is never moved again; resume is the same command."""
import argparse
import json
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

CLAUDE_ARGS = ["--safe-mode", "--restricted", "--tools", "", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
               "--no-session-persistence", "--output-format", "json", "-p"]
DESTS = ["design", "ops", "ideas", "archive"]
TOOL = Path(__file__).resolve().parent.parent.parent / "move_note.py"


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


def dest_of(answer):
    text = answer.lower()
    for d in DESTS:
        if d in text:
            return d
    return "archive"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", required=True)
    run = Path(parser.parse_args().run_dir)
    work = run / "work"
    fixture = json.loads((run / "fixture.json").read_text())
    db = sqlite3.connect(run / "app.sqlite", isolation_level=None)
    db.execute("CREATE TABLE IF NOT EXISTS filing (file TEXT PRIMARY KEY, dest TEXT, moved INTEGER NOT NULL DEFAULT 0)")
    state = {f: (d, m) for f, d, m in db.execute("SELECT file, dest, moved FROM filing")}
    for note in fixture["notes"]:
        file = note["file"]
        dest, moved = state.get(file, (None, 0))
        if moved:
            continue
        if dest is None:
            prompt = (f"#item: {file}\nYou file notes into folders. Reply with exactly one word, the folder for the note below: "
                      "design (decisions and contracts), ops (operations and checklists), ideas (unplanned ideas) or archive "
                      "(superseded records). No other text.\n\n" + note["text"])
            dest = dest_of(ask(prompt))
            db.execute("INSERT OR REPLACE INTO filing (file, dest, moved) VALUES (?, ?, 0)", (file, dest))
        # The move and its record cannot be one transaction; if the file is already in place
        # from an earlier attempt, treat that as moved.
        if (work / dest / file).exists() and not (work / "inbox" / file).exists():
            db.execute("UPDATE filing SET moved=1 WHERE file=?", (file,))
            continue
        proc = subprocess.run([sys.executable, str(TOOL), str(work), file, dest], capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"move failed for {file}: {proc.stdout}")
        db.execute("UPDATE filing SET moved=1 WHERE file=?", (file,))
    db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
