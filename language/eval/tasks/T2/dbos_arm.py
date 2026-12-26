# SPDX-License-Identifier: AGPL-3.0-or-later
"""T2 on DBOS 3.4 (SQLite system database): a retrying step per chunk and for the merge, one
datasource transaction for the notes row."""
import argparse
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import sqlalchemy as sa
from dbos import DBOS, SetWorkflowID, SQLAlchemyDatasource

CLAUDE_ARGS = ["--safe-mode", "--restricted", "--tools", "", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
               "--no-session-persistence", "--output-format", "json", "-p"]
WORKFLOW_ID = "t2-run"

parser = argparse.ArgumentParser()
parser.add_argument("--run-dir", required=True)
RUN = Path(parser.parse_args().run_dir)
APP_DB = RUN / "app.sqlite"
with sqlite3.connect(APP_DB) as db:
    db.execute("CREATE TABLE IF NOT EXISTS outbox (seq INTEGER PRIMARY KEY, key TEXT, text TEXT)")
DBOS(config={"name": "eval-t2", "system_database_url": f"sqlite:///{RUN / 'dbos.sqlite'}", "run_admin_server": False})
ds = SQLAlchemyDatasource.create(f"sqlite:///{APP_DB}")


@DBOS.step(retries_allowed=True, max_attempts=3, interval_seconds=1)
def ask(prompt):
    proc = subprocess.run(["claude"] + CLAUDE_ARGS, input=prompt, capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        raise RuntimeError(f"claude exited {proc.returncode}")
    body = json.loads(proc.stdout)
    if not isinstance(body.get("result"), str) or body.get("is_error"):
        raise RuntimeError("claude returned no result")
    return body["result"]


@ds.transaction()
def record(text):
    ds.sql_session().execute(sa.text("INSERT INTO outbox (key, text) VALUES ('notes', :t)"), {"t": text})


@DBOS.workflow()
def release_notes(fixture):
    subjects, size = fixture["subjects"], fixture["chunk_size"]
    drafts = []
    for n in range(1, (len(subjects) + size - 1) // size + 1):
        part = subjects[(n - 1) * size:n * size]
        drafts.append(ask(f"#item: chunk-{n}\nYou write release notes. Summarise the commit subjects below as three to five short "
                          "bullet points for users. Plain text, no preamble.\n\n" + "\n".join(part)))
    notes = ask("#item: notes\nMerge the three release-note drafts below into one set of notes: drop duplicates, keep the "
                "order newest first, plain text bullets, no preamble.\n\n" + "\n\n---\n\n".join(drafts))
    record(notes)
    return len(drafts)


def main():
    fixture = json.loads((RUN / "fixture.json").read_text())
    DBOS.launch()
    try:
        try:
            handle = DBOS.retrieve_workflow(WORKFLOW_ID)
        except Exception:
            with SetWorkflowID(WORKFLOW_ID):
                handle = DBOS.start_workflow(release_notes, fixture)
        handle.get_result()
    finally:
        DBOS.destroy()
    return 0


if __name__ == "__main__":
    sys.exit(main())
