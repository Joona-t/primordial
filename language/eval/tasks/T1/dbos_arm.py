# SPDX-License-Identifier: AGPL-3.0-or-later
"""T1 on DBOS 3.4 (SQLite system database): one workflow, a retrying model step per report,
a datasource transaction per outbox row. Resume is the same command: launch recovers the
pending workflow and this process waits for its result."""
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
LABELS = ["crash", "wrong-output", "docs", "perf", "question"]
WORKFLOW_ID = "t1-run"

parser = argparse.ArgumentParser()
parser.add_argument("--run-dir", required=True)
RUN = Path(parser.parse_args().run_dir)
APP_DB = RUN / "app.sqlite"

with sqlite3.connect(APP_DB) as db:
    db.execute("CREATE TABLE IF NOT EXISTS outbox (seq INTEGER PRIMARY KEY, key TEXT, text TEXT)")

DBOS(config={"name": "eval-t1", "system_database_url": f"sqlite:///{RUN / 'dbos.sqlite'}", "run_admin_server": False})
ds = SQLAlchemyDatasource.create(f"sqlite:///{APP_DB}")


def label_of(answer):
    text = answer.lower()
    for label in LABELS:
        if label in text:
            return label
    return "unlabelled"


@DBOS.step(retries_allowed=True, max_attempts=3, interval_seconds=1)
def classify(report):
    prompt = (f"#item: {report['id']}\nYou triage bug reports. Reply with exactly one word, the best label for the "
              "report below: crash, wrong-output, docs, perf or question. No other text.\n\n" + report["text"])
    proc = subprocess.run(["claude"] + CLAUDE_ARGS, input=prompt, capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        raise RuntimeError(f"claude exited {proc.returncode}")
    body = json.loads(proc.stdout)
    if not isinstance(body.get("result"), str) or body.get("is_error"):
        raise RuntimeError("claude returned no result")
    return label_of(body["result"])


@ds.transaction()
def record(key, label):
    ds.sql_session().execute(sa.text("INSERT INTO outbox (key, text) VALUES (:k, :t)"), {"k": key, "t": label})


@DBOS.workflow()
def triage(fixture):
    for report in fixture["reports"]:
        record(report["id"], classify(report))
    return len(fixture["reports"])


def main():
    fixture = json.loads((RUN / "fixture.json").read_text())
    DBOS.launch()
    try:
        try:
            handle = DBOS.retrieve_workflow(WORKFLOW_ID)
        except Exception:
            with SetWorkflowID(WORKFLOW_ID):
                handle = DBOS.start_workflow(triage, fixture)
        handle.get_result()
    finally:
        DBOS.destroy()
    return 0


if __name__ == "__main__":
    sys.exit(main())
