# SPDX-License-Identifier: AGPL-3.0-or-later
"""T5 on DBOS 3.4 (SQLite system database): a retrying model step per line, one datasource
transaction per decrement (checkpointed with the write)."""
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
WORKFLOW_ID = "t5-run"

parser = argparse.ArgumentParser()
parser.add_argument("--run-dir", required=True)
RUN = Path(parser.parse_args().run_dir)
APP_DB = RUN / "app.sqlite"
with sqlite3.connect(APP_DB) as db:
    db.execute("CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY, value TEXT, version INTEGER)")
DBOS(config={"name": "eval-t5", "system_database_url": f"sqlite:///{RUN / 'dbos.sqlite'}", "run_admin_server": False})
ds = SQLAlchemyDatasource.create(f"sqlite:///{APP_DB}")


def amount_of(answer):
    try:
        return int(answer.strip().split()[0].rstrip("."))
    except (ValueError, IndexError):
        return 0


@DBOS.step(retries_allowed=True, max_attempts=3, interval_seconds=1)
def ask(line):
    prompt = (f"#item: {line['id']}\nYou keep a budget. Reply with the total amount of the expense line below in integer "
              "cents, digits only, with a leading minus for a refund. No other text.\n\n" + line["text"])
    proc = subprocess.run(["claude"] + CLAUDE_ARGS, input=prompt, capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        raise RuntimeError(f"claude exited {proc.returncode}")
    body = json.loads(proc.stdout)
    if not isinstance(body.get("result"), str) or body.get("is_error"):
        raise RuntimeError("claude returned no result")
    return amount_of(body["result"])


@ds.transaction()
def seed(start):
    ds.sql_session().execute(sa.text("INSERT OR IGNORE INTO state (key, value, version) VALUES ('budget', :v, 1)"), {"v": str(start)})


@ds.transaction()
def decrement(amount):
    session = ds.sql_session()
    value, version = session.execute(sa.text("SELECT value, version FROM state WHERE key='budget'")).one()
    changed = session.execute(sa.text("UPDATE state SET value=:v, version=version+1 WHERE key='budget' AND version=:ver"),
                              {"v": str(int(value) - amount), "ver": version}).rowcount
    if changed != 1:
        raise RuntimeError("version conflict on budget")
    return version + 1


@DBOS.workflow()
def apply_lines(fixture):
    seed(fixture["start_cents"])
    for line in fixture["lines"]:
        decrement(ask(line))
    return len(fixture["lines"])


def main():
    fixture = json.loads((RUN / "fixture.json").read_text())
    DBOS.launch()
    try:
        try:
            handle = DBOS.retrieve_workflow(WORKFLOW_ID)
        except Exception:
            with SetWorkflowID(WORKFLOW_ID):
                handle = DBOS.start_workflow(apply_lines, fixture)
        handle.get_result()
    finally:
        DBOS.destroy()
    return 0


if __name__ == "__main__":
    sys.exit(main())
