# SPDX-License-Identifier: AGPL-3.0-or-later
"""Trusted host interpreter with transactional local effects and durable receipts."""

from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3

LEGACY_SEMANTICS = "0.1.0"
LEGACY_FORMAT = "primordial-core-1"
from .frontend import ABSENCE_STATES, ARTIFACT, EFFECTS, Diagnostic, check
from .bytecode import lower
from .general.checker import resolve_path

REF = re.compile(r"sha256:[0-9a-f]{64}\Z")
MAX_TEXT_BYTES = 1024 * 1024
SCHEMA_VERSION = 1
RUN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")


class UndecodableText(bytes):
    """A TEXT cell whose bytes are not UTF-8. sqlite3's default text factory refuses the whole
    row (OperationalError, surfaced as E_HOST_IO); inside tolerant_text the cell arrives as
    these bytes instead, so a declaration that is not even text is judged like any other
    foreign declaration (durable_policy_revalidation_r1 N5). repr matches the native engine."""


def _tolerant_text(raw):
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return UndecodableText(raw)


def declaration_repr(declared):
    """Render a store_meta declaration for a diagnostic, the same on every engine.

    Text is quoted like Python's repr (double quotes only when it holds ' and no "), with
    backslash, the quote, tab, newline and return escaped and the other C0 controls, DEL and
    the C1 controls as \\xhh; every other code point stands for itself. Python's own repr also
    escapes what its Unicode database calls non-printable, which differs between interpreters
    (3.11 carries Unicode 14, 3.15 Unicode 17) and cannot be matched by the native engine, so
    it is not the oracle (durable_policy_revalidation_r2 M1). Bytes (UndecodableText) and
    other non-text values keep repr, which native reproduces byte for byte.
    """
    if not isinstance(declared, str):
        return repr(declared)
    quote = '"' if "'" in declared and '"' not in declared else "'"
    out = [quote]
    for char in declared:
        if char == "\\":
            out.append("\\\\")
        elif char == quote:
            out.append("\\" + quote)
        elif char == "\t":
            out.append("\\t")
        elif char == "\n":
            out.append("\\n")
        elif char == "\r":
            out.append("\\r")
        elif ord(char) < 0x20 or 0x7F <= ord(char) <= 0x9F:
            out.append("\\x%02x" % ord(char))
        else:
            out.append(char)
    out.append(quote)
    return "".join(out)


@contextmanager
def tolerant_text(db):
    """Read store_meta/store_migrations TEXT cells without failing on non-UTF-8 bytes."""
    factory = db.text_factory
    db.text_factory = _tolerant_text
    try:
        yield
    finally:
        db.text_factory = factory


def check_declared_meta(db, format, semantics):
    """Refuse a store whose store_meta declaration names another engine.

    Runs after the user_version check and before any DDL, inside the caller's
    transaction, so a refusal rolls back with no page written. A store without a
    store_meta table (never migrated) or without the row passes unchanged.
    """
    present = db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='store_meta'").fetchone()
    if present is None:
        return
    with tolerant_text(db):
        for key, expected in (("format", format), ("semantics", semantics)):
            for row in db.execute("SELECT value FROM store_meta WHERE key=?", (key,)):
                declared = row[0]
                if not isinstance(declared, str) or declared != expected:
                    raise Diagnostic("E_STORE_SEMANTICS", "Store declares " + key + " " + declaration_repr(declared)
                                     + "; this engine is " + expected + ". Nothing was changed")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def validate_text(text):
    if not isinstance(text, str):
        raise Diagnostic("E_ADAPTER_RESULT", "Expected text from host adapter")
    try:
        if len(text.encode("utf-8")) > MAX_TEXT_BYTES:
            raise Diagnostic("E_LIMIT", "Text exceeds 1 MiB")
    except UnicodeEncodeError as exc:
        raise Diagnostic("E_ENCODING", "Text must be valid UTF-8") from exc


