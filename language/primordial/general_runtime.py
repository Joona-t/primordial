# SPDX-License-Identifier: Apache-2.0
"""Versioned durable host for the general language; schema2 is separate from v0.1."""
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import threading
import time
import uuid
from .frontend import Diagnostic
from .runtime import Store, canonical, digest, validate_text, REF, RUN_ID, check_declared_meta
from .capabilities import Capabilities  # noqa: F401
from .general.checker import resolve_path
from .concurrency import Budget, Cancellation, TaskGroup
from .providers import OfflineProvider, ProviderResult
from .mailbox import Mailboxes

SEMANTICS = "primordial-general-1"
FORMAT = "primordial-general-2"
SCHEMA_VERSION = 2

# Signature text is the single public runtime manifest. The general checker imports
# this manifest through runtime_intrinsics(); the host still checks independently.
SIGNATURES = {
    "remember": (("Text",), "Artifact<Text>", {"store.write"}),
    "artifact_text": (("Artifact<Text>",), "Text", {"store.read"}),
    "derive": (("Artifact<Text>",), "Artifact<Text>", {"store.read", "store.write", "model.call"}),
    "derive_try": (("Artifact<Text>",), "Outcome<Artifact<Text>>", {"store.read", "store.write", "model.call"}),
    # Typed model results (design/typed-derive-research.md, 2026-11-04, reference engine first): the
    # answer is validated at the boundary against the declared shape; an invalid answer is journaled
    # as an `invalid-answer` marker and the call re-issued up to MAX_INVALID times in the same run;
    # the last failure is Err("E_MODEL_SHAPE"). Nothing is coerced. Replay returns the typed value.
    "derive_i64": (("Artifact<Text>",), "Outcome<I64>", {"store.read", "store.write", "model.call"}),
    "derive_bool": (("Artifact<Text>",), "Outcome<Bool>", {"store.read", "store.write", "model.call"}),
    "derive_choice": (("Artifact<Text>", "List<Text>"), "Outcome<Text>", {"store.read", "store.write", "model.call"}),
    "compact": (("Artifact<Text>",), "Recovery<Text>", {"store.read"}),
    "compact_summary": (("Artifact<Text>", "I64"), "Artifact<Text>", {"store.read", "store.write"}),
    "recover": (("Recovery<Text>",), "Outcome<Artifact<Text>>", {"store.read"}),
    "recovery_state": (("Recovery<Text>",), "State", {"store.read"}),
    "publish": (("Artifact<Text>",), "Receipt", {"store.read", "outbox.write"}),
    "checkpoint": ((), "Unit", set()),
    "read_text": (("Text",), "Outcome<Text>", {"file.read"}),
    "state_get": (("Text",), "Outcome<Text>", {"state.read"}),
    "state_observe": (("Text",), "State", {"state.read"}),
    "state_version": (("Text",), "I64", {"state.read"}),
    "state_put": (("Text", "Text", "I64"), "I64", {"state.write"}),
    "spawn_derive": (("Artifact<Text>",), "Child<Artifact<Text>>", {"store.read", "store.write", "model.call", "task.spawn"}),
    "await_derive": (("Child<Artifact<Text>>",), "Outcome<Artifact<Text>>", {"task.join"}),
    "cancel_child": (("Child<Artifact<Text>>",), "Unit", {"task.cancel"}),
    "mailbox_version": (("Text",), "I64", {"mailbox.read"}),
    "mailbox_send": (("Text", "Text", "Artifact<Text>", "I64"), "I64", {"mailbox.send", "store.read"}),
    "mailbox_receive": (("Text", "I64"), "Outcome<Artifact<Text>>", {"mailbox.receive", "store.read"}),
}


def runtime_intrinsics(registry=None):
    from .general import Type, Intrinsic
    def ty(s):
        if "<" not in s:
            return Type(s)
        name, rest = s.split("<", 1)
        return Type(name, (ty(rest[:-1]),))
    result = {name: Intrinsic(name, tuple(ty(x) for x in params), ty(result), frozenset(effects))
              for name, (params, result, effects) in SIGNATURES.items()}
    result["derive_typed"] = Intrinsic(
        "derive_typed",
        (Type("Artifact", (Type("Text"),)),),
        Type("Outcome", (Type("T"),)),
        frozenset({"store.read", "store.write", "model.call"}),
        ("T",),
    )
    if registry is not None: result.update(registry.intrinsics())
    return result


def opaque(kind, identifier):
    return {"$opaque": kind, "id": identifier}


def outcome(kind, ok, payload):
    return {"$type": "Outcome<" + kind + ">", "tag": "Ok" if ok else "Err", "values": [payload]}


def failure(kind, code):
    return outcome(kind, False, code)


def state_value(knowledge, storage, access):
    return {
        "$type": "State",
        "fields": {
            "knowledge": {"$type": "Knowledge", "tag": knowledge, "values": []},
            "storage": {"$type": "Storage", "tag": storage, "values": []},
            "access": {"$type": "Access", "tag": access, "values": []},
        },
    }


def _valid_state_value(value):
    if not isinstance(value, dict) or set(value) != {"$type", "fields"} or value.get("$type") != "State":
        return False
    fields = value.get("fields")
    if not isinstance(fields, dict) or set(fields) != {"knowledge", "storage", "access"}:
        return False
    specs = (
        ("knowledge", "Knowledge", ("Known", "Unknown", "Invalid")),
        ("storage", "Storage", ("Resident", "Recoverable", "Missing")),
        ("access", "Access", ("Allowed", "Withheld")),
    )
    for key, ty_name, tags in specs:
        v = fields.get(key)
        if (not isinstance(v, dict) or set(v) != {"$type", "tag", "values"}
                or v.get("$type") != ty_name or v.get("tag") not in tags or v.get("values") != []):
            return False
    return True


def handle(value, kind):
    if not isinstance(value, dict) or set(value) != {"$opaque", "id"} or value["$opaque"] != kind or not isinstance(value["id"], str):
        raise Diagnostic("E_HOST_VALUE", "Malformed opaque " + kind)
    return value["id"]


# Hosts executing in this process, by token: a holder in this process is alive exactly
# while its host is open, so sequential runs in one process can retry and concurrent
# children in one process cannot duplicate each other's calls.
_LIVE_HOSTS = set()
_LIVE_HOSTS_LOCK = threading.Lock()


RETRY_MARK = "/retry/"
TYPED_DERIVE = ("derive_i64", "derive_bool", "derive_choice", "derive_typed")
MAX_INVALID = 2  # default re-issues of a typed model call whose answer did not validate (Budget.invalid_answers)
MAX_PROVIDER_FAULT = 2  # default in-process re-issues of a model call whose provider failed before any response (Budget.provider_faults)
INVALID_TEXT_KEPT = 4096  # bytes of a rejected answer kept in its marker row


class ShapeError(ValueError):
    """A model answer that does not have the declared shape."""


def validate_type_spec(spec):
    """Validate a canonical TypeSpec JSON descriptor passed to `derive_typed<T>`."""
    if not isinstance(spec, dict) or set(spec) != {"type", "root", "defs"}:
        raise Diagnostic("E_HOST_VALUE", "Malformed derive_typed type descriptor")
    if not isinstance(spec["type"], str) or not spec["type"] or not isinstance(spec["defs"], dict):
        raise Diagnostic("E_HOST_VALUE", "Malformed derive_typed type descriptor")
    defs = spec["defs"]

    def check_node(node, depth=0):
        if depth > 128:
            raise Diagnostic("E_HOST_VALUE", "Type descriptor nesting exceeds 128")
        if isinstance(node, str):
            if node not in {"I64", "Bool", "Text", "Unit"}:
                raise Diagnostic("E_HOST_VALUE", "Unsupported primitive in derive_typed")
            return
        if isinstance(node, dict) and set(node) == {"list"}:
            check_node(node["list"], depth + 1)
            return
        if isinstance(node, dict) and set(node) == {"ref"} and isinstance(node["ref"], str) and node["ref"] in defs:
            return
        raise Diagnostic("E_HOST_VALUE", "Malformed type node in derive_typed")

    for name, body in defs.items():
        if not isinstance(name, str) or not isinstance(body, dict):
            raise Diagnostic("E_HOST_VALUE", "Malformed type definition in derive_typed")
        kind = body.get("kind")
        if kind == "record" and set(body) == {"kind", "fields"} and isinstance(body["fields"], list):
            seen = set()
            for item in body["fields"]:
                if not isinstance(item, list) or len(item) != 2 or not isinstance(item[0], str) or item[0] in seen:
                    raise Diagnostic("E_HOST_VALUE", "Malformed record field in derive_typed")
                seen.add(item[0])
                check_node(item[1], 1)
        elif kind == "union" and set(body) == {"kind", "variants"} and isinstance(body["variants"], list) and body["variants"]:
            seen = set()
            for item in body["variants"]:
                if not isinstance(item, list) or len(item) != 2 or not isinstance(item[0], str) or item[0] in seen or not isinstance(item[1], list):
                    raise Diagnostic("E_HOST_VALUE", "Malformed union variant in derive_typed")
                seen.add(item[0])
                for pt in item[1]:
                    check_node(pt, 1)
        else:
            raise Diagnostic("E_HOST_VALUE", "Malformed type definition in derive_typed")
    check_node(spec["root"], 0)


