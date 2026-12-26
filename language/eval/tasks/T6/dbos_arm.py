# SPDX-License-Identifier: AGPL-3.0-or-later
"""T6 on DBOS 3.4 (SQLite system database): six child workflows started concurrently from the
parent, each a retrying model step and a datasource transaction; then the merge."""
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
WORKFLOW_ID = "t6-run"

parser = argparse.ArgumentParser()
parser.add_argument("--run-dir", required=True)
RUN = Path(parser.parse_args().run_dir)
APP_DB = RUN / "app.sqlite"
with sqlite3.connect(APP_DB) as db:
    db.execute("CREATE TABLE IF NOT EXISTS outbox (seq INTEGER PRIMARY KEY, key TEXT, text TEXT)")
DBOS(config={"name": "eval-t6", "system_database_url": f"sqlite:///{RUN / 'dbos.sqlite'}", "run_admin_server": False})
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
def record(key, text):
    ds.sql_session().execute(sa.text("INSERT INTO outbox (key, text) VALUES (:k, :t)"), {"k": key, "t": text})


@DBOS.workflow()
def summarise(doc):
    text = ask(f"#item: {doc['id']}\nSummarise the design note below in one sentence. Plain text, no preamble.\n\n" + doc["text"])
    record(doc["id"], text)
    return text


@DBOS.workflow()
def fan_out(fixture):
    handles = []
    for doc in fixture["docs"]:
        with SetWorkflowID(f"{WORKFLOW_ID}-{doc['id']}"):
            handles.append(DBOS.start_workflow(summarise, doc))
    summaries = [h.get_result() for h in handles]
    merged = ask("#item: merged\nMerge the sentences below into one short paragraph. Plain text, no preamble.\n\n" + "\n".join(summaries))
    record("merged", merged)
    return len(summaries)


def main():
    fixture = json.loads((RUN / "fixture.json").read_text())
    DBOS.launch()
    try:
        try:
            handle = DBOS.retrieve_workflow(WORKFLOW_ID)
        except Exception:
            with SetWorkflowID(WORKFLOW_ID):
                handle = DBOS.start_workflow(fan_out, fixture)
        handle.get_result()
    finally:
        DBOS.destroy()
    return 0


if __name__ == "__main__":
    sys.exit(main())