class Store:
    def __init__(self, path):
        # Only the trusted host chooses this path. Never read a path from DSL data.
        path = Path(path)
        fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
        os.close(fd)
        self.db = sqlite3.connect(path, isolation_level=None, timeout=10)
        self.db.row_factory = sqlite3.Row
        try:
            self.db.execute("PRAGMA foreign_keys=ON")
            self.db.execute("PRAGMA synchronous=FULL")
            with self.transaction():
                version = self.db.execute("PRAGMA user_version").fetchone()[0]
                tables = self.db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
                if version != SCHEMA_VERSION and (version != 0 or tables):
                    raise Diagnostic("E_STORE_SCHEMA", "Store schema is not Primordial Core v1")
                check_declared_meta(self.db, LEGACY_FORMAT, LEGACY_SEMANTICS)
                for ddl in (
                    "CREATE TABLE IF NOT EXISTS artifacts (id TEXT PRIMARY KEY, body TEXT NOT NULL)",
                    "CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, source_hash TEXT NOT NULL, "
                    "version TEXT NOT NULL, adapter TEXT NOT NULL)",
                    "CREATE TABLE IF NOT EXISTS steps (run TEXT NOT NULL REFERENCES runs(id), "
                    "step INTEGER NOT NULL, result TEXT NOT NULL, PRIMARY KEY(run, step))",
                    "CREATE TABLE IF NOT EXISTS effects (run TEXT NOT NULL REFERENCES runs(id), "
                    "step INTEGER NOT NULL, state TEXT NOT NULL CHECK(state IN ('pending','complete')), "
                    "PRIMARY KEY(run, step))",
                    "CREATE TABLE IF NOT EXISTS outbox (run TEXT NOT NULL REFERENCES runs(id), "
                    "step INTEGER NOT NULL, artifact TEXT NOT NULL REFERENCES artifacts(id), "
                    "text TEXT NOT NULL, PRIMARY KEY(run, step))",
                ):
                    self.db.execute(ddl)
                self.db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
        except BaseException:
            self.db.close()
            raise

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def close(self):
        self.db.close()

    def load(self, ref):
        """Verify the full DAG iteratively, including hashes of every ancestor."""
        visiting, verified, root = set(), set(), None
        stack = [(ref, False)]
        while stack:
            current, leaving = stack.pop()
            if not isinstance(current, str) or REF.fullmatch(current) is None:
                raise Diagnostic("E_REFERENCE", "Malformed artifact reference")
            if leaving:
                visiting.remove(current)
                verified.add(current)
                continue
            if current in verified:
                continue
            if current in visiting:
                raise Diagnostic("E_PROVENANCE_CYCLE", "Source graph contains a cycle")
            if len(verified) + len(visiting) >= 10000:
                raise Diagnostic("E_LIMIT", "Source closure exceeds 10,000 artifacts")
            row = self.db.execute("SELECT body FROM artifacts WHERE id=?", (current,)).fetchone()
            if row is None:
                raise Diagnostic("E_SOURCE_MISSING", f"Artifact unavailable: {current}")
            try:
                body = json.loads(row["body"])
            except (ValueError, TypeError) as exc:
                raise Diagnostic("E_INTEGRITY", f"Invalid stored JSON: {current}") from exc
            if (not isinstance(body, dict) or set(body) != {"text", "sources"}
                    or not isinstance(body["text"], str) or not isinstance(body["sources"], list)
                    or not all(isinstance(x, str) for x in body["sources"])):
                raise Diagnostic("E_INTEGRITY", f"Invalid artifact envelope: {current}")
            if "sha256:" + digest(canonical(body)) != current:
                raise Diagnostic("E_INTEGRITY", f"Artifact hash mismatch: {current}")
            if root is None:
                root = body
            visiting.add(current)
            stack.append((current, True))
            for source in reversed(body["sources"]):
                stack.append((source, False))
        return root

    def put(self, text, sources=()):
        validate_text(text)
        for source in sources:
            self.load(source)
        body = canonical({"text": text, "sources": list(sources)})
        ref = "sha256:" + digest(body)
        self.db.execute("INSERT OR IGNORE INTO artifacts VALUES (?,?)", (ref, body))
        # A preexisting damaged row must not become implicitly trusted by deduplication.
        self.load(ref)
        return ref


class ExtractiveStub:
    """Deterministic offline simulation; no language model or network is invoked."""
    identity = "extractive-stub-v1"

    def derive(self, text):
        return text[:240]


def value(kind, data):
    return {"type": kind, "data": data}