def type_spec_to_schema(spec):
    """Compile a canonical TypeSpec descriptor into a JSON Schema wrapped in `{"answer": ...}`."""
    defs = spec["defs"]
    schema_defs = {}

    def convert(node, active):
        if node == "I64":
            return {"type": "integer"}
        if node == "Bool":
            return {"type": "boolean"}
        if node == "Text":
            return {"type": "string"}
        if node == "Unit":
            return {"type": "null"}
        if "list" in node:
            return {"type": "array", "items": convert(node["list"], active)}
        name = node["ref"]
        if name in active:
            return {"$ref": "#/$defs/" + name}
        body = defs[name]
        nxt = active | {name}
        if body["kind"] == "record":
            props = {fn: convert(ft, nxt) for fn, ft in body["fields"]}
            req = [fn for fn, _ in body["fields"]]
            res = {"type": "object", "properties": props, "required": req, "additionalProperties": False}
        else:
            variants = body["variants"]
            if all(len(ps) == 0 for _, ps in variants):
                res = {"type": "string", "enum": [vn for vn, _ in variants]}
            else:
                alts = []
                for vn, ps in variants:
                    if ps:
                        vals_schema = {"type": "array", "prefixItems": [convert(p, nxt) for p in ps], "minItems": len(ps), "maxItems": len(ps)}
                    else:
                        vals_schema = {"type": "array", "maxItems": 0}
                    alts.append({
                        "type": "object",
                        "properties": {"tag": {"const": vn}, "values": vals_schema},
                        "required": ["tag", "values"],
                        "additionalProperties": False,
                    })
                res = {"anyOf": alts}
        if name in schema_defs:
            schema_defs[name] = res
        return res

    # Detect recursive refs so `$defs` is populated only when referenced by a cycle.
    def find_cycles(node, active):
        if isinstance(node, str):
            return
        if "list" in node:
            find_cycles(node["list"], active)
            return
        name = node["ref"]
        if name in active:
            schema_defs[name] = {}
            return
        body = defs[name]
        nxt = active | {name}
        if body["kind"] == "record":
            for _, ft in body["fields"]:
                find_cycles(ft, nxt)
        else:
            for _, ps in body["variants"]:
                for p in ps:
                    find_cycles(p, nxt)

    find_cycles(spec["root"], frozenset())
    answer_schema = convert(spec["root"], frozenset())
    out = {"type": "object", "properties": {"answer": answer_schema}, "required": ["answer"], "additionalProperties": False}
    if schema_defs:
        for name in sorted(schema_defs):
            if not schema_defs[name]:
                schema_defs[name] = convert({"ref": name}, frozenset())
        out["$defs"] = schema_defs
    return out


def decode_typed_value(raw, node, defs, depth=0, *, canonical_only=False):
    """Strictly validate and convert a decoded JSON value into Primordial's canonical value
    representation for `node`. Zero type coercion; enforces exact I64, 16Mi text, 1M list, and
    128 nesting limits."""
    if depth > 128:
        raise ShapeError("Runtime value nesting exceeds 128")
    if node == "I64":
        if type(raw) is not int or not -(2**63) <= raw < 2**63:
            raise ShapeError("expected I64")
        return raw
    if node == "Bool":
        if type(raw) is not bool:
            raise ShapeError("expected Bool")
        return raw
    if node == "Text":
        if not isinstance(raw, str):
            raise ShapeError("expected Text")
        try:
            validate_text(raw)
        except Diagnostic as exc:
            raise ShapeError(exc.message) from exc
        return raw
    if node == "Unit":
        if raw is not None:
            raise ShapeError("expected Unit null")
        return None
    if "list" in node:
        if not isinstance(raw, list):
            raise ShapeError("expected List array")
        if len(raw) > 1000000:
            raise ShapeError("List exceeds 1000000 values")
        elem = node["list"]
        return [decode_typed_value(item, elem, defs, depth + 1, canonical_only=canonical_only) for item in raw]
    name = node["ref"]
    body = defs[name]
    if body["kind"] == "record":
        if not isinstance(raw, dict):
            raise ShapeError("expected record object for " + name)
        if set(raw) == {"$type", "fields"} and raw.get("$type") == name and isinstance(raw.get("fields"), dict):
            fields_obj = raw["fields"]
        elif not canonical_only:
            fields_obj = raw
        else:
            raise ShapeError("expected canonical record for " + name)
        expected_fields = body["fields"]
        expected_keys = {fn for fn, _ in expected_fields}
        if set(fields_obj) != expected_keys:
            raise ShapeError("record fields mismatch for " + name)
        out_fields = {
            fn: decode_typed_value(fields_obj[fn], ft, defs, depth + 1, canonical_only=canonical_only)
            for fn, ft in expected_fields
        }
        return {"$type": name, "fields": out_fields}
    variants = {vn: ps for vn, ps in body["variants"]}
    if not canonical_only and isinstance(raw, str):
        if raw in variants and len(variants[raw]) == 0:
            return {"$type": name, "tag": raw, "values": []}
        raise ShapeError("unknown nullary union tag for " + name)
    if not isinstance(raw, dict):
        raise ShapeError("expected union value for " + name)
    keys = set(raw)
    if keys == {"$type", "tag", "values"} and raw.get("$type") == name:
        tag, vals = raw["tag"], raw["values"]
    elif not canonical_only and keys == {"tag", "values"}:
        tag, vals = raw["tag"], raw["values"]
    else:
        raise ShapeError("malformed union object for " + name)
    if not isinstance(tag, str) or tag not in variants or not isinstance(vals, list) or len(vals) != len(variants[tag]):
        raise ShapeError("union tag or payload mismatch for " + name)
    decoded = [decode_typed_value(v, pt, defs, depth + 1, canonical_only=canonical_only) for v, pt in zip(vals, variants[tag])]
    return {"$type": name, "tag": tag, "values": decoded}


def shape_tail(op, args):
    """The sentence the runtime appends to a typed model call's prompt; documented in SPEC-v1."""
    if op == "derive_i64":
        return "\n\nReply with a single integer and nothing else."
    if op == "derive_bool":
        return "\n\nReply with exactly true or false and nothing else."
    if op == "derive_typed":
        return "\n\nReply with JSON matching this schema and nothing else: " + canonical(shape_schema(op, args))
    return "\n\nReply with exactly one of these words and nothing else: " + ", ".join(args[1]) + "."


def shape_schema(op, args):
    """The JSON schema a typed call hands the provider: one object with an `answer` member."""
    if op == "derive_typed":
        return type_spec_to_schema(args[1])
    if op == "derive_i64":
        answer = {"type": "integer"}
    elif op == "derive_bool":
        answer = {"type": "boolean"}
    else:
        answer = {"type": "string", "enum": list(args[1])}
    return {"type": "object", "properties": {"answer": answer}, "required": ["answer"], "additionalProperties": False}


ANSWER_WHITESPACE = " \t\n\r\x0b\x0c"  # the language's whitespace set (SPEC-v1 `text_split`); both engines trim exactly this


def kept_text(text):
    """The first 4 KiB of a rejected answer, cut on a character boundary (both engines)."""
    return text.encode("utf-8")[:INVALID_TEXT_KEPT].decode("utf-8", "ignore")


def _reject_constant(name):
    raise ValueError("non-finite number")


def shape_value(op, args, text):
    """Validate a model answer against the declared shape; the typed value or ShapeError. The
    answer is either the provider's structured JSON object with an `answer` member, or plain text."""
    answer = text.strip(ANSWER_WHITESPACE)
    if op == "derive_typed":
        spec = args[1]
        try:
            body = json.loads(answer, parse_constant=_reject_constant)
        except ValueError as exc:
            raise ShapeError("not valid JSON") from exc
        if isinstance(body, dict) and set(body) == {"answer"}:
            try:
                return decode_typed_value(body["answer"], spec["root"], spec["defs"])
            except ShapeError as inner_err:
                # Allow a 1-field record whose sole field is named `answer` passed unwrapped.
                root = spec["root"]
                if isinstance(root, dict) and "ref" in root:
                    rdef = spec["defs"][root["ref"]]
                    if rdef["kind"] == "record" and len(rdef["fields"]) == 1 and rdef["fields"][0][0] == "answer":
                        return decode_typed_value(body, root, spec["defs"])
                raise inner_err
        return decode_typed_value(body, spec["root"], spec["defs"])
    if answer.startswith("{"):
        try:
            body = json.loads(answer, parse_constant=_reject_constant)
        except ValueError:
            raise ShapeError("not a JSON object")
        if not isinstance(body, dict) or "answer" not in body:
            raise ShapeError("JSON without an answer member")
        value = body["answer"]
        if op == "derive_i64":
            if type(value) is not int or not -(2**63) <= value < 2**63:
                raise ShapeError("answer is not an I64")
            return value
        if op == "derive_bool":
            if type(value) is not bool:
                raise ShapeError("answer is not a boolean")
            return value
        if not isinstance(value, str):
            raise ShapeError("answer is not text")
        answer = value.strip(ANSWER_WHITESPACE)
    if op == "derive_i64":
        if not re.fullmatch(r"-?(0|[1-9][0-9]*)", answer):
            raise ShapeError("not a single integer")
        value = int(answer)
        if not -(2**63) <= value < 2**63:
            raise ShapeError("integer out of I64 range")
        return value
    if op == "derive_bool":
        if answer.lower() not in ("true", "false"):
            raise ShapeError("not true or false")
        return answer.lower() == "true"
    options = args[1]
    if answer in options:
        return answer
    matches = [o for o in options if o.lower() == answer.lower()]
    if len(matches) == 1:
        return matches[0]
    raise ShapeError("not one of the options")




