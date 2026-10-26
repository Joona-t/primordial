"""Run from the repository root with PYTHONPATH=language python3 -m primordial."""

import argparse
import json
from pathlib import Path
import sqlite3
import sys

from . import VERSION
from .frontend import Diagnostic, MAX_SOURCE_BYTES, check
from .bytecode import MAX_IR_BYTES, lower, verify
from .runtime import execute, inspect_store


def read_source(path):
    with open(path, "rb") as source:
        raw = source.read(MAX_SOURCE_BYTES + 1)
    if len(raw) > MAX_SOURCE_BYTES:
        raise Diagnostic("E_LIMIT", "Source exceeds 1 MiB")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise Diagnostic("E_ENCODING", "Source must be valid UTF-8") from exc


def main(argv=None):
    parser = argparse.ArgumentParser(description="Primordial Core — experimental agent workflow language")
    parser.add_argument("--version", action="version", version=VERSION)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "run", "inspect", "compile", "verify"):
        command = commands.add_parser(name)
        command.add_argument("--json", action="store_true", help="Emit machine-readable output")
        if name != "inspect":
            command.add_argument("file", type=Path)
        if name in {"run", "inspect"}:
            command.add_argument("--store", required=True, type=Path)
            command.add_argument("--run-id", required=True)
        if name == "run":
            command.add_argument("--allow", default="", help="Comma-separated host grants; defaults to none")
            command.add_argument("--stop-after", type=int)
        if name == "compile":
            command.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "inspect":
            result = inspect_store(args.store, args.run_id)
        elif args.command == "verify":
            with args.file.open("rb") as file:
                result = verify(file.read(MAX_IR_BYTES + 1))
        else:
            source = read_source(args.file)
            if args.command in {"check", "compile"}:
                program = check(source)
                result = {"status": "checked", "task": program.name, "version": VERSION,
                          "effects": sorted(program.effects), "steps": len(program.steps),
                          "source_hash": program.source_hash}
                if args.command == "compile":
                    binary = lower(program)
                    # Exclusive creation avoids silently overwriting source/evidence.
                    with args.output.open("xb") as file:
                        file.write(binary)
                    result.update(status="compiled", output=str(args.output), ir_bytes=len(binary))
            else:
                grants = [x.strip() for x in args.allow.split(",") if x.strip()]
                result = execute(source, args.store, args.run_id, grants, stop_after=args.stop_after)
        print(json.dumps(result, indent=None if args.json else 2, ensure_ascii=True))
        return 0
    except (Diagnostic, OSError, sqlite3.Error) as exc:
        if not isinstance(exc, Diagnostic):
            exc = Diagnostic("E_HOST_IO", str(exc))
        if args.json:
            print(json.dumps({"status": "error", "diagnostic": exc.as_dict()}))
        else:
            print(f"{exc.code} at {exc.line}:{exc.column}: {exc.message}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
