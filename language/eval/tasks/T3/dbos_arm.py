# SPDX-License-Identifier: AGPL-3.0-or-later
"""T3 on DBOS 3.4 (SQLite system database): a retrying step asks the model, a non-retrying
step performs the move through the shared host tool. A step's result is checkpointed after
it returns, so a kill between the move and its checkpoint would replay the move."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from dbos import DBOS, SetWorkflowID

CLAUDE_ARGS = ["--safe-mode", "--restricted", "--tools", "", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
               "--no-session-persistence", "--output-format", "json", "-p"]
DESTS = ["design", "ops", "ideas", "archive"]
TOOL = Path(__file__).resolve().parent.parent.parent / "move_note.py"
WORKFLOW_ID = "t3-run"

parser = argparse.ArgumentParser()
parser.add_argument("--run-dir", required=True)
RUN = Path(parser.parse_args().run_dir)
WORK = RUN / "work"
DBOS(config={"name": "eval-t3", "system_database_url": f"sqlite:///{RUN / 'dbos.sqlite'}", "run_admin_server": False})


def dest_of(answer):
    text = answer.lower()
    for d in DESTS:
        if d in text:
            return d
    return "archive"


@DBOS.step(retries_allowed=True, max_attempts=3, interval_seconds=1)
def choose(note):
    prompt = (f"#item: {note['file']}\nYou file notes into folders. Reply with exactly one word, the folder for the note below: "
              "design (decisions and contracts), ops (operations and checklists), ideas (unplanned ideas) or archive "
              "(superseded records). No other text.\n\n" + note["text"])
    proc = subprocess.run(["claude"] + CLAUDE_ARGS, input=prompt, capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        raise RuntimeError(f"claude exited {proc.returncode}")
    body = json.loads(proc.stdout)
    if not isinstance(body.get("result"), str) or body.get("is_error"):
        raise RuntimeError("claude returned no result")
    return dest_of(body["result"])


@DBOS.step()
def move(file, dest):
    proc = subprocess.run([sys.executable, str(TOOL), str(WORK), file, dest], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"move failed for {file}: {proc.stdout}")
    return dest


@DBOS.workflow()
def file_notes(fixture):
    for note in fixture["notes"]:
        move(note["file"], choose(note))
    return len(fixture["notes"])


def main():
    fixture = json.loads((RUN / "fixture.json").read_text())
    DBOS.launch()
    try:
        try:
            handle = DBOS.retrieve_workflow(WORKFLOW_ID)
        except Exception:
            with SetWorkflowID(WORKFLOW_ID):
                handle = DBOS.start_workflow(file_notes, fixture)
        handle.get_result()
    finally:
        DBOS.destroy()
    return 0


if __name__ == "__main__":
    sys.exit(main())