def retry_address(address, attempt):
    """Address of the marker row a retry journals: `<address>/retry/<n>`, n >= 2. No dynamic
    address contains `/retry/`, so markers are told apart by their address alone."""
    return address + RETRY_MARK + str(attempt)


def is_retry_marker(address):
    return RETRY_MARK in address


def holder_alive(holder):
    """Liveness of the host that issued an intent, on this host machine (pids are local; a
    store on a shared filesystem is not a supported deployment). An existing process the
    caller may not signal counts as alive; a malformed holder is never retried."""
    if not isinstance(holder, dict) or type(holder.get("pid")) is not int or holder["pid"] <= 0 or not isinstance(holder.get("token"), str):
        return True
    if holder["pid"] > 2**31 - 1:
        return True  # not a pid this platform can express: alive, never retried (both engines)
    if holder["pid"] == os.getpid():
        with _LIVE_HOSTS_LOCK:
            return holder["token"] in _LIVE_HOSTS
    try:
        os.kill(holder["pid"], 0)
    except ProcessLookupError:
        return False
    except (PermissionError, OverflowError):
        # Not signalable, or not a pid this platform can express: treated as alive, never retried.
        return True
    return True


class GeneralStore(Store):
    def __init__(self, path):
        path = Path(path)
        self.path = path  # the detached call worker opens the store by path
        fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
        os.close(fd)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, isolation_level=None, timeout=10, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        try:
            self.db.execute("PRAGMA foreign_keys=ON")
            self.db.execute("PRAGMA synchronous=FULL")
            with self.transaction():
                version = self.db.execute("PRAGMA user_version").fetchone()[0]
                tables = self.db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
                if version != SCHEMA_VERSION and (version != 0 or tables):
                    raise Diagnostic("E_STORE_SCHEMA", "General programs require a schema2 store; legacy stores are unchanged")
                check_declared_meta(self.db, FORMAT, SEMANTICS)
                for ddl in (
                    "CREATE TABLE IF NOT EXISTS artifacts (id TEXT PRIMARY KEY,body TEXT NOT NULL)",
                    "CREATE TABLE IF NOT EXISTS g_runs (id TEXT PRIMARY KEY,identity TEXT NOT NULL,result TEXT)",
                    "CREATE TABLE IF NOT EXISTS g_events (run TEXT REFERENCES g_runs(id),address TEXT,op TEXT NOT NULL,input_hash TEXT NOT NULL,result TEXT NOT NULL,PRIMARY KEY(run,address))",
                    "CREATE TABLE IF NOT EXISTS g_intents (run TEXT REFERENCES g_runs(id),address TEXT,identity TEXT NOT NULL,PRIMARY KEY(run,address))",
                    "CREATE TABLE IF NOT EXISTS g_provider_receipts (run TEXT,address TEXT,body TEXT NOT NULL,PRIMARY KEY(run,address))",
                    "CREATE TABLE IF NOT EXISTS g_reconciliations (receipt_id TEXT PRIMARY KEY,run TEXT,address TEXT,evidence TEXT NOT NULL,UNIQUE(run,address))",
                    "CREATE TABLE IF NOT EXISTS g_outbox (run TEXT,address TEXT,artifact TEXT REFERENCES artifacts(id),text TEXT NOT NULL,PRIMARY KEY(run,address))",
                    "CREATE TABLE IF NOT EXISTS g_state (key TEXT PRIMARY KEY,value TEXT NOT NULL,version INTEGER NOT NULL)",
                    "CREATE TABLE IF NOT EXISTS g_children (run TEXT,id TEXT,source TEXT NOT NULL,state TEXT NOT NULL,PRIMARY KEY(run,id))",
                    "CREATE TABLE IF NOT EXISTS g_mailboxes (name TEXT PRIMARY KEY,capacity INTEGER NOT NULL,version INTEGER NOT NULL,next_sequence INTEGER NOT NULL)",
                    "CREATE TABLE IF NOT EXISTS g_messages (mailbox TEXT REFERENCES g_mailboxes(name),message_id TEXT,sequence INTEGER NOT NULL,artifact TEXT REFERENCES artifacts(id),fingerprint TEXT NOT NULL,consumed INTEGER NOT NULL,PRIMARY KEY(mailbox,message_id),UNIQUE(mailbox,sequence))",
                ):
                    self.db.execute(ddl)
                if version == 0:
                    self.db.execute("PRAGMA user_version=2")
        except BaseException:
            self.db.close(); raise

    @contextmanager
    def transaction(self):
        with self.lock:
            with super().transaction():
                yield


class Pause(Exception):
    pass


