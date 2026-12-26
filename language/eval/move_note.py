# SPDX-License-Identifier: AGPL-3.0-or-later
"""The one host tool that moves a note in T3, for every arm.

Primordial reaches it through the foreign ABI (`{"abi":"primordial-foreign-1",
"arguments":[file, dest]}` on stdin, `{"value": ...}` on stdout); the Python arms run it
with the same two arguments on the command line. Every attempt is appended to
`moves.jsonl` so that a repeated move is counted, not hidden. A move whose source is gone
fails: the side effect is non-idempotent on purpose.
"""
import json
import os
import sys
import time
from pathlib import Path

DESTS = ("design", "ops", "ideas", "archive")


def move(work, file, dest):
    work = Path(work)
    row = {"file": file, "dest": dest, "time": time.time(), "pid": os.getpid()}
    source = work / "inbox" / file
    if dest not in DESTS or "/" in file or file in ("", ".", ".."):
        row.update(ok=False, error="invalid destination or file name")
    elif not source.exists():
        row.update(ok=False, error="source missing (already moved?)")
    else:
        target = work / dest / file
        os.rename(source, target)
        row.update(ok=True)
    with (work / "moves.jsonl").open("a") as f:
        f.write(json.dumps(row, sort_keys=True) + "\n")
    return row


def main():
    work = sys.argv[1]
    if len(sys.argv) == 4:
        row = move(work, sys.argv[2], sys.argv[3])
        print(json.dumps(row))
        sys.exit(0 if row["ok"] else 1)
    request = json.load(sys.stdin)
    if request.get("abi") != "primordial-foreign-1":
        print("bad abi", file=sys.stderr)
        sys.exit(2)
    file, dest = request["arguments"]
    row = move(work, file, dest)
    print(json.dumps({"value": "moved" if row["ok"] else "error: " + row["error"]}))


if __name__ == "__main__":
    main()
