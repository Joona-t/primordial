# SPDX-License-Identifier: AGPL-3.0-or-later
"""T4 on DBOS 3.4 (SQLite system database): the queue lives in the app database; taking a
job, asking the model and recording the result are a transaction, a retrying step and a
transaction, all inside one workflow that loops until the queue is empty."""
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
WORKFLOW_ID = "t4-run"

parser = argparse.ArgumentParser()
parser.add_argument("--run-dir", required=True)
RUN = Path(parser.parse_args().run_dir)
APP_DB = RUN / "app.sqlite"
with sqlite3.connect(APP_DB) as db:
    db.execute("CREATE TABLE IF NOT EXISTS outbox (seq INTEGER PRIMARY KEY, key TEXT, text TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, payload TEXT, consumed INTEGER NOT NULL DEFAULT 0)")
DBOS(config={"name": "eval-t4", "system_database_url": f"sqlite:///{RUN / 'dbos.sqlite'}", "run_admin_server": False})
ds = SQLAlchemyDatasource.create(f"sqlite:///{APP_DB}")


@ds.transaction()
def seed(jobs):
    session = ds.sql_session()
    if session.execute(sa.text("SELECT count(*) FROM jobs")).scalar() == 0:
        for job in jobs:
            session.execute(sa.text("INSERT OR IGNORE INTO jobs (id, payload, consumed) VALUES (:i, :p, 0)"), {"i": job["id"], "p": job["text"]})


@ds.transaction()
def next_job():
    row = ds.sql_session().execute(sa.text("SELECT id, payload FROM jobs WHERE consumed=0 ORDER BY id LIMIT 1")).first()
    return None if row is None else {"id": row[0], "payload": row[1]}


@DBOS.step(retries_allowed=True, max_attempts=3, interval_seconds=1)
def ask(job):
    prompt = (f"#item: {job['id']}\nRewrite the UI message below so that a ten-year-old understands it. One or two short "
              "sentences, plain text, no preamble.\n\n" + job["payload"])
    proc = subprocess.run(["claude"] + CLAUDE_ARGS, input=prompt, capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        raise RuntimeError(f"claude exited {proc.returncode}")
    body = json.loads(proc.stdout)
    if not isinstance(body.get("result"), str) or body.get("is_error"):
        raise RuntimeError("claude returned no result")
    return body["result"]


@ds.transaction()
def finish(job_id, answer):
    session = ds.sql_session()
    session.execute(sa.text("UPDATE jobs SET consumed=1 WHERE id=:i AND consumed=0"), {"i": job_id})
    session.execute(sa.text("INSERT INTO outbox (key, text) VALUES (:i, :t)"), {"i": job_id, "t": answer})


@DBOS.workflow()
def work(fixture):
    seed(fixture["jobs"])
    done = 0
    while True:
        job = next_job()
        if job is None:
            return done
        finish(job["id"], ask(job))
        done += 1


def main():
    fixture = json.loads((RUN / "fixture.json").read_text())
    DBOS.launch()
    try:
        try:
            handle = DBOS.retrieve_workflow(WORKFLOW_ID)
        except Exception:
            with SetWorkflowID(WORKFLOW_ID):
                handle = DBOS.start_workflow(work, fixture)
        handle.get_result()
    finally:
        DBOS.destroy()
    return 0


if __name__ == "__main__":
    sys.exit(main())