class DurableHost:
    def __init__(self, store, run_id, identity, capabilities, adapter=None, budget=None,
                 cancellation=None, *, fault=None, child_grants=None, foreign_registry=None, detached_calls=False):
        self.holder = {"pid": os.getpid(), "token": uuid.uuid4().hex}
        # Detached calls (2026-11-05): each model call runs in a worker that outlives this process
        # and commits its response row itself (`callworker.py`); needs an adapter with `config()`.
        self.detached = bool(detached_calls)
        if self.detached and not hasattr(adapter, "config"):
            raise Diagnostic("E_ARGUMENT", "--detached-calls requires a live provider")
        with _LIVE_HOSTS_LOCK:
            _LIVE_HOSTS.add(self.holder["token"])
        self.store, self.run_id, self.identity = store, run_id, identity
        self.capabilities = capabilities
        self.foreign_registry = foreign_registry
        self.child_capabilities = capabilities.delegate(child_grants) if child_grants is not None else capabilities
        self.adapter = adapter or OfflineProvider()
        self.budget, self.cancellation = budget or Budget(), cancellation or Cancellation()
        self.group = TaskGroup(self.budget, self.cancellation)
        self.child_operations = {}
        self.mailboxes = Mailboxes(store)
        self.fault = fault or (lambda phase, address: None)
        self.completed = 0
        if not isinstance(run_id, str) or not RUN_ID.fullmatch(run_id):
            raise Diagnostic("E_RUN_ID", "Invalid run identity")
        self._identity_canonical = canonical(identity)
        self._identity_canonical_bytes = self._identity_canonical.encode("utf-8")
        self._run_id_quoted = canonical(run_id)
        self._adapter_id_quoted = canonical(self.adapter.identity)
        self._holder_canonical = canonical(self.holder)
        self._committed_cache = None  # (data_version, total_bytes) guarded by store.lock
        with store.transaction():
            row = store.db.execute("SELECT * FROM g_runs WHERE id=?", (run_id,)).fetchone()
            encoded = self._identity_canonical
            if row and row["identity"] != encoded:
                raise Diagnostic("E_RUN_MISMATCH", "Run source/modules/inputs/entry/semantics/adapter differ")
            if not row:
                store.db.execute("INSERT INTO g_runs VALUES (?,?,NULL)", (run_id, encoded))
            # External call budget survives restarts; replayed completed calls cost no more.
            previous = self._calls_reserved(store, run_id)
            self.budget.calls = max(self.budget.calls, previous)
            self.budget.output = max(self.budget.output, self._committed_output_bytes())

    def _call_key(self, address, number):
        """Row key of a call: the intent's address for the first, the marker's for a re-issue."""
        return address if number == 1 else retry_address(address, number)

    def _calls_dir(self):
        """Side directory of detached calls next to the store: the results database (claims and
        responses; the store's declared schema is untouched), one config and log per worker."""
        # Absolute whatever the host gave: the worker runs with this directory as its cwd and is
        # handed the config path and the results path from here (live run-002, 2026-11-05: a
        # repo-relative --store left every worker unable to read its config; exit 4, no call).
        store = Path(os.path.abspath(self.store.path))
        calls = store.with_name(store.name + ".calls")
        calls.mkdir(exist_ok=True)
        return calls

    @staticmethod
    def _row_settles(row):
        """A row that settles the call at restart: an answer, or a pending claim whose worker is
        alive. A fault row or a dead worker's claim takes the normal retry path instead (review 4,
        F2: otherwise a fault that cannot be re-issued was permanent), whose marker also fences a
        second runtime restarting at the same time (F3)."""
        return row is not None and ("text" in row or (row.get("pending") and holder_alive(row.get("holder"))))

    def _call_row(self, key):
        if getattr(self, "_results", None) is None:
            from .callworker import open_results
            self._results = open_results(self._calls_dir() / "results.sqlite")
        row = self._results.execute("SELECT body FROM call_results WHERE run=? AND address=?", (self.run_id, key)).fetchone()
        return None if row is None else json.loads(row[0])

    def _call(self, prompt, address, schema, cancellation):
        """One provider call: in this process, or (`--detached-calls`) in a worker that outlives it.
        The call's number is one more than the markers journaled for the address, so a re-issue
        after a marker gets a fresh row and a restart finds the row of the call in flight."""
        if not self.detached:
            return self.adapter.derive(prompt, cancellation=cancellation, budget=self.budget,
                                       **({} if schema is None else {"schema": schema}))
        number = len(self.store.db.execute("SELECT 1 FROM g_intents WHERE run=? AND address LIKE ?",
                                           (self.run_id, address + RETRY_MARK + "%")).fetchall()) + 1
        key = self._call_key(address, number)
        worker = None
        calls = self._calls_dir()
        config = calls / (digest(canonical([self.run_id, key])) + ".json")
        if self._call_row(key) is None:
            config.write_text(json.dumps({"results": str(calls / "results.sqlite"), "run_id": self.run_id, "key": key, "prompt": prompt,
                                          "schema": schema, "provider": self.adapter.config(), "program_pid": os.getpid()}), encoding="utf-8")
            # The worker imports this package by absolute location, whatever the caller's path.
            package_parent = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            from .providers import subscription_environment
            env = dict(subscription_environment(), PYTHONPATH=package_parent)
            with (calls / (config.stem + ".log")).open("ab") as log:
                worker = subprocess.Popen([sys.executable, "-m", "primordial.callworker", str(config)], stdin=subprocess.DEVNULL,
                                          stdout=subprocess.DEVNULL, stderr=log, start_new_session=True, cwd=str(calls), env=env)
        # The worker's own provider timeout writes a fault row at `timeout`; one second of grace
        # lets that row land. `--timeout` is also the run's deadline, so a run never outlives a
        # timed-out call on either path: the restart, with a fresh deadline, re-issues it.
        deadline = time.monotonic() + self.adapter.timeout + 1
        while True:
            row = self._call_row(key)
            if row is not None and ("text" in row or "fault" in row):
                # The worker exits right after writing its row: reap it when it is ours, and remove
                # the call's config and log whoever started it (the prompt is in the store already;
                # review 4, F7 and F9; review 5, F1: a restart reading a row it did not spawn left them).
                if worker is not None:
                    worker.wait()
                for file in (config, calls / (config.stem + ".log")):
                    try:
                        file.unlink()
                    except OSError:
                        pass
                if "text" in row:
                    return ProviderResult(row["text"], row.get("receipt"))
                raise Diagnostic(row["fault"], row.get("message") or "Provider failed in the detached worker")
            # A worker this process started is reaped here (a killed child is a zombie, which a
            # signal probe counts as alive); an orphan from an earlier run is probed by its pid.
            gone = worker.poll() is not None if worker is not None else row is not None and not holder_alive(row.get("holder"))
            if gone and self._call_row(key) == row:
                raise Diagnostic("E_PROVIDER_EXIT", "Detached call worker exited without a response")
            if time.monotonic() > deadline:
                # A provider fault. Under the CLI the run deadline is the same number, so charging
                # the marker ends this run `E_DEADLINE` with the intent uncertain and the fault row in
                # place; the restart, with a fresh deadline, re-issues it (review 4, F4; review 5, F2).
                raise Diagnostic("E_PROVIDER_TIMEOUT", "Detached call worker did not answer within the provider timeout")
            if cancellation is not None and cancellation.is_set():
                raise Diagnostic("E_CANCELLED", "Task cancelled")
            time.sleep(0.02)

    def _journal_marker(self, address, kind, *, reason, cancellation, text=None, charge=True):
        """One marker row `<address>/retry/<n>` for a re-issue in this process (`invalid-answer` or
        `provider-fault`), counted against the call budget when `charge`."""
        with self.store.transaction():
            # The marker is the reservation for the re-issue: the budget is checked before it is
            # written (with it, a budget of two refused the single re-issue it should allow).
            if charge and self._calls_reserved(self.store, self.run_id) >= self.budget.max_calls:
                raise Diagnostic("E_BUDGET", "Durable run model-call budget exhausted")
            n = len(self.store.db.execute("SELECT 1 FROM g_intents WHERE run=? AND address LIKE ?",
                                          (self.run_id, address + RETRY_MARK + "%")).fetchall()) + 2
            marker = {"kind": kind, "of": address, "attempt": n, "holder": self.holder, "reason": reason}
            if text is not None:
                marker["text"] = text
            self.store.db.execute("INSERT INTO g_intents VALUES (?,?,?)", (self.run_id, retry_address(address, n), canonical(marker)))
            if charge:
                self.budget.charge_call(cancellation)

    @staticmethod
    def _calls_reserved(store, run_id):
        """Journaled external-call attempts of a run: one row per intent plus one marker row per
        retry of a model call (`<address>/retry/<n>`), so the budget stays a row count. Called
        inside the store transaction. (An earlier version summed an `attempts` field parsed from
        every intent: quadratic, and an intent carries the run identity with its inputs.)"""
        return store.db.execute("SELECT count(*) FROM g_intents WHERE run=?", (run_id,)).fetchone()[0]

    def _idempotency_key(self, address_quoted):
        h = hashlib.sha256()
        h.update(b"[")
        h.update(self._run_id_quoted.encode("utf-8"))
        h.update(b",")
        h.update(address_quoted.encode("utf-8"))
        h.update(b",")
        h.update(self._identity_canonical_bytes)
        h.update(b"]")
        return h.hexdigest()

    def _derive_intent_canonical(self, address, op, args, source_id):
        addr_q = canonical(address)
        idem = self._idempotency_key(addr_q)
        in_hash = digest(canonical(args))
        op_part = (',"operation":' + canonical(op)) if op != "derive" else ""
        return (
            '{"adapter":' + self._adapter_id_quoted
            + ',"address":' + addr_q
            + ',"holder":' + self._holder_canonical
            + ',"idempotency_key":"' + idem
            + '","input_hash":"' + in_hash + '"'
            + op_part
            + ',"program":' + self._identity_canonical
            + ',"run_id":' + self._run_id_quoted
            + ',"source":' + canonical(source_id) + '}'
        )

    def _foreign_intent_canonical(self, address, op, args, descriptor):
        addr_q = canonical(address)
        idem = self._idempotency_key(addr_q)
        in_hash = digest(canonical(args))
        return (
            '{"address":' + addr_q
            + ',"endpoint":' + canonical(descriptor)
            + ',"idempotency_key":"' + idem
            + '","input_hash":"' + in_hash
            + '","kind":"foreign","operation":' + canonical(op)
            + ',"program":' + self._identity_canonical
            + ',"run_id":' + self._run_id_quoted + '}'
        )

    def _note_committed_output(self, delta):
        if self._committed_cache is not None:
            ver, total = self._committed_cache
            self._committed_cache = (ver, total + delta)

    def _committed_output_bytes(self):
        """Called inside the store transaction: all hosts see one durable total.
        Guarded by SQLite `PRAGMA data_version` so any write from another connection or
        process automatically invalidates the O(1) incremental total and triggers a full scan."""
        ver = self.store.db.execute("PRAGMA data_version").fetchone()[0]
        if self._committed_cache is not None and self._committed_cache[0] == ver:
            return self._committed_cache[1]
        total = 0
        for old in self.store.db.execute("SELECT result FROM g_events WHERE run=? AND op='derive'", (self.run_id,)):
            try:
                ref = handle(json.loads(old[0]), "Artifact<Text>")
                total += len(self.store.load(ref)["text"].encode("utf-8"))
            except (ValueError, TypeError) as exc:
                raise Diagnostic("E_JOURNAL", "Malformed prior model receipt") from exc
        # Typed model calls keep the raw answer as an artifact named in the receipt; it counts too.
        for old in self.store.db.execute("SELECT body FROM g_provider_receipts WHERE run=? AND body LIKE '%\"answer_artifact\"%'", (self.run_id,)):
            try:
                ref = json.loads(old[0])["answer_artifact"]
                total += len(self.store.load(ref)["text"].encode("utf-8"))
            except (ValueError, TypeError, KeyError) as exc:
                raise Diagnostic("E_JOURNAL", "Malformed prior model receipt") from exc
        if self.foreign_registry is not None:
            for old in self.store.db.execute("SELECT op,result FROM g_events WHERE run=? AND op LIKE 'foreign_%'", (self.run_id,)):
                try:
                    self._validate_result(old["op"], json.loads(old["result"]))
                    total += len(old["result"].encode("utf-8"))
                except (ValueError, TypeError, KeyError) as exc:
                    raise Diagnostic("E_JOURNAL", "Malformed foreign observation receipt") from exc
        self._committed_cache = (ver, total)
        return total

    def _admit(self, op, args, declared, capabilities=None):
        if self.foreign_registry is not None and op in self.foreign_registry.endpoints:
            endpoint = self.foreign_registry.endpoints[op]
            endpoint.validate_args(args)
            endpoint.admit(capabilities or self.capabilities, declared)
            self.budget.check(self.cancellation)
            return
        if op == "derive_typed":
            if len(args) != 2:
                raise Diagnostic("E_HOST_VALUE", "Intrinsic arity mismatch")
            handle(args[0], "Artifact<Text>")
            validate_type_spec(args[1])
            caps = capabilities or self.capabilities
            for effect in ("store.read", "store.write", "model.call"):
                caps.admit(effect, "default", declared)
            self.budget.check(self.cancellation)
            return
        if op not in SIGNATURES:
            raise Diagnostic("E_INTRINSIC", "Host does not implement " + op)
        params, _, effects = SIGNATURES[op]
        if len(args) != len(params):
            raise Diagnostic("E_HOST_VALUE", "Intrinsic arity mismatch")
        for arg, kind in zip(args, params):
            if kind == "Text":
                validate_text(arg)
            elif kind == "I64":
                if type(arg) is not int or not -(2**63) <= arg < 2**63:
                    raise Diagnostic("E_HOST_VALUE", "Expected I64")
            elif kind == "List<Text>":
                if not isinstance(arg, list) or any(not isinstance(item, str) for item in arg):
                    raise Diagnostic("E_HOST_VALUE", "Expected List<Text>")
                for item in arg:
                    validate_text(item)
            else:
                handle(arg, kind)
        caps = capabilities or self.capabilities
        if op == "state_observe":
            if declared is not None and "state.read" not in declared:
                raise Diagnostic("E_EFFECT", "Task did not declare state.read")
            if "state.read" not in caps.grants:
                raise Diagnostic("E_PERMISSION", "Host did not grant state.read on " + args[0])
            self.budget.check(self.cancellation)
            return
        for effect in effects:
            resource = args[0] if effect.startswith(("file.", "state.", "mailbox.")) else "default"
            caps.admit(effect, resource, declared)
        self.budget.check(self.cancellation)

    def _saved(self, address, op, args):
        row = self.store.db.execute("SELECT * FROM g_events WHERE run=? AND address=?", (self.run_id, address)).fetchone()
        if row:
            if row["op"] != op or row["input_hash"] != digest(canonical(args)):
                raise Diagnostic("E_EVENT_MISMATCH", "Dynamic event address reused with different operation/input")
            try:
                result = json.loads(row["result"])
            except ValueError as exc:
                raise Diagnostic("E_JOURNAL", "Malformed general receipt") from exc
            self._validate_result(op, result, args)
            return True, result
        return False, None

    def _validate_refs(self, value):
        if isinstance(value, dict):
            if value.get("$opaque") == "Artifact<Text>":
                self.store.load(handle(value, "Artifact<Text>"))
            for item in value.values():
                self._validate_refs(item)
        elif isinstance(value, list):
            for item in value:
                self._validate_refs(item)

    def _validate_result(self, op, result, args=None):
        if self.foreign_registry is not None and op in self.foreign_registry.endpoints:
            from .interop import validate_plain
            validate_plain(result, self.foreign_registry.endpoints[op].result)
            return
        if op == "derive_typed":
            if not args or len(args) < 2:
                raise Diagnostic("E_JOURNAL", "Missing derive_typed type descriptor")
            spec = args[1]
            kind = "Outcome<" + spec["type"] + ">"
            valid = (isinstance(result, dict) and set(result) == {"$type", "tag", "values"}
                     and result["$type"] == kind and result["tag"] in {"Ok", "Err"}
                     and isinstance(result["values"], list) and len(result["values"]) == 1)
            if valid:
                payload = result["values"][0]
                if result["tag"] == "Err":
                    valid = isinstance(payload, str)
                else:
                    try:
                        decode_typed_value(payload, spec["root"], spec["defs"], canonical_only=True)
                    except ShapeError:
                        valid = False
            if not valid:
                raise Diagnostic("E_JOURNAL", "Receipt does not match intrinsic return type")
            self._validate_refs(result)
            return
        kind = SIGNATURES[op][1]
        valid = True
        if kind == "Text":
            validate_text(result)
        elif kind == "Unit":
            valid = result is None
        elif kind == "I64":
            valid = type(result) is int and -(2**63) <= result < 2**63
        elif kind == "State":
            valid = _valid_state_value(result)
        elif kind.startswith("Outcome<"):
            valid = (isinstance(result, dict) and set(result) == {"$type", "tag", "values"}
                     and result["$type"] == kind and result["tag"] in {"Ok", "Err"}
                     and isinstance(result["values"], list) and len(result["values"]) == 1)
            if valid:
                payload = result["values"][0]
                if result["tag"] == "Err":
                    valid = isinstance(payload, str)
                elif kind == "Outcome<Text>":
                    valid = isinstance(payload, str)
                elif kind == "Outcome<I64>":
                    valid = type(payload) is int and -(2**63) <= payload < 2**63
                elif kind == "Outcome<Bool>":
                    valid = type(payload) is bool
                else:
                    handle(payload, "Artifact<Text>")
        else:
            identifier = handle(result, kind)
            if kind in {"Artifact<Text>", "Recovery<Text>"}:
                valid = REF.fullmatch(identifier) is not None
            elif kind == "Child<Artifact<Text>>":
                valid = identifier.startswith(self.run_id + ":")
        if not valid:
            raise Diagnostic("E_JOURNAL", "Receipt does not match intrinsic return type")
        self._validate_refs(result)

    def _save(self, address, op, args, result):
        self._validate_result(op, result, args)
        self.store.db.execute("INSERT INTO g_events VALUES (?,?,?,?,?)", (self.run_id, address, op, digest(canonical(args)), canonical(result)))
        self.fault("before_commit", address)

    def __call__(self, op, args, address, declared_effects):
        if not isinstance(address, str) or not 1 <= len(address) <= 8192:
            raise Diagnostic("E_EVENT_ADDRESS", "Invalid dynamic event address")
        self._admit(op, args, declared_effects)
        if op not in {"recover", "recovery_state"}:
            with self.store.transaction():
                self._validate_refs(args)
        if self.foreign_registry is not None and op in self.foreign_registry.endpoints:
            return self._foreign(op, args, address, declared_effects)
        if op in {"derive", "derive_try"}:
            return self._derive(args[0], address, declared_effects, self.cancellation, op=op)
        if op in TYPED_DERIVE:
            if op == "derive_choice" and (not isinstance(args[1], list) or not args[1] or len(set(args[1])) != len(args[1])
                                          or any(not isinstance(o, str) or not o.strip(ANSWER_WHITESPACE) or o != o.strip(ANSWER_WHITESPACE) for o in args[1])):
                raise Diagnostic("E_ARGUMENT", "derive_choice needs a nonempty list of distinct, trimmed, nonempty options")
            return self._derive(args[0], address, declared_effects, self.cancellation, op=op, args=list(args))
        if op == "spawn_derive":
            return self._spawn(args[0], address, declared_effects)
        if op in {"await_derive", "cancel_child"}:
            return self._child(op, args, address)
        with self.store.transaction():
            saved, result = self._saved(address, op, args)
            if saved:
                return result
            result = self._local(op, args, address, declared_effects)
            self._save(address, op, args, result)
        self.completed += 1
        self.fault("after_commit", address)
        if op == "checkpoint":
            raise Pause()
        return result

    def _foreign(self, op, args, address, declared):
        endpoint = self.foreign_registry.endpoints[op]
        endpoint.verify_files()
        with self.store.transaction():
            saved, result = self._saved(address, op, args)
            if saved: return result
            if self.store.db.execute("SELECT 1 FROM g_intents WHERE run=? AND address=?", (self.run_id,address)).fetchone():
                raise Diagnostic("E_EFFECT_UNCERTAIN", "Foreign intent has no receipt; no automatic retry")
            if self._calls_reserved(self.store, self.run_id) >= self.budget.max_calls:
                raise Diagnostic("E_BUDGET", "Durable external-call budget exhausted")
            self.budget.charge_call(self.cancellation)
            intent_json = self._foreign_intent_canonical(address, op, args, endpoint.descriptor)
            self.store.db.execute("INSERT INTO g_intents VALUES (?,?,?)", (self.run_id, address, intent_json))
        self.fault("after_intent", address)
        try:
            result = endpoint.invoke(args, cancellation=self.cancellation, budget=self.budget)
            self.fault("after_response", address)
            encoded_result = canonical(result)
            size = len(encoded_result.encode("utf-8"))
            with self.store.lock:
                with self.store.transaction():
                    saved, _ = self._saved(address, op, args)
                    if saved: raise Diagnostic("E_RECONCILE_CONFLICT", "Foreign event was already completed")
                    if self._committed_output_bytes() + size > self.budget.max_output:
                        raise Diagnostic("E_BUDGET", "Durable output budget exhausted")
                    self.budget.charge_output(size, self.cancellation)
                    self._save(address, op, args, result)
                    receipt = {"kind":"foreign-observation", "operation":op,
                               "registry":self.foreign_registry.identity, "value_hash":digest(encoded_result),
                               "verified_provenance":False, "opaque_external_effects":True}
                    self.store.db.execute("INSERT INTO g_provider_receipts VALUES (?,?,?)", (self.run_id, address, canonical(receipt)))
                self._note_committed_output(size)
        except Exception as exc:
            raise Diagnostic("E_EFFECT_UNCERTAIN", "Foreign invocation lacks a committed valid observation; intent retained") from exc
        self.fault("after_commit", address)
        return result

    def _derive(self, artifact, address, declared, cancellation, *, child=False, op="derive", args=None):
        """One model call: `derive` (text result) or a typed derive (`op` in TYPED_DERIVE, with its
        `args`); the intent, retry-at-restart, receipt and replay mechanics are the same."""
        args = [artifact] if args is None else args
        caps = self.child_capabilities if child else self.capabilities
        self._admit(op, args, declared, caps)
        with self.store.transaction():
            saved, result = self._saved(address, op, args)
            if saved:
                return result
            old = self.store.db.execute("SELECT identity FROM g_intents WHERE run=? AND address=?", (self.run_id, address)).fetchone()
            source = self.store.load(handle(artifact, "Artifact<Text>"))
            # BEGIN IMMEDIATE serializes this admission and the reservation across
            # independent processes. A startup snapshot/local lock is not sufficient.
            if old:
                # Retry at restart (owner, 2026-11-04): a model call's only side effect is its
                # spend, so an intent without a receipt is re-issued by a later run once the
                # process that issued it is gone, each attempt counted against the call budget.
                # A kill between response and commit can cost one duplicated call and nothing
                # else. While the holder is alive its call is never duplicated: a second runner
                # stops here as before. Foreign calls keep at-most-once (`_foreign`); reconciling
                # first (`reconcile`) supplies an observed receipt instead of a retry.
                try:
                    base = json.loads(old["identity"])
                    holder = base.get("holder")
                    markers = [json.loads(row["identity"]) for row in self.store.db.execute(
                        "SELECT identity FROM g_intents WHERE run=? AND address LIKE ? ORDER BY rowid", (self.run_id, address + "/retry/%"))]
                    if markers:
                        holder = markers[-1].get("holder")
                except (ValueError, TypeError, AttributeError) as exc:
                    raise Diagnostic("E_JOURNAL", "Malformed intent") from exc
                if holder_alive(holder):
                    raise Diagnostic("E_EFFECT_UNCERTAIN", "External intent has no receipt and its runner may be alive; no retry")
                # A detached call that answered, or is still running in its worker, is not
                # re-issued: the loop below commits its row (or waits for it). Nothing is lost
                # to the kill and nothing is duplicated; the budget was charged with the intent.
                if self.detached and self._row_settles(self._call_row(self._call_key(address, len(markers) + 1))):
                    pass
                else:
                    # The holder is judged before the budget, as the binary does (review finding 3).
                    if self._calls_reserved(self.store, self.run_id) >= self.budget.max_calls:
                        raise Diagnostic("E_BUDGET", "Durable run model-call budget exhausted")
                    self.budget.charge_call(cancellation)
                    attempt = len(markers) + 2
                    marker = {"kind": "retry", "of": address, "attempt": attempt, "holder": self.holder}
                    self.store.db.execute("INSERT INTO g_intents VALUES (?,?,?)", (self.run_id, retry_address(address, attempt), canonical(marker)))
            else:
                if self._calls_reserved(self.store, self.run_id) >= self.budget.max_calls:
                    raise Diagnostic("E_BUDGET", "Durable run model-call budget exhausted")
                self.budget.charge_call(cancellation)
                intent_json = self._derive_intent_canonical(address, op, args, artifact["id"])
                self.store.db.execute("INSERT INTO g_intents VALUES (?,?,?)", (self.run_id, address, intent_json))
        self.fault("after_intent", address)
        untyped = op in {"derive", "derive_try"}
        prompt = source["text"] + ("" if untyped else shape_tail(op, args))
        shaped = None
        terminal_fault = None
        faults = 0
        attempt = 0
        # `attempt` counts answers that were judged, never provider faults (review of 2026-11-05,
        # finding 1: a `for` loop advanced it on a fault, so faults ate invalid-answer slots on
        # this engine only and an untyped call with no slots left could reach the commit with no
        # response at all).
        reason = None
        # Exits by `break` (an answer accepted, or the last rejected one) or by a raised
        # diagnostic; the bound is applied where `attempt` moves (review 3, F1).
        while True:
            fault_code = None
            try:
                try:
                    response = self._call(prompt, address, None if untyped else shape_schema(op, args), cancellation)
                except Diagnostic as exc:
                    # B2 step 1 (2026-11-04): a provider failure before any response (exit, timeout,
                    # malformed output) is re-issued in this process up to the budget's bound, each
                    # attempt journaled as a `provider-fault` marker and counted against the call
                    # budget, so a transient fault costs no restart and no child is made terminal by
                    # it. Anything after a response stays uncertain and is handled at restart.
                    if not exc.code.startswith("E_PROVIDER_"):
                        raise
                    if faults >= self.budget.max_provider_faults:
                        if op == "derive_try":
                            terminal_fault = exc.code
                        else:
                            raise
                    else:
                        fault_code = exc.code
                else:
                    if not isinstance(response, ProviderResult):
                        raise Diagnostic("E_PROVIDER_RESULT", "Adapter must return ProviderResult")
                    validate_text(response.text)
                    self.fault("after_response", address)
            except Exception as exc:
                raise Diagnostic("E_EFFECT_UNCERTAIN", "External call lacks a committed valid receipt; intent retained, retried on the next run") from exc
            if terminal_fault is not None:
                break
            if fault_code is not None:
                # Journaled outside the uncertainty wrapper so a refused budget is E_BUDGET on both
                # engines (review 2, F1).
                faults += 1
                self._journal_marker(address, "provider-fault", reason=fault_code, cancellation=cancellation)
                continue
            if untyped:
                break
            try:
                shaped = ("Ok", shape_value(op, args, response.text))
                break
            except ShapeError as rejected:
                shaped = ("Err", "E_MODEL_SHAPE")
                reason = str(rejected)
                attempt += 1
                if attempt > self.budget.max_invalid_answers:
                    # The last rejected answer is not re-issued, so it is no marker: the receipt
                    # records it (`shape`, `reason`, `answer_artifact`) and the call ends Err
                    # without touching the budget (review 2, F5: a charged final marker could
                    # strand a run at the budget edge with the answer already received).
                    break
                # A rejected answer that will be re-issued is journaled, charged and re-issued.
                self._journal_marker(address, "invalid-answer", reason=reason, cancellation=cancellation,
                                     text=kept_text(response.text))
        if terminal_fault is not None:
            with self.store.lock:
                with self.store.transaction():
                    saved, _ = self._saved(address, op, args)
                    if saved:
                        raise Diagnostic("E_RECONCILE_CONFLICT", "Intent was reconciled while provider was running")
                    result = failure("Artifact<Text>", terminal_fault)
                    self._save(address, op, args, result)
                    receipt = {"shape": "Err", "reason": terminal_fault, "fault_attempts": faults + 1}
                    self.store.db.execute("INSERT INTO g_provider_receipts VALUES (?,?,?)", (self.run_id, address, canonical(receipt)))
            self.fault("after_commit", address)
            return result
        try:
            output_size = len(response.text.encode("utf-8"))
            with self.store.lock:
                with self.store.transaction():
                    # A concurrent explicit reconciliation must not overwrite the observation.
                    saved, existing = self._saved(address, op, args)
                    if saved:
                        raise Diagnostic("E_RECONCILE_CONFLICT", "Intent was reconciled while provider was running")
                    if self._committed_output_bytes() + output_size > self.budget.max_output:
                        raise Diagnostic("E_BUDGET", "Durable run output budget exhausted")
                    self.budget.charge_output(output_size, cancellation)
                    ref = self.store.put(response.text, [artifact["id"]])
                    if op == "derive":
                        result = opaque("Artifact<Text>", ref)
                    elif op == "derive_try":
                        result = outcome("Artifact<Text>", True, opaque("Artifact<Text>", ref))
                    elif op == "derive_typed":
                        result = outcome(args[1]["type"], shaped[0] == "Ok", shaped[1])
                    else:
                        result = outcome(SIGNATURES[op][1][len("Outcome<"):-1], shaped[0] == "Ok", shaped[1])
                    self._save(address, op, args, result)
                    receipt = dict(response.receipt) if isinstance(response.receipt, dict) else {"observation": response.receipt}
                    if op == "derive_try":
                        receipt["answer_artifact"] = ref
                        receipt["shape"] = "Ok"
                    elif op != "derive":
                        receipt["answer_artifact"] = ref
                        receipt["shape"] = shaped[0]
                        if shaped[0] == "Err":
                            receipt["reason"] = reason
                    self.store.db.execute("INSERT INTO g_provider_receipts VALUES (?,?,?)", (self.run_id, address, canonical(receipt)))
                self._note_committed_output(output_size)
        except Exception as exc:
            if isinstance(exc, Diagnostic) and exc.code == "E_RECONCILE_CONFLICT":
                raise
            # The external invocation already happened. Failed output admission or
            # receipt persistence must retain its original uncertain intent.
            raise Diagnostic("E_EFFECT_UNCERTAIN", "External response could not be committed within host limits; intent retained, retried on the next run") from exc
        self.fault("after_commit", address)
        return result

    def _spawn(self, artifact, address, declared):
        identifier = self.run_id + ":" + digest(address)
        with self.store.transaction():
            saved, result = self._saved(address, "spawn_derive", [artifact])
            self.store.load(handle(artifact, "Artifact<Text>"))
            if not saved:
                result = opaque("Child<Artifact<Text>>", identifier)
                self.store.db.execute("INSERT INTO g_children VALUES (?,?,?,'active')", (self.run_id, identifier, artifact["id"]))
                self._save(address, "spawn_derive", [artifact], result)
            row = self.store.db.execute("SELECT * FROM g_children WHERE run=? AND id=?", (self.run_id, identifier)).fetchone()
            if not row or row["source"] != artifact["id"]:
                raise Diagnostic("E_JOURNAL", "Missing/mismatched structured child")
            # A recorded failed await is terminal too. It may have failed before
            # creating an intent; replay must not accidentally launch it later.
            terminal = self.store.db.execute(
                "SELECT result FROM g_events WHERE run=? AND op='await_derive' AND input_hash=?",
                (self.run_id, digest(canonical([result])))).fetchall()
            if len(terminal) > 1:
                raise Diagnostic("E_JOURNAL", "Child has multiple consuming await receipts")
            terminal_result = None
            if terminal:
                try:
                    terminal_result = json.loads(terminal[0]["result"])
                except ValueError as exc:
                    raise Diagnostic("E_JOURNAL", "Malformed child terminal receipt") from exc
                self._validate_result("await_derive", terminal_result)
        self.child_operations[identifier] = (artifact, frozenset(declared))
        if identifier not in self.group.children:
            def operation(token):
                if row["state"] == "cancelled":
                    raise Diagnostic("E_CANCELLED", "Child was durably cancelled")
                if terminal_result is not None:
                    if terminal_result["tag"] == "Err":
                        raise Diagnostic(terminal_result["values"][0], "Recorded child failure")
                    self._admit("derive", [artifact], declared, self.child_capabilities)
                    return terminal_result["values"][0]
                return self._derive(artifact, address + "/child", declared, token, child=True)
            self.group.spawn(identifier, operation)
            self.fault("after_spawn", address)
        return result

    def _child(self, op, args, address):
        identifier = handle(args[0], "Child<Artifact<Text>>")
        # Consumption happens even when replay returns an old await/cancel receipt.
        child = self.group._get(identifier)
        if child.consumed:
            raise Diagnostic("E_CHILD_CONSUMED", "Child handle already consumed")
        with self.store.transaction():
            saved, result = self._saved(address, op, args)
            if saved:
                if op == "await_derive" and result["tag"] == "Ok":
                    artifact, declared = self.child_operations[identifier]
                    # Do not race an asynchronous future's admission: authority
                    # must hold synchronously at the recorded value's use boundary.
                    self._admit("derive", [artifact], declared, self.child_capabilities)
                    self.store.load(handle(artifact, "Artifact<Text>"))
                child.consumed = True
                return result
            if op == "cancel_child":
                self.store.db.execute("UPDATE g_children SET state='cancelled' WHERE run=? AND id=?", (self.run_id, identifier))
        if op == "cancel_child":
            self.group.cancel_child(identifier)
            result = None
        else:
            try:
                result = outcome("Artifact<Text>", True, self.group.await_child(identifier))
            except Diagnostic as exc:
                result = failure("Artifact<Text>", exc.code)
        with self.store.transaction():
            self._save(address, op, args, result)
        return result

    def _local(self, op, args, address, declared):
        if op == "remember":
            return opaque("Artifact<Text>", self.store.put(args[0]))
        if op == "artifact_text":
            return self.store.load(handle(args[0], "Artifact<Text>"))["text"]
        if op == "compact":
            ref = handle(args[0], "Artifact<Text>"); self.store.load(ref)
            return opaque("Recovery<Text>", ref)
        if op == "compact_summary":
            ref = handle(args[0], "Artifact<Text>")
            max_chars = args[1]
            if max_chars < 0:
                raise Diagnostic("E_ARGUMENT", "compact_summary requires nonnegative max_chars")
            body = self.store.load(ref)["text"]
            total = len(body)
            kept = min(total, max_chars)
            preview = body[:kept]
            ellipsis = "..." if total > kept else ""
            summary = f"[primordial:compacted source={ref} chars={kept}/{total}] {preview}{ellipsis}"
            return opaque("Artifact<Text>", self.store.put(summary, [ref]))
        if op == "recover":
            ref = handle(args[0], "Recovery<Text>")
            try:
                self.store.load(ref)
                return outcome("Artifact<Text>", True, opaque("Artifact<Text>", ref))
            except Diagnostic as exc:
                return failure("Artifact<Text>", exc.code)
        if op == "recovery_state":
            ref = handle(args[0], "Recovery<Text>")
            try:
                self.store.load(ref)
                return state_value("Known", "Recoverable", "Allowed")
            except Diagnostic as exc:
                k = "Invalid" if exc.code == "E_INTEGRITY" else "Unknown"
                return state_value(k, "Missing", "Allowed")
        if op == "publish":
            ref = handle(args[0], "Artifact<Text>"); body = self.store.load(ref)
            self.store.db.execute("INSERT INTO g_outbox VALUES (?,?,?,?)", (self.run_id, address, ref, body["text"]))
            return opaque("Receipt", digest(canonical([self.run_id, address, ref])))
        if op == "checkpoint":
            if any(not c.consumed for c in self.group.children.values()):
                raise Diagnostic("E_CHILD_UNJOINED", "Join/cancel children before checkpoint")
            return None
        if op == "read_text":
            try:
                raw = self.capabilities.read_file(args[0], declared)
                if len(raw) > 1024 * 1024:
                    return failure("Text", "E_LIMIT")
                return outcome("Text", True, raw.decode("utf-8"))
            except (OSError, UnicodeError):
                return failure("Text", "E_FILE_READ")
        if op.startswith("state_"):
            key = args[0]
            if op == "state_observe":
                allowed = self.capabilities.grants.get("state.read", frozenset())
                if "*" not in allowed and key not in allowed:
                    return state_value("Unknown", "Missing", "Withheld")
                present = self.store.db.execute("SELECT 1 FROM g_state WHERE key=?", (key,)).fetchone() is not None
                return state_value("Known", "Resident", "Allowed") if present else state_value("Unknown", "Missing", "Allowed")
            row = self.store.db.execute("SELECT * FROM g_state WHERE key=?", (key,)).fetchone()
            version = row["version"] if row else 0
            if op == "state_version": return version
            if op == "state_get": return outcome("Text", True, row["value"]) if row else failure("Text", "E_STATE_MISSING")
            if args[2] != version or args[2] < 0:
                raise Diagnostic("E_VERSION_CONFLICT", "State version differs from expected version")
            if version == 2**63 - 1:
                raise Diagnostic("E_OVERFLOW", "State version exhausted")
            self.store.db.execute("INSERT INTO g_state VALUES (?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value,version=excluded.version", (key, args[1], version + 1))
            return version + 1
        if op.startswith("mailbox_"):
            name = args[0]
            effect = {"mailbox_version":"mailbox.read", "mailbox_send":"mailbox.send", "mailbox_receive":"mailbox.receive"}[op]
            capacity = self.capabilities.mailbox_capacity(name, effect, declared)
            if op == "mailbox_version": return self.mailboxes.version(name, capacity)
            if op == "mailbox_send": return self.mailboxes.send(name, capacity, args[1], handle(args[2], "Artifact<Text>"), args[3])
            ref = self.mailboxes.receive(name, capacity, args[1])
            return outcome("Artifact<Text>", True, opaque("Artifact<Text>", ref)) if ref else failure("Artifact<Text>", "E_MAILBOX_EMPTY")
        raise Diagnostic("E_INTRINSIC", "Unimplemented intrinsic")

    def finish(self, result):
        if any(not c.consumed for c in self.group.children.values()):
            raise Diagnostic("E_CHILD_UNJOINED", "Task returned without joining/cancelling child")
        with self.store.transaction():
            self._validate_refs(result)
            old = self.store.db.execute("SELECT result FROM g_runs WHERE id=?", (self.run_id,)).fetchone()[0]
            encoded = canonical(result)
            if old is not None and old != encoded:
                raise Diagnostic("E_REPLAY_RESULT", "Replayed task returned a different result")
            self.store.db.execute("UPDATE g_runs SET result=? WHERE id=?", (encoded, self.run_id))
        return result

    def close(self):
        self.group.close()
        with _LIVE_HOSTS_LOCK:
            _LIVE_HOSTS.discard(self.holder["token"])