def execute(source, path, run_id, grants, *, stop_after=None, adapter=None):
    program = check(source)
    lower(program)  # Recheck operand types/lifetimes/effects at the IR boundary.
    grants = frozenset(grants)
    if grants - EFFECTS:
        raise Diagnostic("E_GRANT_UNKNOWN", "Unknown host grants: " + ", ".join(sorted(grants - EFFECTS)))
    missing = program.effects - grants
    if missing:
        raise Diagnostic("E_PERMISSION", "Host has not granted: " + ", ".join(sorted(missing)))
    if not isinstance(run_id, str) or not RUN_ID.fullmatch(run_id):
        raise Diagnostic("E_RUN_ID", "Use a run ID of 1–128 ASCII letters, digits, dots, _ or -")
    if stop_after is not None and (type(stop_after) is not int or stop_after < 1):
        raise Diagnostic("E_LIMIT", "stop-after must be a positive integer")
    adapter = adapter if adapter is not None else ExtractiveStub()
    if not isinstance(adapter.identity, str) or not adapter.identity:
        raise Diagnostic("E_ADAPTER", "Host adapter must have a stable nonempty identity")
    store = Store(path)
    try:
        with store.transaction():
            existing = store.db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
            identity = (program.source_hash, LEGACY_SEMANTICS, adapter.identity)
            if existing:
                if (existing["source_hash"], existing["version"], existing["adapter"]) != identity:
                    raise Diagnostic("E_RUN_MISMATCH", "Run belongs to different source, language, or adapter")
            else:
                store.db.execute("INSERT INTO runs VALUES (?,?,?,?)", (run_id, *identity))
        return _interpret(program, store, run_id, adapter, stop_after)
    finally:
        store.close()


def _interpret(program, store, run_id, adapter, stop_after):
    bindings = {}
    for index, step in enumerate(program.steps):
        if stop_after is not None and index >= stop_after:
            return _status("paused", run_id, index, len(program.steps))
        args = [arg.value if arg.literal else bindings[arg.value]["data"] for arg in step.args]
        try:
            result, replayed = _step(store, run_id, index, step, args, adapter)
        except Diagnostic as exc:
            if not exc.line:
                exc.line, exc.column = step.token.line, step.token.column
            raise
        if step.op == "compact":
            del bindings[step.args[0].value]
        if step.name:
            bindings[step.name] = result
        if step.op == "return":
            return _status("complete", run_id, index + 1, len(program.steps), result)
        if step.op == "checkpoint" and not replayed:
            return _status("paused", run_id, index + 1, len(program.steps))
    raise Diagnostic("E_INTERNAL", "Checked task did not return")


def _status(status, run_id, completed, total, result=None):
    return {"status": status, "run_id": run_id, "completed_steps": completed,
            "total_steps": total, "result": result}


def _step(store, run_id, index, step, args, adapter):
    # Begin before reading the journal, so concurrent runners cannot execute the
    # same uncommitted local step. Model calls intentionally release this lock.
    with store.transaction():
        saved = store.db.execute("SELECT result FROM steps WHERE run=? AND step=?", (run_id, index)).fetchone()
        if saved:
            return _read_receipt(saved["result"], step, run_id), True
        if step.op == "derive":
            intent = store.db.execute("SELECT state FROM effects WHERE run=? AND step=?", (run_id, index)).fetchone()
            if intent:
                raise Diagnostic("E_EFFECT_UNCERTAIN", "Model call has no durable receipt; reconciliation required")
            source = store.load(args[0])
            store.db.execute("INSERT INTO effects VALUES (?,?,'pending')", (run_id, index))
        else:
            result = _local_step(store, run_id, index, step, args)
            _save_step(store, run_id, index, result)
            return result, False

    # The intent is durable BEFORE the adapter is invoked. On any interruption,
    # including KeyboardInterrupt or process death, it remains pending.
    try:
        text = adapter.derive(source["text"])
        validate_text(text)
    except Exception as exc:
        raise Diagnostic("E_EFFECT_UNCERTAIN", "Model call did not yield a durable valid receipt; reconciliation required") from exc
    with store.transaction():
        ref = store.put(text, [args[0]])
        result = value(ARTIFACT, ref)
        _save_step(store, run_id, index, result)
        store.db.execute("UPDATE effects SET state='complete' WHERE run=? AND step=?", (run_id, index))
    return result, False


def _save_step(store, run_id, index, result):
    store.db.execute("INSERT INTO steps VALUES (?,?,?)", (run_id, index, canonical(result)))