def read_only_uri(path):
    """mode=ro on the real path, which creates nothing; plus immutable=1 for a WAL-mode store with no live
    WAL index (trace.no_live_wal_index: header says WAL, no -shm, no or an empty -wal), so that reading it
    creates no -wal/-shm and succeeds on a system SQLite that refuses a plain read-only open of such a
    store (durable_policy_revalidation_r2 W1). A missing file or a symlink loop is left to sqlite3 to refuse."""
    from .trace import no_live_wal_index  # lazy: trace imports this package's runtime
    uri = resolve_path(path).as_uri() + "?mode=ro"
    return uri + "&immutable=1" if no_live_wal_index(path) else uri


def run_exists(path, run_id):
    """Read-only: does this store already hold a g_runs identity row for run_id?

    A missing file, a file without a g_runs table, or no row all mean the run would be
    minted. Nothing is created: the connection is mode=ro on the real path (read_only_uri).
    """
    path = Path(path)
    if not path.is_file():
        return False
    db = sqlite3.connect(read_only_uri(path), uri=True, timeout=10)
    try:
        if db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='g_runs'").fetchone() is None:
            return False
        return db.execute("SELECT 1 FROM g_runs WHERE id=?", (run_id,)).fetchone() is not None
    finally:
        db.close()


def execute_general(program, inputs, path, run_id, capabilities, *, entry="main", adapter=None,
                    budget=None, cancellation=None, fault=None, child_grants=None, fuel=100000, depth_limit=256,
                    foreign_registry=None, allow_new_identity=True, detached_calls=False):
    from .general import evaluate
    from .general.evaluator import validate_inputs
    adapter = adapter or OfflineProvider()
    if not isinstance(adapter.identity, str) or not adapter.identity:
        raise Diagnostic("E_ADAPTER", "Adapter requires stable identity")
    identity = {"semantics": SEMANTICS, "closure_hash": program.closure_hash,
                "inputs": inputs, "entry": entry, "adapter": adapter.identity}
    if foreign_registry is not None:
        foreign_registry.validate_program(program)
        identity["foreign_registry"] = foreign_registry.identity
    # Check declared names before opening a store; per-resource admission occurs at use.
    # General checker owns lookup and transitive effect checking.
    name = entry if "::" in entry else program.entry_module + "::" + entry
    declaration = program.functions.get(name)
    if declaration is None:
        raise Diagnostic("E_ENTRY", "Unknown general entry")
    missing = declaration.effects - capabilities.grants.keys()
    if missing:
        raise Diagnostic("E_PERMISSION", "Host has not granted: " + ", ".join(sorted(missing)))
    # Every argument is validated before the store is opened, so a rejected run leaves
    # no file and no identity row (native_revalidation_r1 O1; typed inputs per
    # durable_policy_scrutiny_r1 N3). Same predicates and messages as the evaluator,
    # which checks again when it starts.
    validate_inputs(program, entry, inputs)
    if not isinstance(run_id, str) or not RUN_ID.fullmatch(run_id):
        raise Diagnostic("E_RUN_ID", "Invalid run identity")
    if type(fuel) is not int or fuel <= 0 or type(depth_limit) is not int or not 1 <= depth_limit <= 256:
        raise Diagnostic("E_BUDGET", "Positive fuel and depth1..256 required")
    if not allow_new_identity and not run_exists(path, run_id):
        raise Diagnostic("E_LOCK_REQUIRED", "A new durable run identity requires --lock with a verified lockfile; "
                         "run " + run_id + " does not exist in this store and nothing was created")
    store = GeneralStore(path)
    host = None
    try:
        host = DurableHost(store, run_id, identity, capabilities, adapter, budget, cancellation,
                           fault=fault, child_grants=child_grants, foreign_registry=foreign_registry, detached_calls=detached_calls)
        try:
            result = evaluate(program, entry=entry, inputs=inputs, host=host, budget=fuel, depth_limit=depth_limit)
            host.finish(result)
            return {"status": "complete", "run_id": run_id, "result": result, "semantics": SEMANTICS}
        except Pause:
            return {"status": "paused", "run_id": run_id, "result": None, "semantics": SEMANTICS}
    finally:
        if host: host.close()
        store.close()


@dataclass(frozen=True)
class ReceiptAuthority:
    kind: str
    authority: str


def verify_operator_attestation(receipt):
    """Validate attestation shape/binding, not the operator's truthfulness.

    This is only callable from the trusted host. It is explicitly weaker than
    an authenticated provider receipt and never removes provider uncertainty.
    """
    evidence = receipt.get("evidence")
    fields = {"kind", "authority", "statement", "observed_output_sha256"}
    if (not isinstance(evidence, dict) or set(evidence) != fields
            or evidence["kind"] != "operator-observation"
            or not isinstance(evidence["authority"], str) or not evidence["authority"].strip()
            or not isinstance(evidence["statement"], str) or not evidence["statement"].strip()
            or evidence["observed_output_sha256"] != digest(receipt["text"])):
        raise Diagnostic("E_ATTESTATION", "Attestation needs named operator, observation statement and matching output digest")
    return ReceiptAuthority("operator-attestation", evidence["authority"])


def reconcile(path, run_id, address, receipt, *, verify_receipt=None):
    """Explicit trusted-host adjudication. No default verifier, no source intrinsic.

    An actual provider lookup verifier or explicit human attestation must validate
    receipt provenance. This function checks all bindings but cannot infer truth.
    """
    if verify_receipt is None:
        raise Diagnostic("E_RECONCILE_UNSUPPORTED", "No authoritative receipt verifier; remains uncertain")
    required = {"receipt_id", "intent", "text", "evidence"}
    if not isinstance(receipt, dict) or set(receipt) != required or not isinstance(receipt["receipt_id"], str) or not receipt["receipt_id"] or not receipt["evidence"]:
        raise Diagnostic("E_RECEIPT", "Incomplete reconciliation evidence")
    validate_text(receipt["text"])
    store = GeneralStore(path)
    try:
        with store.transaction():
            if is_retry_marker(address):
                raise Diagnostic("E_RECEIPT_IDENTITY", "A retry marker is not an intent")
            row = store.db.execute("SELECT identity FROM g_intents WHERE run=? AND address=?", (run_id, address)).fetchone()
            if row is None or json.loads(row[0]) != receipt["intent"]:
                raise Diagnostic("E_RECEIPT_IDENTITY", "Receipt does not bind this original intent")
            if store.db.execute("SELECT 1 FROM g_events WHERE run=? AND address=?", (run_id,address)).fetchone():
                raise Diagnostic("E_RECEIPT_REUSE", "Intent already completed")
            if store.db.execute("SELECT 1 FROM g_reconciliations WHERE receipt_id=?", (receipt["receipt_id"],)).fetchone():
                raise Diagnostic("E_RECEIPT_REUSE", "Receipt was already used")
            if receipt["intent"].get("kind") == "foreign":
                raise Diagnostic("E_RECONCILE_UNSUPPORTED", "Foreign ABI has no authoritative reconciliation adapter")
            verdict = verify_receipt(receipt)
            if (not isinstance(verdict, ReceiptAuthority) or verdict.kind not in {"provider-receipt", "operator-attestation"}
                    or not isinstance(verdict.authority, str) or not verdict.authority):
                raise Diagnostic("E_RECEIPT_UNVERIFIED", "Receipt authority did not provide an explicit verified verdict")
            evidence_record = {"receipt": receipt, "authority_kind": verdict.kind, "authority": verdict.authority,
                               "provider_verified": verdict.kind == "provider-receipt"}
            ref = store.put(receipt["text"], [receipt["intent"]["source"]])
            result = opaque("Artifact<Text>", ref)
            store.db.execute("INSERT INTO g_reconciliations VALUES (?,?,?,?)", (receipt["receipt_id"],run_id,address,canonical(evidence_record)))
            store.db.execute("INSERT INTO g_events VALUES (?,?,?,?,?)", (run_id,address,"derive",receipt["intent"]["input_hash"],canonical(result)))
            return {"status":"reconciled" if verdict.kind == "provider-receipt" else "attested",
                    "authority_kind":verdict.kind,"provider_verified":verdict.kind == "provider-receipt",
                    "run_id":run_id,"address":address,"result":result}
    finally:
        store.close()