def _read_receipt(encoded, step, run_id):
    try:
        result = json.loads(encoded)
    except (ValueError, TypeError) as exc:
        raise Diagnostic("E_JOURNAL", "Malformed step receipt JSON") from exc
    if (not isinstance(result, dict) or set(result) != {"type", "data"}
            or result["type"] != step.result_type):
        raise Diagnostic("E_JOURNAL", "Step receipt has the wrong type or envelope")
    data, kind = result["data"], step.result_type
    is_ref = lambda x: isinstance(x, str) and REF.fullmatch(x) is not None
    valid = False
    if kind in {ARTIFACT, "Recovery<Text>"}:
        valid = is_ref(data)
    elif kind == "Unit":
        valid = data is None
    elif kind == "Knowledge<Text>":
        valid = (isinstance(data, dict) and set(data) == {"state", "reason"}
                 and isinstance(data["state"], str) and data["state"] in ABSENCE_STATES
                 and isinstance(data["reason"], str) and bool(data["reason"].strip()))
    elif kind == "Receipt":
        valid = (isinstance(data, dict) and set(data) == {"destination", "run_id", "step", "artifact"}
                 and data["destination"] == "local-outbox" and data["run_id"] == run_id
                 and type(data["step"]) is int and data["step"] >= 0 and is_ref(data["artifact"]))
    elif kind == "Outcome<Artifact<Text>>" and isinstance(data, dict):
        if data.get("ok") is True:
            valid = set(data) == {"ok", "ref"} and is_ref(data["ref"])
        elif data.get("ok") is False:
            failure = data.get("error")
            valid = (set(data) == {"ok", "error"} and isinstance(failure, dict)
                     and set(failure) == {"code", "message", "line", "column"}
                     and all(isinstance(failure[key], str) for key in ("code", "message"))
                     and all(type(failure[key]) is int for key in ("line", "column")))
    if not valid:
        raise Diagnostic("E_JOURNAL", "Step receipt has an invalid payload")
    return result


def _local_step(store, run_id, index, step, args):
    if step.op == "remember":
        data = store.put(args[0])
    elif step.op == "compact":
        store.load(args[0])
        data = args[0]
    elif step.op == "recover":
        try:
            store.load(args[0])
            data = {"ok": True, "ref": args[0]}
        except Diagnostic as exc:
            if step.required:
                raise
            data = {"ok": False, "error": exc.as_dict()}
        if step.required:
            data = data["ref"]
    elif step.op == "publish":
        body = store.load(args[0])
        store.db.execute("INSERT INTO outbox VALUES (?,?,?,?)", (run_id, index, args[0], body["text"]))
        data = {"destination": "local-outbox", "run_id": run_id,
                "step": index, "artifact": args[0]}
    elif step.op == "absent":
        data = {"state": args[0], "reason": args[1]}
    elif step.op == "checkpoint":
        data = None
    elif step.op == "return":
        data = args[0]
        if step.result_type in {ARTIFACT, "Recovery<Text>"}:
            store.load(data)
    else:
        raise Diagnostic("E_INTERNAL", "Unknown checked operation")
    return value(step.result_type, data)


def inspect_store(path, run_id):
    # URI mode=ro prevents creation and mutation. Path.as_uri escapes ?/# safely. resolve_path: a symlink
    # loop is OSError on every supported Python (the CLI maps it to E_HOST_IO), not a RuntimeError traceback.
    uri = resolve_path(path).as_uri() + "?mode=ro"
    db = sqlite3.connect(uri, uri=True)
    db.row_factory = sqlite3.Row
    try:
        db.execute("BEGIN")
        if db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
            raise Diagnostic("E_STORE_SCHEMA", "Store schema is not Primordial Core v1")
        check_declared_meta(db, LEGACY_FORMAT, LEGACY_SEMANTICS)
        run = db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
        if run is None:
            raise Diagnostic("E_RUN_MISSING", "Run does not exist")
        steps = [dict(row) for row in db.execute("SELECT step,result FROM steps WHERE run=? ORDER BY step", (run_id,))]
        for step in steps:
            try:
                step["result"] = json.loads(step["result"])
            except (ValueError, TypeError) as exc:
                raise Diagnostic("E_JOURNAL", "Malformed step receipt JSON") from exc
        return {"run": dict(run), "steps": steps,
                "effects": [dict(row) for row in db.execute("SELECT step,state FROM effects WHERE run=? ORDER BY step", (run_id,))],
                "outbox": [dict(row) for row in db.execute("SELECT step,artifact FROM outbox WHERE run=? ORDER BY step", (run_id,))],
                "artifact_count": db.execute("SELECT COUNT(*) FROM artifacts").fetchone()[0]}
    finally:
        db.close()