def inspect_general(path, run_id):
    # resolve_path (in read_only_uri): a symlink loop is OSError on every supported Python (the CLI maps it to E_HOST_IO).
    db = sqlite3.connect(read_only_uri(path), uri=True)
    db.row_factory = sqlite3.Row
    try:
        db.execute("BEGIN")
        if db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
            raise Diagnostic("E_STORE_SCHEMA", "Expected general schema2 store")
        check_declared_meta(db, FORMAT, SEMANTICS)
        row = db.execute("SELECT * FROM g_runs WHERE id=?", (run_id,)).fetchone()
        if not row: raise Diagnostic("E_RUN_MISSING", "No general run")
        result = {"run": dict(row)}
        for table in ("g_events", "g_intents", "g_provider_receipts", "g_reconciliations", "g_outbox", "g_children"):
            result[table[2:]] = [dict(x) for x in db.execute(f"SELECT * FROM {table} WHERE run=?", (run_id,))]
        # Retry markers (`<address>/retry/<n>`) count against the budget but are not intents.
        result["retries"] = [x for x in result["intents"] if is_retry_marker(x["address"])]
        result["intents"] = [x for x in result["intents"] if not is_retry_marker(x["address"])]
        completed = {x["address"] for x in result["events"]}
        result["uncertain"] = [x["address"] for x in result["intents"] if x["address"] not in completed]
        attested = [x["address"] for x in result["reconciliations"]
                    if json.loads(x["evidence"]).get("authority_kind") == "operator-attestation"]
        result["provider_uncertain"] = sorted(set(result["uncertain"] + attested))
        return result
    finally:
        db.close()
