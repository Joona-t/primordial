# SPDX-License-Identifier: AGPL-3.0-or-later
"""Versioned durable host for the general language; schema2 is separate from v0.1."""
from contextlib import contextmanager
from dataclasses import dataclass
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from .frontend import Diagnostic
from .runtime import Store, canonical, digest, validate_text, REF, RUN_ID, check_declared_meta
from .capabilities import Capabilities  # noqa: F401
from .general.checker import resolve_path
from .concurrency import Budget, Cancellation, TaskGroup
from .providers import OfflineProvider, ProviderPool, ProviderResult, validate_role_name
from .mailbox import Mailboxes
from .board import BOARD_DDL, Boards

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
    "derive_on": (("Text", "Artifact<Text>"), "Artifact<Text>", {"store.read", "store.write", "model.call"}),
    "derive_try_on": (("Text", "Artifact<Text>"), "Outcome<Artifact<Text>>", {"store.read", "store.write", "model.call"}),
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
    "board_seq": (("Text",), "I64", {"board.read"}),
    "board_observe": (("Text",), "State", {"board.read"}),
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
    T = Type("T")
    TEXT = Type("Text")
    I64 = Type("I64")
    UNIT = Type("Unit")
    ART = Type("Artifact", (TEXT,))
    OUT = lambda x: Type("Outcome", (x,))
    LST = lambda x: Type("List", (x,))
    CHILD = lambda x: Type("Child", (x,))
    ENTRY = lambda x: Type("BoardEntry", (x,))
    READY = lambda x: Type("ReadyChild", (x,))
    model_effs = frozenset({"store.read", "store.write", "model.call"})
    result["derive_typed"] = Intrinsic("derive_typed", (ART,), OUT(T), model_effs, ("T",))
    result["derive_typed_on"] = Intrinsic("derive_typed_on", (TEXT, ART), OUT(T), model_effs, ("T",))
    result["board_post"] = Intrinsic("board_post", (TEXT, TEXT, TEXT, T), I64, frozenset({"board.write"}), ("T",))
    result["board_read"] = Intrinsic("board_read", (TEXT, I64, I64), LST(ENTRY(T)), frozenset({"board.read"}), ("T",))
    result["board_wait"] = Intrinsic("board_wait", (TEXT, I64, I64), OUT(LST(ENTRY(T))), frozenset({"board.read"}), ("T",))
    result["await_child"] = Intrinsic("await_child", (CHILD(T),), OUT(T), frozenset({"task.join"}), ("T",))
    result["await_all"] = Intrinsic("await_all", (LST(CHILD(T)),), LST(OUT(T)), frozenset({"task.join"}), ("T",))
    result["await_any"] = Intrinsic("await_any", (LST(CHILD(T)),), OUT(READY(T)), frozenset({"task.join"}), ("T",))
    result["cancel_task"] = Intrinsic("cancel_task", (CHILD(T),), UNIT, frozenset({"task.cancel"}), ("T",))
    result["cancel_all"] = Intrinsic("cancel_all", (LST(CHILD(T)),), UNIT, frozenset({"task.cancel"}), ("T",))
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
TYPED_DERIVE = ("derive_i64", "derive_bool", "derive_choice", "derive_typed", "derive_typed_on")
ROLE_DERIVE_OPS = frozenset({"derive_on", "derive_try_on", "derive_typed_on"})
GENERIC_BOARD_OPS = frozenset({"board_post", "board_read", "board_wait"})
GENERIC_CHILD_OPS = frozenset({"await_child", "await_all", "await_any", "cancel_task", "cancel_all"})
DURABLE_OPAQUE_TYPES = frozenset({"Artifact<Text>", "Recovery<Text>", "Receipt"})
MAX_CHILD_TREE_DEPTH = 8
MAX_INVALID = 2  # default re-issues of a typed model call whose answer did not validate (Budget.invalid_answers)
MAX_PROVIDER_FAULT = 2  # default in-process re-issues of a model call whose provider failed before any response (Budget.provider_faults)
INVALID_TEXT_KEPT = 4096  # bytes of a rejected answer kept in its marker row


class ShapeError(ValueError):
    """A model answer that does not have the declared shape."""


def validate_type_spec(spec, *, allow_durable_handles=False):
    """Validate a canonical TypeSpec JSON descriptor."""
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
        if allow_durable_handles and isinstance(node, dict) and set(node) == {"opaque"} and node["opaque"] in DURABLE_OPAQUE_TYPES:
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


def decode_typed_value(raw, node, defs, depth=0, *, canonical_only=False, allow_durable_handles=False):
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
    if isinstance(node, dict) and "opaque" in node:
        if not allow_durable_handles:
            raise ShapeError("opaque handle not allowed")
        kind = node["opaque"]
        if not isinstance(raw, dict) or set(raw) != {"$opaque", "id"} or raw.get("$opaque") != kind or not isinstance(raw.get("id"), str):
            raise ShapeError("expected opaque " + str(kind))
        if kind in {"Artifact<Text>", "Recovery<Text>"} and not REF.fullmatch(raw["id"]):
            raise ShapeError("malformed opaque reference")
        return raw
    if "list" in node:
        if not isinstance(raw, list):
            raise ShapeError("expected List array")
        if len(raw) > 1000000:
            raise ShapeError("List exceeds 1000000 values")
        elem = node["list"]
        return [decode_typed_value(item, elem, defs, depth + 1, canonical_only=canonical_only, allow_durable_handles=allow_durable_handles) for item in raw]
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
            fn: decode_typed_value(fields_obj[fn], ft, defs, depth + 1, canonical_only=canonical_only, allow_durable_handles=allow_durable_handles)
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
    decoded = [decode_typed_value(v, pt, defs, depth + 1, canonical_only=canonical_only, allow_durable_handles=allow_durable_handles) for v, pt in zip(vals, variants[tag])]
    return {"$type": name, "tag": tag, "values": decoded}


def shape_tail(op, args):
    """The sentence the runtime appends to a typed model call's prompt; documented in SPEC-v1."""
    if op == "derive_i64":
        return "\n\nReply with a single integer and nothing else."
    if op == "derive_bool":
        return "\n\nReply with exactly true or false and nothing else."
    if op in {"derive_typed", "derive_typed_on"}:
        return "\n\nReply with JSON matching this schema and nothing else: " + canonical(shape_schema(op, args))
    return "\n\nReply with exactly one of these words and nothing else: " + ", ".join(args[1]) + "."


def shape_schema(op, args):
    """The JSON schema a typed call hands the provider: one object with an `answer` member."""
    if op == "derive_typed":
        return type_spec_to_schema(args[1])
    if op == "derive_typed_on":
        return type_spec_to_schema(args[2])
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
    if op in {"derive_typed", "derive_typed_on"}:
        spec = args[2] if op == "derive_typed_on" else args[1]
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


def acquire_holder_lock(store_path, token):
    """Acquire an exclusive non-blocking OS kernel `flock` lease on
    `<store_parent>/.primordial_locks/<token>.lock` (mode 0700 dir, 0600 file)."""
    store_abs = Path(os.path.abspath(store_path))
    locks_dir = store_abs.parent / ".primordial_locks"
    locks_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock_path = locks_dir / f"{token}.lock"
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BaseException:
        os.close(fd)
        raise
    return os.fdopen(fd, "r+b"), str(lock_path)


def release_holder_lock(lock_file, lock_path):
    """Unlink the lease path and release the open kernel `flock` handle on clean close."""
    if lock_path is not None:
        try:
            os.unlink(lock_path)
        except OSError:
            pass
    if lock_file is not None:
        try:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        try:
            lock_file.close()
        except OSError:
            pass


def _contains_child_value(value):
    if isinstance(value, dict):
        op = value.get("$opaque")
        if isinstance(op, str) and op.startswith("Child<"):
            return True
        return any(_contains_child_value(v) for v in value.values())
    if isinstance(value, list):
        return any(_contains_child_value(v) for v in value)
    return False


def _probe_lock_file_alive(lock_file, pid=None):
    """Probe whether another process holds an exclusive OS kernel `flock` on `lock_file`.
    ENOENT -> always fall back to `kill(pid, 0)` when `pid` is provided (closing single-file
    unlink bypass while the holder process is still alive); EWOULDBLOCK/EAGAIN -> True;
    lock acquired -> unlock+close -> False."""
    try:
        fd = os.open(lock_file, os.O_RDONLY)
    except FileNotFoundError:
        if pid is not None:
            try:
                os.kill(pid, 0)
                return True
            except ProcessLookupError:
                return False
            except (PermissionError, OverflowError):
                return True
        return False
    except OSError:
        return True
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return True
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        except OSError as exc:
            if exc.errno in (errno.EWOULDBLOCK, errno.EAGAIN):
                return True
            return True
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        except OSError:
            pass
        return False
    finally:
        os.close(fd)


def holder_alive(holder):
    """Liveness of the host that issued an intent, on this host machine (pids are local; a
    store on a shared filesystem is not a supported deployment). Holders with a `lock_file`
    prove liveness via an OS kernel `flock` lease (immune to OS PID reuse); legacy holders
    lacking `lock_file` fall back to `kill(pid, 0)`. An existing process the caller may not
    signal counts as alive; a malformed holder is never retried."""
    if not isinstance(holder, dict) or type(holder.get("pid")) is not int or holder["pid"] <= 0 or not isinstance(holder.get("token"), str):
        return True
    if holder["pid"] > 2**31 - 1:
        return True  # not a pid this platform can express: alive, never retried (both engines)
    if "lock_file" in holder:
        lock_file = holder["lock_file"]
        if not isinstance(lock_file, str) or not lock_file or "\x00" in lock_file:
            return True
        if holder["pid"] == os.getpid():
            with _LIVE_HOSTS_LOCK:
                if holder["token"] in _LIVE_HOSTS:
                    return True
            return _probe_lock_file_alive(lock_file, None)
        return _probe_lock_file_alive(lock_file, holder["pid"])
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
    def __init__(self, path, *, enable_boards=False):
        path = Path(path)
        self.path = path  # the detached call worker opens the store by path
        fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
        try:
            is_new = os.fstat(fd).st_size == 0
        finally:
            os.close(fd)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, isolation_level=None, timeout=10, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        try:
            if is_new:
                self.db.execute("PRAGMA journal_mode=DELETE")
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
                    if enable_boards:
                        for ddl in BOARD_DDL:
                            self.db.execute(ddl)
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
                 cancellation=None, *, fault=None, child_grants=None, foreign_registry=None,
                 detached_calls=False, max_concurrency=8, program=None, fuel=100000,
                 depth_limit=256, boards=None, child_depth=0, is_child=False,
                 _shared_state=None):
        self.is_child = bool(is_child)
        self.child_depth = int(child_depth)
        self.max_concurrency = max_concurrency
        self.program = program
        self.fuel = fuel
        self.depth_limit = depth_limit
        self.store, self.run_id, self.identity = store, run_id, identity
        self.capabilities = capabilities
        self.foreign_registry = foreign_registry
        self.child_capabilities = capabilities.delegate(child_grants) if child_grants is not None else capabilities
        self.pool = adapter if isinstance(adapter, ProviderPool) else ProviderPool.from_single(adapter or OfflineProvider())
        self.adapter = self.pool
        self.detached = bool(detached_calls)
        self._lock_file = None
        self._lock_path = None
        if not isinstance(run_id, str) or not RUN_ID.fullmatch(run_id):
            raise Diagnostic("E_RUN_ID", "Invalid run identity")
        if not self.is_child:
            capabilities.validate_profiles()
            if self.detached and not self.pool.has_live_provider():
                raise Diagnostic("E_ARGUMENT", "--detached-calls requires a live provider")
            token = uuid.uuid4().hex
            self._lock_file, self._lock_path = acquire_holder_lock(self.store.path, token)
            self.holder = {"pid": os.getpid(), "token": token, "lock_file": self._lock_path}
            with _LIVE_HOSTS_LOCK:
                _LIVE_HOSTS.add(token)
            self._results_lock = threading.Lock()
            self._results_box = [None]
            self._committed_cache_box = [None]
            self.boards = boards if boards is not None else Boards(store)
        else:
            self.holder = _shared_state["holder"]
            self._results_lock = _shared_state["results_lock"]
            self._results_box = _shared_state["results_box"]
            self._committed_cache_box = _shared_state["committed_cache_box"]
            self.boards = _shared_state["boards"]
        self.budget, self.cancellation = budget or Budget(), cancellation or Cancellation()
        if not self.is_child:
            self._budget_scopes = [(None, self.budget.max_calls, self.budget.max_output)]
        else:
            self._budget_scopes = list(_shared_state["budget_scopes"])
        self.group = TaskGroup(self.budget, self.cancellation, max_children=max_concurrency)
        self.child_operations = {}
        self.child_records = {}
        self.mailboxes = Mailboxes(store)
        self.fault = fault or (lambda phase, address: None)
        self.completed = 0
        self._identity_canonical = canonical(identity)
        self._identity_canonical_bytes = self._identity_canonical.encode("utf-8")
        self._run_id_quoted = canonical(run_id)
        self._adapter_id_quoted = canonical(self.pool.identity)
        self._holder_canonical = canonical(self.holder)
        if not self.is_child:
            try:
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
            except BaseException:
                self.close()
                raise

    @property
    def _committed_cache(self):
        return self._committed_cache_box[0]

    @_committed_cache.setter
    def _committed_cache(self, value):
        self._committed_cache_box[0] = value

    def _spawn_child_host(self, child_caps, child_budget, child_cancel, child_prefix):
        child_scopes = list(self._budget_scopes)
        child_scopes.append((child_prefix, child_budget.max_calls, child_budget.max_output))
        return DurableHost(
            self.store, self.run_id, self.identity, child_caps, self.pool,
            child_budget, child_cancel, fault=self.fault, foreign_registry=self.foreign_registry,
            detached_calls=self.detached, max_concurrency=self.max_concurrency,
            program=self.program, fuel=self.fuel, depth_limit=self.depth_limit,
            child_depth=self.child_depth + 1, is_child=True,
            _shared_state={
                "holder": self.holder,
                "results_lock": self._results_lock,
                "results_box": self._results_box,
                "committed_cache_box": self._committed_cache_box,
                "boards": self.boards,
                "budget_scopes": child_scopes,
            },
        )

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
        calls.mkdir(mode=0o700, exist_ok=True)
        try:
            os.chmod(calls, 0o700)
        except OSError:
            pass
        return calls

    @staticmethod
    def _row_settles(row):
        """A row that settles the call at restart: an answer, or a pending claim whose worker is
        alive. A fault row or a dead worker's claim takes the normal retry path instead (review 4,
        F2: otherwise a fault that cannot be re-issued was permanent), whose marker also fences a
        second runtime restarting at the same time (F3)."""
        return row is not None and ("text" in row or (row.get("pending") and holder_alive(row.get("holder"))))

    def _call_row(self, key):
        with self._results_lock:
            if self._results_box[0] is None:
                from .callworker import open_results
                self._results_box[0] = open_results(self._calls_dir() / "results.sqlite")
            row = self._results_box[0].execute("SELECT body FROM call_results WHERE run=? AND address=?", (self.run_id, key)).fetchone()
            return None if row is None else json.loads(row[0])

    def _preclaim_call(self, key, worker_pid, claim_token):
        """Synchronously pre-insert a pending call row immediately after spawning a detached
        worker so a SIGKILL before `callworker.claim()` cannot leave Run 2 seeing `None` and
        issuing a duplicate live provider call."""
        body = canonical({
            "pending": True,
            "pre_claimed": True,
            "claim_token": claim_token,
            "holder": {"pid": worker_pid, "token": claim_token},
        })
        with self._results_lock:
            if self._results_box[0] is None:
                from .callworker import open_results
                self._results_box[0] = open_results(self._calls_dir() / "results.sqlite")
            db = self._results_box[0]
            db.execute("BEGIN IMMEDIATE")
            try:
                db.execute("INSERT OR IGNORE INTO call_results VALUES (?,?,?)", (self.run_id, key, body))
                db.execute("COMMIT")
            except BaseException:
                db.execute("ROLLBACK")
                raise

    def _call(self, prompt, address, schema, cancellation, *, role_adapter):
        """One provider call: in this process, or (`--detached-calls`) in a worker that outlives it.
        The call's number is one more than the markers journaled for the address, so a re-issue
        after a marker gets a fresh row and a restart finds the row of the call in flight."""
        if not self.detached or not hasattr(role_adapter, "config"):
            return role_adapter.derive(prompt, cancellation=cancellation, budget=self.budget,
                                       **({} if schema is None else {"schema": schema}))
        with self.store.lock:
            retry_prefix = address + RETRY_MARK
            number = len(self.store.db.execute(
                "SELECT 1 FROM g_intents WHERE run=? AND substr(address, 1, length(?)) = ?",
                (self.run_id, retry_prefix, retry_prefix)).fetchall()) + 1
        key = self._call_key(address, number)
        worker = None
        calls = self._calls_dir()
        config = calls / (digest(canonical([self.run_id, key])) + ".json")
        if self._call_row(key) is None:
            claim_token = uuid.uuid4().hex
            cfg_bytes = json.dumps({"results": str(calls / "results.sqlite"), "run_id": self.run_id, "key": key, "prompt": prompt,
                                    "schema": schema, "provider": role_adapter.config(), "program_pid": os.getpid(),
                                    "claim_token": claim_token}).encode("utf-8")
            cfg_fd = os.open(str(config), os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600)
            with os.fdopen(cfg_fd, "wb") as cfg_out:
                cfg_out.write(cfg_bytes)
            # The worker imports this package by absolute location, whatever the caller's path.
            package_parent = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            from .providers import subscription_environment
            env = dict(subscription_environment(), PYTHONPATH=package_parent)
            log_fd = os.open(str(calls / (config.stem + ".log")), os.O_CREAT | os.O_WRONLY | os.O_APPEND, 0o600)
            with os.fdopen(log_fd, "ab") as log:
                worker = subprocess.Popen([sys.executable, "-m", "primordial.callworker", str(config)], stdin=subprocess.DEVNULL,
                                          stdout=subprocess.DEVNULL, stderr=log, start_new_session=True, cwd=str(calls), env=env)
            self._preclaim_call(key, worker.pid, claim_token)
        # The worker's own provider timeout writes a fault row at `timeout`; one second of grace
        # lets that row land. `--timeout` is also the run's deadline, so a run never outlives a
        # timed-out call on either path: the restart, with a fresh deadline, re-issues it.
        deadline = time.monotonic() + role_adapter.timeout + 1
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

    def _role_calls_reserved(self, eff_role):
        count = 0
        for row in self.store.db.execute("SELECT identity FROM g_intents WHERE run=?", (self.run_id,)):
            try:
                body = json.loads(row[0])
            except (ValueError, TypeError) as exc:
                raise Diagnostic("E_JOURNAL", "Malformed prior intent") from exc
            if not isinstance(body, dict):
                raise Diagnostic("E_JOURNAL", "Malformed prior intent")
            if body.get("kind") == "foreign":
                continue
            r = body.get("role")
            if r == eff_role or (r is None and eff_role == self.pool.default_role):
                count += 1
        return count

    def _role_committed_output_bytes(self, eff_role):
        total = 0
        for row in self.store.db.execute(
            "SELECT body FROM g_provider_receipts WHERE run=? AND instr(body, '\"answer_artifact\"') > 0",
            (self.run_id,),
        ):
            try:
                body = json.loads(row[0])
                if not isinstance(body, dict):
                    raise Diagnostic("E_JOURNAL", "Malformed prior model receipt")
                r = body.get("role")
                if r == eff_role or (r is None and eff_role == self.pool.default_role):
                    total += len(self.store.load(body["answer_artifact"])["text"].encode("utf-8"))
            except (ValueError, TypeError, KeyError) as exc:
                raise Diagnostic("E_JOURNAL", "Malformed prior model receipt") from exc
        for row in self.store.db.execute(
            "SELECT e.result, r.body FROM g_events e "
            "LEFT JOIN g_provider_receipts r ON e.run=r.run AND e.address=r.address "
            "WHERE e.run=? AND e.op='derive'",
            (self.run_id,),
        ):
            try:
                rec = json.loads(row[1]) if row[1] is not None else {}
                if not isinstance(rec, dict):
                    raise Diagnostic("E_JOURNAL", "Malformed prior model receipt")
                if "answer_artifact" in rec:
                    continue
                r = rec.get("role")
                if r == eff_role or (r is None and eff_role == self.pool.default_role):
                    ref = handle(json.loads(row[0]), "Artifact<Text>")
                    total += len(self.store.load(ref)["text"].encode("utf-8"))
            except (ValueError, TypeError, KeyError) as exc:
                raise Diagnostic("E_JOURNAL", "Malformed prior model receipt") from exc
        return total

    def _journal_marker(self, address, kind, *, reason, cancellation, text=None, charge=True, eff_role=None, role_budget=None, tag_role=False):
        """One marker row `<address>/retry/<n>` for a re-issue in this process (`invalid-answer` or
        `provider-fault`), counted against the call budget when `charge`."""
        with self.store.transaction():
            # The marker is the reservation for the re-issue: the budget is checked before it is
            # written (with it, a budget of two refused the single re-issue it should allow).
            if charge:
                self._check_call_budgets("Durable run model-call budget exhausted")
            if charge and role_budget is not None and role_budget.max_calls is not None and eff_role is not None:
                if self._role_calls_reserved(eff_role) >= role_budget.max_calls:
                    raise Diagnostic("E_BUDGET", f"Durable role model-call budget exhausted for {eff_role}")
            retry_prefix = address + RETRY_MARK
            n = len(self.store.db.execute(
                "SELECT 1 FROM g_intents WHERE run=? AND substr(address, 1, length(?)) = ?",
                (self.run_id, retry_prefix, retry_prefix)).fetchall()) + 2
            marker = {"kind": kind, "of": address, "attempt": n, "holder": self.holder, "reason": reason}
            if tag_role and eff_role is not None:
                marker["role"] = eff_role
            if text is not None:
                marker["text"] = text
            self.store.db.execute("INSERT INTO g_intents VALUES (?,?,?)", (self.run_id, retry_address(address, n), canonical(marker)))
            if charge:
                self.budget.charge_call(cancellation)

    @staticmethod
    def _calls_reserved(store, run_id):
        """Journaled external-call attempts of a run: one row per intent plus one marker row per
        retry of a model call (`<address>/retry/<n>`), excluding foreign intents authoritatively
        cleared as `not_committed` via `reconcile --clear-uncommitted` (O(1) when
        `g_reconciliations` is empty)."""
        return store.db.execute(
            "SELECT (SELECT count(*) FROM g_intents WHERE run=?) - ("
            "SELECT count(*) FROM g_reconciliations r WHERE r.run=? "
            "AND instr(r.address, '/retry/') > 0 "
            "AND instr(r.evidence, '\"status\":\"not_committed\"') > 0 "
            "AND EXISTS (SELECT 1 FROM g_intents i WHERE i.run=r.run AND i.address=r.address))",
            (run_id, run_id),
        ).fetchone()[0]

    @staticmethod
    def _calls_reserved_prefix(store, run_id, prefix):
        """Journaled external-call attempts inside a spawned child subtree (`<spawn_addr>/child/`),
        using exact `substr` prefix comparison (immune to SQL `LIKE` `_`/`%` wildcards), excluding
        foreign intents authoritatively cleared as `not_committed`."""
        return store.db.execute(
            "SELECT (SELECT count(*) FROM g_intents WHERE run=? AND substr(address, 1, length(?)) = ?) - ("
            "SELECT count(*) FROM g_reconciliations r WHERE r.run=? AND substr(r.address, 1, length(?)) = ? "
            "AND instr(r.address, '/retry/') > 0 "
            "AND instr(r.evidence, '\"status\":\"not_committed\"') > 0 "
            "AND EXISTS (SELECT 1 FROM g_intents i WHERE i.run=r.run AND i.address=r.address))",
            (run_id, prefix, prefix, run_id, prefix, prefix),
        ).fetchone()[0]

    def _check_call_budgets(self, exhausted_message):
        for prefix, max_calls, _ in self._budget_scopes:
            reserved = (
                self._calls_reserved(self.store, self.run_id)
                if prefix is None
                else self._calls_reserved_prefix(self.store, self.run_id, prefix)
            )
            if reserved >= max_calls:
                raise Diagnostic("E_BUDGET", exhausted_message)

    def _committed_output_bytes_prefix(self, prefix):
        total = 0
        for old in self.store.db.execute(
            "SELECT result FROM g_events WHERE run=? AND op='derive' AND substr(address, 1, length(?)) = ?",
            (self.run_id, prefix, prefix),
        ):
            try:
                ref = handle(json.loads(old[0]), "Artifact<Text>")
                total += len(self.store.load(ref)["text"].encode("utf-8"))
            except (ValueError, TypeError) as exc:
                raise Diagnostic("E_JOURNAL", "Malformed prior model receipt") from exc
        for old in self.store.db.execute(
            "SELECT body FROM g_provider_receipts WHERE run=? AND instr(body, '\"answer_artifact\"') > 0 AND substr(address, 1, length(?)) = ?",
            (self.run_id, prefix, prefix),
        ):
            try:
                ref = json.loads(old[0])["answer_artifact"]
                total += len(self.store.load(ref)["text"].encode("utf-8"))
            except (ValueError, TypeError, KeyError) as exc:
                raise Diagnostic("E_JOURNAL", "Malformed prior model receipt") from exc
        if self.foreign_registry is not None:
            for old in self.store.db.execute(
                "SELECT op,result FROM g_events WHERE run=? AND substr(op, 1, 8) = 'foreign_' AND substr(address, 1, length(?)) = ?",
                (self.run_id, prefix, prefix),
            ):
                try:
                    self._validate_result(old["op"], json.loads(old["result"]))
                    total += len(old["result"].encode("utf-8"))
                except (ValueError, TypeError, KeyError) as exc:
                    raise Diagnostic("E_JOURNAL", "Malformed foreign observation receipt") from exc
        return total

    def _check_output_budgets(self, size, exhausted_message):
        for prefix, _, max_output in self._budget_scopes:
            committed = (
                self._committed_output_bytes()
                if prefix is None
                else self._committed_output_bytes_prefix(prefix)
            )
            if committed + size > max_output:
                raise Diagnostic("E_BUDGET", exhausted_message)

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

    def _derive_intent_canonical(self, address, op, args, source_id, *, adapter_identity=None, role=None):
        addr_q = canonical(address)
        idem = self._idempotency_key(addr_q)
        in_hash = digest(canonical(args))
        op_part = (',"operation":' + canonical(op)) if op != "derive" else ""
        role_part = (',"role":' + canonical(role)) if role is not None else ""
        adapter_q = canonical(adapter_identity) if adapter_identity is not None else self._adapter_id_quoted
        return (
            '{"adapter":' + adapter_q
            + ',"address":' + addr_q
            + ',"holder":' + self._holder_canonical
            + ',"idempotency_key":"' + idem
            + '","input_hash":"' + in_hash + '"'
            + op_part
            + ',"program":' + self._identity_canonical
            + role_part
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
            + ',"holder":' + canonical(self.holder)
            + ',"idempotency_key":"' + idem
            + '","input_hash":"' + in_hash
            + '","kind":"foreign","operation":' + canonical(op)
            + ',"program":' + self._identity_canonical
            + ',"run_id":' + self._run_id_quoted + '}'
        )

    def _note_committed_output(self, delta):
        if self._committed_cache_box[0] is not None:
            ver, total = self._committed_cache_box[0]
            self._committed_cache_box[0] = (ver, total + delta)

    def _committed_output_bytes(self):
        """Called inside the store transaction: all hosts see one durable total.
        Guarded by SQLite `PRAGMA data_version` so any write from another connection or
        process automatically invalidates the O(1) incremental total and triggers a full scan."""
        ver = self.store.db.execute("PRAGMA data_version").fetchone()[0]
        if self._committed_cache_box[0] is not None and self._committed_cache_box[0][0] == ver:
            return self._committed_cache_box[0][1]
        total = 0
        for old in self.store.db.execute("SELECT result FROM g_events WHERE run=? AND op='derive'", (self.run_id,)):
            try:
                ref = handle(json.loads(old[0]), "Artifact<Text>")
                total += len(self.store.load(ref)["text"].encode("utf-8"))
            except (ValueError, TypeError) as exc:
                raise Diagnostic("E_JOURNAL", "Malformed prior model receipt") from exc
        # Typed model calls keep the raw answer as an artifact named in the receipt; it counts too.
        for old in self.store.db.execute("SELECT body FROM g_provider_receipts WHERE run=? AND instr(body, '\"answer_artifact\"') > 0", (self.run_id,)):
            try:
                ref = json.loads(old[0])["answer_artifact"]
                total += len(self.store.load(ref)["text"].encode("utf-8"))
            except (ValueError, TypeError, KeyError) as exc:
                raise Diagnostic("E_JOURNAL", "Malformed prior model receipt") from exc
        if self.foreign_registry is not None:
            for old in self.store.db.execute("SELECT op,result FROM g_events WHERE run=? AND substr(op, 1, 8) = 'foreign_'", (self.run_id,)):
                try:
                    self._validate_result(old["op"], json.loads(old["result"]))
                    total += len(old["result"].encode("utf-8"))
                except (ValueError, TypeError, KeyError) as exc:
                    raise Diagnostic("E_JOURNAL", "Malformed foreign observation receipt") from exc
        self._committed_cache_box[0] = (ver, total)
        return total

    def _admit(self, op, args, declared, capabilities=None):
        if self.foreign_registry is not None and op in self.foreign_registry.endpoints:
            endpoint = self.foreign_registry.endpoints[op]
            endpoint.validate_args(args)
            endpoint.admit(capabilities or self.capabilities, declared)
            self.budget.check(self.cancellation)
            return
        caps = capabilities or self.capabilities
        if op == "derive_typed":
            if len(args) != 2:
                raise Diagnostic("E_HOST_VALUE", "Intrinsic arity mismatch")
            handle(args[0], "Artifact<Text>")
            validate_type_spec(args[1])
            caps.admit("store.read", "default", declared)
            caps.admit("store.write", "default", declared)
            caps.admit("model.call", self.pool.default_role_name(), declared)
            self.budget.check(self.cancellation)
            return
        if op == "derive_typed_on":
            if len(args) != 3:
                raise Diagnostic("E_HOST_VALUE", "Intrinsic arity mismatch")
            validate_text(args[0])
            validate_role_name(args[0])
            handle(args[1], "Artifact<Text>")
            validate_type_spec(args[2])
            caps.admit("store.read", "default", declared)
            caps.admit("store.write", "default", declared)
            caps.admit("model.call", args[0], declared)
            self.budget.check(self.cancellation)
            return
        if op in GENERIC_BOARD_OPS:
            if op == "board_post":
                if len(args) != 5:
                    raise Diagnostic("E_HOST_VALUE", "Intrinsic arity mismatch")
                validate_text(args[0])
                validate_text(args[1])
                validate_text(args[2])
                validate_type_spec(args[4], allow_durable_handles=True)
                try:
                    decode_typed_value(args[3], args[4]["root"], args[4]["defs"], canonical_only=True, allow_durable_handles=True)
                except ShapeError as exc:
                    raise Diagnostic("E_HOST_VALUE", "Malformed board payload: " + str(exc)) from exc
                caps.admit("board.write", args[0], declared)
            elif op == "board_read":
                if len(args) != 4:
                    raise Diagnostic("E_HOST_VALUE", "Intrinsic arity mismatch")
                validate_text(args[0])
                if type(args[1]) is not int or type(args[2]) is not int:
                    raise Diagnostic("E_HOST_VALUE", "Expected I64")
                validate_type_spec(args[3], allow_durable_handles=True)
                caps.admit("board.read", args[0], declared)
            else:  # board_wait
                if len(args) != 4:
                    raise Diagnostic("E_HOST_VALUE", "Intrinsic arity mismatch")
                validate_text(args[0])
                if type(args[1]) is not int or type(args[2]) is not int:
                    raise Diagnostic("E_HOST_VALUE", "Expected I64")
                validate_type_spec(args[3], allow_durable_handles=True)
                caps.admit("board.read", args[0], declared)
            self.budget.check(self.cancellation)
            return
        if op == "spawn_task":
            if len(args) != 5:
                raise Diagnostic("E_HOST_VALUE", "Intrinsic arity mismatch")
            if not isinstance(args[0], str) or not isinstance(args[1], list) or not isinstance(args[2], list):
                raise Diagnostic("E_HOST_VALUE", "Malformed spawn_task arguments")
            if _contains_child_value(args[2]):
                raise Diagnostic("E_TYPE", "Child handles cannot cross task spawn boundaries")
            validate_type_spec(args[4], allow_durable_handles=True)
            if args[3] is not None:
                if (not isinstance(args[3], dict) or args[3].get("$type") != "ChildScope"
                        or not isinstance(args[3].get("fields"), dict)):
                    raise Diagnostic("E_HOST_VALUE", "Expected ChildScope")
            caps.admit("task.spawn", "default", declared)
            self.budget.check(self.cancellation)
            return
        if op in GENERIC_CHILD_OPS:
            if len(args) != 2:
                raise Diagnostic("E_HOST_VALUE", "Intrinsic arity mismatch")
            validate_type_spec(args[1], allow_durable_handles=True)
            child_kind = "Child<" + args[1]["type"] + ">"
            if op in {"await_child", "cancel_task"}:
                handle(args[0], child_kind)
            else:
                if not isinstance(args[0], list):
                    raise Diagnostic("E_HOST_VALUE", "Expected List<" + child_kind + ">")
                for item in args[0]:
                    handle(item, child_kind)
            effect = "task.join" if op.startswith("await_") else "task.cancel"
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
        if op in {"derive_on", "derive_try_on"}:
            validate_role_name(args[0])
        if op == "state_observe":
            if declared is not None and "state.read" not in declared:
                raise Diagnostic("E_EFFECT", "Task did not declare state.read")
            if not caps.grants.get("state.read"):
                raise Diagnostic("E_PERMISSION", "Host did not grant state.read on " + args[0])
            self.budget.check(self.cancellation)
            return
        if op == "board_observe":
            if declared is not None and "board.read" not in declared:
                raise Diagnostic("E_EFFECT", "Task did not declare board.read")
            if not caps.grants.get("board.read"):
                raise Diagnostic("E_PERMISSION", "Host did not grant board.read on " + args[0])
            self.budget.check(self.cancellation)
            return
        for effect in effects:
            if effect == "model.call":
                resource = args[0] if op in {"derive_on", "derive_try_on"} else self.pool.default_role_name()
            elif effect.startswith(("file.", "state.", "mailbox.", "board.")):
                resource = args[0]
            else:
                resource = "default"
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

    @staticmethod
    def _valid_outcome_for_spec(result, spec, *, allow_durable_handles=False):
        kind = "Outcome<" + spec["type"] + ">"
        if not (isinstance(result, dict) and set(result) == {"$type", "tag", "values"}
                and result["$type"] == kind and result["tag"] in {"Ok", "Err"}
                and isinstance(result["values"], list) and len(result["values"]) == 1):
            return False
        payload = result["values"][0]
        if result["tag"] == "Err":
            return isinstance(payload, str)
        try:
            decode_typed_value(payload, spec["root"], spec["defs"], canonical_only=True,
                               allow_durable_handles=allow_durable_handles)
            return True
        except ShapeError:
            return False

    @staticmethod
    def _valid_board_entries(entries, spec):
        if not isinstance(entries, list):
            return False
        entry_type = "BoardEntry<" + spec["type"] + ">"
        for item in entries:
            if not (isinstance(item, dict) and set(item) == {"$type", "fields"}
                    and item["$type"] == entry_type and isinstance(item["fields"], dict)
                    and set(item["fields"]) == {"seq", "author", "kind", "payload"}):
                return False
            fs = item["fields"]
            if (type(fs["seq"]) is not int or fs["seq"] < 1
                    or not isinstance(fs["author"], str) or not isinstance(fs["kind"], str)):
                return False
            try:
                decode_typed_value(fs["payload"], spec["root"], spec["defs"],
                                   canonical_only=True, allow_durable_handles=True)
            except ShapeError:
                return False
        return True

    def _validate_result(self, op, result, args=None):
        if self.foreign_registry is not None and op in self.foreign_registry.endpoints:
            from .interop import validate_plain
            validate_plain(result, self.foreign_registry.endpoints[op].result)
            return
        if op in {"derive_typed", "derive_typed_on"}:
            spec_idx = 2 if op == "derive_typed_on" else 1
            if not args or len(args) <= spec_idx:
                raise Diagnostic("E_JOURNAL", f"Missing {op} type descriptor")
            if not self._valid_outcome_for_spec(result, args[spec_idx], allow_durable_handles=False):
                raise Diagnostic("E_JOURNAL", "Receipt does not match intrinsic return type")
            self._validate_refs(result)
            return
        if op == "board_post":
            if type(result) is not int or result < 1 or result >= 2**63:
                raise Diagnostic("E_JOURNAL", "Receipt does not match intrinsic return type")
            return
        if op == "board_read":
            if not args or len(args) < 4 or not self._valid_board_entries(result, args[3]):
                raise Diagnostic("E_JOURNAL", "Receipt does not match intrinsic return type")
            self._validate_refs(result)
            return
        if op == "board_wait":
            if not args or len(args) < 4:
                raise Diagnostic("E_JOURNAL", "Missing board_wait type descriptor")
            spec = args[3]
            kind = "Outcome<List<BoardEntry<" + spec["type"] + ">>>"
            valid = (isinstance(result, dict) and set(result) == {"$type", "tag", "values"}
                     and result["$type"] == kind and result["tag"] in {"Ok", "Err"}
                     and isinstance(result["values"], list) and len(result["values"]) == 1)
            if valid:
                payload = result["values"][0]
                if result["tag"] == "Err":
                    valid = isinstance(payload, str)
                else:
                    valid = self._valid_board_entries(payload, spec)
            if not valid:
                raise Diagnostic("E_JOURNAL", "Receipt does not match intrinsic return type")
            self._validate_refs(result)
            return
        if op == "spawn_task":
            if not args or len(args) < 5:
                raise Diagnostic("E_JOURNAL", "Missing spawn_task type descriptor")
            child_kind = "Child<" + args[4]["type"] + ">"
            ident = handle(result, child_kind)
            if not ident.startswith(self.run_id + ":"):
                raise Diagnostic("E_JOURNAL", "Receipt does not match intrinsic return type")
            return
        if op == "await_child":
            if not args or len(args) < 2 or not self._valid_outcome_for_spec(result, args[1], allow_durable_handles=True):
                raise Diagnostic("E_JOURNAL", "Receipt does not match intrinsic return type")
            self._validate_refs(result)
            return
        if op == "await_all":
            if not args or len(args) < 2 or not isinstance(result, list):
                raise Diagnostic("E_JOURNAL", "Receipt does not match intrinsic return type")
            spec = args[1]
            if not all(self._valid_outcome_for_spec(item, spec, allow_durable_handles=True) for item in result):
                raise Diagnostic("E_JOURNAL", "Receipt does not match intrinsic return type")
            self._validate_refs(result)
            return
        if op == "await_any":
            if not args or len(args) < 2:
                raise Diagnostic("E_JOURNAL", "Missing await_any type descriptor")
            spec = args[1]
            ready_type = "ReadyChild<" + spec["type"] + ">"
            kind = "Outcome<" + ready_type + ">"
            valid = (isinstance(result, dict) and set(result) == {"$type", "tag", "values"}
                     and result["$type"] == kind and result["tag"] in {"Ok", "Err"}
                     and isinstance(result["values"], list) and len(result["values"]) == 1)
            if valid:
                payload = result["values"][0]
                if result["tag"] == "Err":
                    valid = isinstance(payload, str)
                else:
                    valid = (isinstance(payload, dict) and set(payload) == {"$type", "fields"}
                             and payload["$type"] == ready_type and isinstance(payload["fields"], dict)
                             and set(payload["fields"]) == {"index", "value"}
                             and type(payload["fields"]["index"]) is int and payload["fields"]["index"] >= 0
                             and self._valid_outcome_for_spec(payload["fields"]["value"], spec, allow_durable_handles=True))
            if not valid:
                raise Diagnostic("E_JOURNAL", "Receipt does not match intrinsic return type")
            self._validate_refs(result)
            return
        if op in {"cancel_task", "cancel_all"}:
            if result is not None:
                raise Diagnostic("E_JOURNAL", "Receipt does not match intrinsic return type")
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
        if op in {"derive_on", "derive_try_on"}:
            return self._derive(args[1], address, declared_effects, self.cancellation, op=op, args=list(args), role=args[0])
        if op in TYPED_DERIVE:
            if op == "derive_choice" and (not isinstance(args[1], list) or not args[1] or len(set(args[1])) != len(args[1])
                                          or any(not isinstance(o, str) or not o.strip(ANSWER_WHITESPACE) or o != o.strip(ANSWER_WHITESPACE) for o in args[1])):
                raise Diagnostic("E_ARGUMENT", "derive_choice needs a nonempty list of distinct, trimmed, nonempty options")
            if op == "derive_typed_on":
                return self._derive(args[1], address, declared_effects, self.cancellation, op=op, args=list(args), role=args[0])
            return self._derive(args[0], address, declared_effects, self.cancellation, op=op, args=list(args))
        if op == "spawn_derive":
            return self._spawn(args[0], address, declared_effects)
        if op == "spawn_task":
            return self._spawn_task(args, address, declared_effects)
        if op in {"await_derive", "cancel_child"}:
            return self._child(op, args, address)
        if op in GENERIC_CHILD_OPS:
            return self._child_generic(op, args, address)
        if op in GENERIC_BOARD_OPS:
            return self._board_op(op, args, address, declared_effects)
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
            self._check_call_budgets("Durable external-call budget exhausted")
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
                    self._check_output_budgets(size, "Durable output budget exhausted")
                    self.budget.charge_output(size, self.cancellation)
                    self._save(address, op, args, result)
                    receipt = {"kind":"foreign-observation", "operation":op,
                               "registry":self.foreign_registry.identity, "value_hash":digest(encoded_result),
                               "verified_provenance":False, "opaque_external_effects":True}
                    self.store.db.execute("INSERT INTO g_provider_receipts VALUES (?,?,?)", (self.run_id, address, canonical(receipt)))
                self._note_committed_output(size)
        except Exception as exc:
            if isinstance(exc, Diagnostic) and exc.code == "E_RECONCILE_CONFLICT":
                raise
            raise Diagnostic("E_EFFECT_UNCERTAIN", "Foreign invocation lacks a committed valid observation; intent retained") from exc
        self.fault("after_commit", address)
        return result

    def _derive(self, artifact, address, declared, cancellation, *, child=False, op="derive", args=None, role=None):
        """One model call: `derive`/`derive_on` (text result), `derive_try`/`derive_try_on`, or typed
        derive (`op` in TYPED_DERIVE); intent, retry-at-restart, per-role budget, receipt and replay."""
        args = [artifact] if args is None else args
        caps = self.child_capabilities if child else self.capabilities
        self._admit(op, args, declared, caps)
        req_role = self.pool.default_role_name() if role is None else role
        eff_role, role_adapter, role_budget = self.pool.get(req_role)
        tag_role = self.pool.is_pool or (op in ROLE_DERIVE_OPS)
        with self.store.transaction():
            saved, result = self._saved(address, op, args)
            if saved:
                return result
            old = self.store.db.execute("SELECT identity FROM g_intents WHERE run=? AND address=?", (self.run_id, address)).fetchone()
            source = self.store.load(handle(artifact, "Artifact<Text>"))
            # BEGIN IMMEDIATE serializes this admission and the reservation across
            # independent processes. A startup snapshot/local lock is not sufficient.
            if old:
                try:
                    base = json.loads(old["identity"])
                    holder = base.get("holder")
                    retry_prefix = address + RETRY_MARK
                    markers = [json.loads(row["identity"]) for row in self.store.db.execute(
                        "SELECT identity FROM g_intents WHERE run=? AND substr(address, 1, length(?)) = ? ORDER BY rowid",
                        (self.run_id, retry_prefix, retry_prefix))]
                    if markers:
                        holder = markers[-1].get("holder")
                except (ValueError, TypeError, AttributeError) as exc:
                    raise Diagnostic("E_JOURNAL", "Malformed intent") from exc
                if holder_alive(holder):
                    raise Diagnostic("E_EFFECT_UNCERTAIN", "External intent has no receipt and its runner may be alive; no retry")
                if self.detached and hasattr(role_adapter, "config") and self._row_settles(self._call_row(self._call_key(address, len(markers) + 1))):
                    pass
                else:
                    self._check_call_budgets("Durable run model-call budget exhausted")
                    if role_budget.max_calls is not None and self._role_calls_reserved(eff_role) >= role_budget.max_calls:
                        raise Diagnostic("E_BUDGET", f"Durable role model-call budget exhausted for {eff_role}")
                    self.budget.charge_call(cancellation)
                    attempt = len(markers) + 2
                    marker = {"kind": "retry", "of": address, "attempt": attempt, "holder": self.holder}
                    if tag_role:
                        marker["role"] = eff_role
                    self.store.db.execute("INSERT INTO g_intents VALUES (?,?,?)", (self.run_id, retry_address(address, attempt), canonical(marker)))
            else:
                self._check_call_budgets("Durable run model-call budget exhausted")
                if role_budget.max_calls is not None and self._role_calls_reserved(eff_role) >= role_budget.max_calls:
                    raise Diagnostic("E_BUDGET", f"Durable role model-call budget exhausted for {eff_role}")
                self.budget.charge_call(cancellation)
                intent_json = self._derive_intent_canonical(
                    address, op, args, artifact["id"],
                    adapter_identity=role_adapter.identity,
                    role=eff_role if tag_role else None,
                )
                self.store.db.execute("INSERT INTO g_intents VALUES (?,?,?)", (self.run_id, address, intent_json))
        self.fault("after_intent", address)
        untyped = op in {"derive", "derive_try", "derive_on", "derive_try_on"}
        prompt = source["text"] + ("" if untyped else shape_tail(op, args))
        shaped = None
        terminal_fault = None
        faults = 0
        attempt = 0
        reason = None
        while True:
            fault_code = None
            try:
                try:
                    response = self._call(prompt, address, None if untyped else shape_schema(op, args), cancellation, role_adapter=role_adapter)
                    if not isinstance(response, ProviderResult):
                        raise Diagnostic("E_PROVIDER_RESULT", "Adapter must return ProviderResult")
                    if role_budget.max_call_output_bytes is not None and len(response.text.encode("utf-8")) > role_budget.max_call_output_bytes:
                        raise Diagnostic("E_PROVIDER_OUTPUT", "Provider output limit exceeded")
                except Diagnostic as exc:
                    if not exc.code.startswith("E_PROVIDER_"):
                        raise
                    if faults >= self.budget.max_provider_faults:
                        if op in {"derive_try", "derive_try_on"}:
                            terminal_fault = exc.code
                        else:
                            raise
                    else:
                        fault_code = exc.code
                else:
                    validate_text(response.text)
                    self.fault("after_response", address)
            except Exception as exc:
                raise Diagnostic("E_EFFECT_UNCERTAIN", "External call lacks a committed valid receipt; intent retained, retried on the next run") from exc
            if terminal_fault is not None:
                break
            if fault_code is not None:
                faults += 1
                self._journal_marker(address, "provider-fault", reason=fault_code, cancellation=cancellation,
                                     eff_role=eff_role, role_budget=role_budget, tag_role=tag_role)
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
                    break
                self._journal_marker(address, "invalid-answer", reason=reason, cancellation=cancellation,
                                     text=kept_text(response.text), eff_role=eff_role, role_budget=role_budget, tag_role=tag_role)
        if terminal_fault is not None:
            with self.store.lock:
                with self.store.transaction():
                    saved, _ = self._saved(address, op, args)
                    if saved:
                        raise Diagnostic("E_RECONCILE_CONFLICT", "Intent was reconciled while provider was running")
                    result = failure("Artifact<Text>", terminal_fault)
                    self._save(address, op, args, result)
                    receipt = {"shape": "Err", "reason": terminal_fault, "fault_attempts": faults + 1}
                    if tag_role:
                        receipt["role"] = eff_role
                    self.store.db.execute("INSERT INTO g_provider_receipts VALUES (?,?,?)", (self.run_id, address, canonical(receipt)))
            self.fault("after_commit", address)
            return result
        try:
            output_size = len(response.text.encode("utf-8"))
            with self.store.lock:
                with self.store.transaction():
                    saved, existing = self._saved(address, op, args)
                    if saved:
                        raise Diagnostic("E_RECONCILE_CONFLICT", "Intent was reconciled while provider was running")
                    self._check_output_budgets(output_size, "Durable run output budget exhausted")
                    if role_budget.max_output_bytes is not None and self._role_committed_output_bytes(eff_role) + output_size > role_budget.max_output_bytes:
                        raise Diagnostic("E_BUDGET", f"Durable role output budget exhausted for {eff_role}")
                    self.budget.charge_output(output_size, cancellation)
                    ref = self.store.put(response.text, [artifact["id"]])
                    if op in {"derive", "derive_on"}:
                        result = opaque("Artifact<Text>", ref)
                    elif op in {"derive_try", "derive_try_on"}:
                        result = outcome("Artifact<Text>", True, opaque("Artifact<Text>", ref))
                    elif op in {"derive_typed", "derive_typed_on"}:
                        spec = args[2] if op == "derive_typed_on" else args[1]
                        result = outcome(spec["type"], shaped[0] == "Ok", shaped[1])
                    else:
                        result = outcome(SIGNATURES[op][1][len("Outcome<"):-1], shaped[0] == "Ok", shaped[1])
                    self._save(address, op, args, result)
                    receipt = dict(response.receipt) if isinstance(response.receipt, dict) else {"observation": response.receipt}
                    if tag_role:
                        receipt["role"] = eff_role
                    if op in {"derive_try", "derive_try_on"}:
                        receipt["answer_artifact"] = ref
                        receipt["shape"] = "Ok"
                    elif op == "derive_on":
                        receipt["answer_artifact"] = ref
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

    @staticmethod
    def _parse_type_str(text):
        from .general.model import Type
        s = text.strip()
        if "<" not in s:
            return Type(s)
        idx = s.index("<")
        name = s[:idx]
        inner = s[idx + 1:-1]
        parts, depth, cur = [], 0, []
        for ch in inner:
            if ch == "<":
                depth += 1
                cur.append(ch)
            elif ch == ">":
                depth -= 1
                cur.append(ch)
            elif ch == "," and depth == 0:
                parts.append("".join(cur))
                cur = []
            else:
                cur.append(ch)
        if cur:
            parts.append("".join(cur))
        return Type(name, tuple(DurableHost._parse_type_str(p) for p in parts))

    def _board_op(self, op, args, address, declared):
        name = args[0]
        if op == "board_post":
            author, kind, payload, spec = args[1], args[2], args[3], args[4]
            capacity = self.capabilities.board_capacity(name, "board.write", declared)
            newly_committed = False
            with self.store.transaction():
                saved, result = self._saved(address, op, args)
                if saved:
                    return result
                result = self.boards.post_in_tx(self.store.db, name, capacity, author, kind, payload, spec)
                self._save(address, op, args, result)
                newly_committed = True
            if newly_committed:
                self.completed += 1
                self.boards.notify(name)
                self.fault("after_commit", address)
            return result
        if op == "board_read":
            since_seq, limit, spec = args[1], args[2], args[3]
            self.capabilities.admit("board.read", name, declared)
            with self.store.transaction():
                saved, result = self._saved(address, op, args)
                if saved:
                    return result
                result = self.boards.read_in_tx(
                    self.store.db, name, since_seq, limit, spec,
                    lambda payload, sp: (
                        decode_typed_value(payload, sp["root"], sp["defs"], canonical_only=True, allow_durable_handles=True),
                        self._validate_refs(payload),
                    ),
                )
                self._save(address, op, args, result)
            self.completed += 1
            self.fault("after_commit", address)
            return result
        # board_wait(board, since_seq, timeout_ms, spec)
        since_seq, timeout_ms, spec = args[1], args[2], args[3]
        self.capabilities.admit("board.read", name, declared)
        self.boards.validate_label(name, "Board name")
        if type(since_seq) is not int or since_seq < 0:
            raise Diagnostic("E_ARGUMENT", "Board since_seq must be nonnegative")
        if type(timeout_ms) is not int or not 0 <= timeout_ms <= 600000:
            raise Diagnostic("E_ARGUMENT", "Board wait timeout_ms must be 0..600000")
        out_kind = "List<BoardEntry<" + spec["type"] + ">>"

        def _validate_entry_payload(payload, sp):
            decode_typed_value(payload, sp["root"], sp["defs"], canonical_only=True, allow_durable_handles=True)
            self._validate_refs(payload)

        with self.store.transaction():
            saved, result = self._saved(address, op, args)
            if saved:
                return result
            self.boards.ensure_tables(self.store.db)
            entries = self.boards.read_in_tx(self.store.db, name, since_seq, 1000, spec, _validate_entry_payload)
            if entries:
                result = outcome(out_kind, True, entries)
                self._save(address, op, args, result)
                self.completed += 1
                self.fault("after_commit", address)
                return result
        deadline = time.monotonic() + (timeout_ms / 1000.0)
        while True:
            self.budget.check(self.cancellation)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                with self.store.transaction():
                    saved, result = self._saved(address, op, args)
                    if saved:
                        return result
                    entries = self.boards.read_in_tx(self.store.db, name, since_seq, 1000, spec, _validate_entry_payload)
                    result = outcome(out_kind, True, entries) if entries else failure(out_kind, "E_BOARD_TIMEOUT")
                    self._save(address, op, args, result)
                self.completed += 1
                self.fault("after_commit", address)
                return result
            self.boards.wait_signal(name, min(remaining, 0.05))
            with self.store.transaction():
                saved, result = self._saved(address, op, args)
                if saved:
                    return result
                entries = self.boards.read_in_tx(self.store.db, name, since_seq, 1000, spec, _validate_entry_payload)
                if entries:
                    result = outcome(out_kind, True, entries)
                    self._save(address, op, args, result)
                    self.completed += 1
                    self.fault("after_commit", address)
                    return result

    def _spawn_task(self, args, address, declared):
        if self.child_depth >= MAX_CHILD_TREE_DEPTH:
            raise Diagnostic("E_RECURSION", "Spawned child nesting exceeds maximum depth")
        if self.program is None:
            raise Diagnostic("E_HOST_REQUIRED", "spawn requires loaded program context")
        callee, tas_strs, arg_vals, scope_val, ret_spec = args
        if callee not in self.program.functions:
            raise Diagnostic("E_CALL", "Unknown function or task for spawn: " + str(callee))
        child_caps = self.child_capabilities
        child_budget = self.budget
        if scope_val is not None:
            fields = scope_val["fields"]
            profile = fields.get("profile", "")
            if not isinstance(profile, str):
                raise Diagnostic("E_HOST_VALUE", "ChildScope profile must be Text")
            if profile:
                child_caps = self.child_capabilities.delegate_profile(profile)
            child_budget = self.budget.attenuate(
                max_calls=fields.get("max_calls", 0),
                max_output_bytes=fields.get("max_output_bytes", 0),
                timeout_ms=fields.get("timeout_ms", 0),
            )
        identifier = self.run_id + ":" + digest(address)
        child_kind = "Child<" + ret_spec["type"] + ">"
        source_meta = canonical({"kind": "task", "callee": callee, "input_hash": digest(canonical(args))})
        terminal_addr = address + "/terminal"
        with self.store.transaction():
            saved, result = self._saved(address, "spawn_task", args)
            if not saved:
                result = opaque(child_kind, identifier)
                self.store.db.execute(
                    "INSERT INTO g_children VALUES (?,?,?,'active')",
                    (self.run_id, identifier, source_meta),
                )
                self._save(address, "spawn_task", args, result)
            row = self.store.db.execute("SELECT * FROM g_children WHERE run=? AND id=?", (self.run_id, identifier)).fetchone()
            if not row or row["source"] != source_meta:
                raise Diagnostic("E_JOURNAL", "Missing/mismatched structured child")
            term_row = self.store.db.execute(
                "SELECT op, input_hash, result FROM g_events WHERE run=? AND address=?",
                (self.run_id, terminal_addr),
            ).fetchone()
            terminal_outcome = None
            if term_row is not None:
                if term_row["op"] != "child_terminal" or term_row["input_hash"] != digest(canonical([identifier])):
                    raise Diagnostic("E_JOURNAL", "Malformed child terminal receipt")
                try:
                    terminal_outcome = json.loads(term_row["result"])
                except ValueError as exc:
                    raise Diagnostic("E_JOURNAL", "Malformed child terminal receipt") from exc
                if not self._valid_outcome_for_spec(terminal_outcome, ret_spec, allow_durable_handles=True):
                    raise Diagnostic("E_JOURNAL", "Malformed child terminal receipt")
                self._validate_refs(terminal_outcome)
        self.child_records[identifier] = {
            "kind": "task",
            "address": address,
            "ret_spec": ret_spec,
            "child_kind": child_kind,
        }
        if identifier not in self.group.children:
            parsed_tas = tuple(self._parse_type_str(s) for s in tas_strs)
            child_state = row["state"]

            def operation(token):
                if child_state == "cancelled":
                    raise Diagnostic("E_CANCELLED", "Child was durably cancelled")
                if terminal_outcome is not None:
                    if terminal_outcome["tag"] == "Err":
                        raise Diagnostic(terminal_outcome["values"][0], "Recorded child failure")
                    return terminal_outcome["values"][0]
                child_host = self._spawn_child_host(child_caps, child_budget, token, address + "/child/")
                try:
                    from .general.evaluator import evaluate_child
                    res = evaluate_child(
                        self.program, callee, arg_vals, parsed_tas,
                        address + "/child", child_host,
                        budget=self.fuel, depth_limit=self.depth_limit,
                    )
                    if any(not c.consumed for c in child_host.group.children.values()):
                        raise Diagnostic("E_CHILD_UNJOINED", "Child returned without joining/cancelling grandchild")
                    with self.store.transaction():
                        self._validate_refs(res)
                    return res
                finally:
                    child_host.close()

            self.group.spawn(identifier, operation)
            self.fault("after_spawn", address)
        return result

    def _record_child_terminal_in_tx(self, identifier, child_outcome):
        rec = self.child_records.get(identifier)
        state = "done" if child_outcome["tag"] == "Ok" else "failed"
        self.store.db.execute(
            "UPDATE g_children SET state=? WHERE run=? AND id=?",
            (state, self.run_id, identifier),
        )
        if rec is not None and rec["kind"] == "task":
            term_addr = rec["address"] + "/terminal"
            self.store.db.execute(
                "INSERT OR IGNORE INTO g_events VALUES (?,?,?,?,?)",
                (self.run_id, term_addr, "child_terminal", digest(canonical([identifier])), canonical(child_outcome)),
            )

    def _child_generic(self, op, args, address):
        spec = args[1]
        child_kind = "Child<" + spec["type"] + ">"
        ret_type = spec["type"]
        if op == "await_child":
            identifier = handle(args[0], child_kind)
            child = self.group._get(identifier)
            if child.consumed:
                raise Diagnostic("E_CHILD_CONSUMED", "Child handle already consumed")
            with self.store.transaction():
                saved, result = self._saved(address, op, args)
                if saved:
                    child.consumed = True
                    return result
            try:
                result = outcome(ret_type, True, self.group.await_child(identifier))
            except Diagnostic as exc:
                result = failure(ret_type, exc.code)
            with self.store.transaction():
                self._record_child_terminal_in_tx(identifier, result)
                self._save(address, op, args, result)
            self.completed += 1
            self.fault("after_commit", address)
            return result
        if op == "cancel_task":
            identifier = handle(args[0], child_kind)
            child = self.group._get(identifier)
            if child.consumed:
                raise Diagnostic("E_CHILD_CONSUMED", "Child handle already consumed")
            with self.store.transaction():
                saved, result = self._saved(address, op, args)
                if saved:
                    child.consumed = True
                    return result
                self.store.db.execute("UPDATE g_children SET state='cancelled' WHERE run=? AND id=?", (self.run_id, identifier))
            self.group.cancel_child(identifier)
            with self.store.transaction():
                self._save(address, op, args, None)
            self.completed += 1
            self.fault("after_commit", address)
            return None
        # List-taking ops: await_all, await_any, cancel_all
        identifiers = [handle(item, child_kind) for item in args[0]]
        seen = set()
        for ident in identifiers:
            if ident in seen:
                raise Diagnostic("E_CHILD_DUPLICATE", f"Duplicate child handle in {op}")
            seen.add(ident)
            child = self.group._get(ident)
            if child.consumed:
                raise Diagnostic("E_CHILD_CONSUMED", "Child handle already consumed")
        if op == "await_all":
            with self.store.transaction():
                saved, result = self._saved(address, op, args)
                if saved:
                    for ident in identifiers:
                        self.group._get(ident).consumed = True
                    return result
            outcomes = []
            for idx, ident in enumerate(identifiers):
                try:
                    val = self.group.await_child(ident)
                    outcomes.append(outcome(ret_type, True, val))
                except Diagnostic as exc:
                    if exc.code in {"E_CANCELLED", "E_DEADLINE"} and (self.cancellation.is_set() or time.monotonic() >= self.budget.deadline):
                        for rem in identifiers[idx + 1:]:
                            rem_child = self.group._get(rem)
                            if not rem_child.consumed:
                                rem_child.cancellation.cancel()
                        raise
                    outcomes.append(failure(ret_type, exc.code))
            with self.store.transaction():
                for ident, out_val in zip(identifiers, outcomes):
                    self._record_child_terminal_in_tx(ident, out_val)
                self._save(address, op, args, outcomes)
            self.completed += 1
            self.fault("after_commit", address)
            return outcomes
        if op == "await_any":
            ready_type = "ReadyChild<" + ret_type + ">"
            with self.store.transaction():
                saved, result = self._saved(address, op, args)
                if saved:
                    if result["tag"] == "Ok":
                        ready_idx = result["values"][0]["fields"]["index"]
                        self.group._get(identifiers[ready_idx]).consumed = True
                    return result
            if not identifiers:
                result = failure(ready_type, "E_CHILD_EMPTY")
                with self.store.transaction():
                    self._save(address, op, args, result)
                self.completed += 1
                self.fault("after_commit", address)
                return result
            ready_idx, ready_ident, ready_future = self.group.await_any(identifiers)
            try:
                child_out = outcome(ret_type, True, ready_future.result())
            except Diagnostic as exc:
                child_out = failure(ret_type, exc.code)
            ready_rec = {"$type": ready_type, "fields": {"index": ready_idx, "value": child_out}}
            result = outcome(ready_type, True, ready_rec)
            with self.store.transaction():
                self._record_child_terminal_in_tx(ready_ident, child_out)
                self._save(address, op, args, result)
            self.completed += 1
            self.fault("after_commit", address)
            return result
        # cancel_all
        with self.store.transaction():
            saved, result = self._saved(address, op, args)
            if saved:
                for ident in identifiers:
                    self.group._get(ident).consumed = True
                return result
            for ident in identifiers:
                self.store.db.execute("UPDATE g_children SET state='cancelled' WHERE run=? AND id=?", (self.run_id, ident))
        self.group.cancel_all(identifiers)
        with self.store.transaction():
            self._save(address, op, args, None)
        self.completed += 1
        self.fault("after_commit", address)
        return None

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
            if self.is_child:
                raise Diagnostic("E_CHILD", "Child cannot pause")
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
        if op == "board_seq":
            return self.boards.seq_in_tx(self.store.db, args[0])
        if op == "board_observe":
            board_name = args[0]
            self.boards.validate_label(board_name, "Board name")
            allowed = self.capabilities.grants.get("board.read", frozenset())
            if "*" not in allowed and board_name not in allowed:
                return state_value("Unknown", "Missing", "Withheld")
            present = self.boards.has_entries_in_tx(self.store.db, board_name)
            return state_value("Known", "Resident", "Allowed") if present else state_value("Unknown", "Missing", "Allowed")
        raise Diagnostic("E_INTRINSIC", "Unimplemented intrinsic")

    def finish(self, result):
        if any(not c.consumed for c in self.group.children.values()):
            raise Diagnostic("E_CHILD_UNJOINED", "Task returned without joining/cancelling child")
        if _contains_child_value(result):
            raise Diagnostic("E_HOST_VALUE", "Run result cannot contain Child handles")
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
        if not self.is_child:
            with _LIVE_HOSTS_LOCK:
                _LIVE_HOSTS.discard(self.holder["token"])
            lock_file, lock_path = self._lock_file, self._lock_path
            self._lock_file = None
            self._lock_path = None
            release_holder_lock(lock_file, lock_path)
            with self._results_lock:
                if self._results_box[0] is not None:
                    self._results_box[0].close()
                    self._results_box[0] = None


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
                    foreign_registry=None, allow_new_identity=True, detached_calls=False, max_concurrency=8):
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
    capabilities.validate_profiles()
    # Every argument is validated before the store is opened, so a rejected run leaves
    # no file and no identity row (native_revalidation_r1 O1; typed inputs per
    # durable_policy_scrutiny_r1 N3). Same predicates and messages as the evaluator,
    # which checks again when it starts.
    validate_inputs(program, entry, inputs)
    if not isinstance(run_id, str) or not RUN_ID.fullmatch(run_id):
        raise Diagnostic("E_RUN_ID", "Invalid run identity")
    if type(fuel) is not int or fuel <= 0 or type(depth_limit) is not int or not 1 <= depth_limit <= 256:
        raise Diagnostic("E_BUDGET", "Positive fuel and depth1..256 required")
    if type(max_concurrency) is not int or not 1 <= max_concurrency <= 64:
        raise Diagnostic("E_BUDGET", "Child concurrency must be 1..64")
    if not allow_new_identity and not run_exists(path, run_id):
        raise Diagnostic("E_LOCK_REQUIRED", "A new durable run identity requires --lock with a verified lockfile; "
                         "run " + run_id + " does not exist in this store and nothing was created")
    enable_boards = (
        any(e.startswith("board.") for d in program.functions.values() for e in d.effects)
        or bool(capabilities.boards)
        or "board.read" in capabilities.grants
        or "board.write" in capabilities.grants
    )
    store = GeneralStore(path, enable_boards=enable_boards)
    host = None
    try:
        host = DurableHost(store, run_id, identity, capabilities, adapter, budget, cancellation,
                           fault=fault, child_grants=child_grants, foreign_registry=foreign_registry,
                           detached_calls=detached_calls, max_concurrency=max_concurrency,
                           program=program, fuel=fuel, depth_limit=depth_limit)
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


def reconcile_foreign(path, run_id, address, adapter_executable, foreign_registry, *, timeout=30.0, clear_uncommitted=False):
    """Authoritative provider reconciliation for an uncertain `kind == "foreign"` intent.

    Invokes the trusted local host adapter executable with canonical JSON
    `{"run_id": ..., "address": ..., "intent": ...}` on stdin (30s timeout), validates the
    provider's verdict (`committed` vs `not_committed`), verifies `input_hash`, unused
    `receipt_id`, non-empty `authority`, and `validate_plain(result, endpoint.result)` against
    `foreign_registry`, then atomically commits `g_reconciliations`, `g_events`, and
    `g_provider_receipts` so restarting the run replays the settled result with 0 dupes.
    """
    from .general.checker import resolve_existing
    from .interop import Registry, file_hash, strict_json, validate_plain
    from .providers import run_bounded

    adapter_str = str(adapter_executable) if isinstance(adapter_executable, Path) else adapter_executable
    if not isinstance(adapter_str, str) or not adapter_str or "\x00" in adapter_str:
        raise Diagnostic("E_PROVIDER_CONFIG", "Foreign reconciliation adapter executable is required")
    found = shutil.which(adapter_str)
    if found is None:
        raise Diagnostic("E_PROVIDER_CONFIG", "Foreign reconciliation adapter executable unavailable")
    try:
        adapter_path = str(resolve_existing(found))
    except OSError as exc:
        raise Diagnostic("E_PROVIDER_CONFIG", "Foreign reconciliation adapter executable cannot be resolved") from exc
    if not Path(adapter_path).is_file():
        raise Diagnostic("E_PROVIDER_CONFIG", "Foreign reconciliation adapter executable unavailable")
    adapter_sha = file_hash(adapter_path)

    if isinstance(foreign_registry, (str, Path)):
        from .interop_cli import registry_from_args
        from types import SimpleNamespace
        foreign_registry = registry_from_args(SimpleNamespace(foreign_registry=Path(foreign_registry)))
    if not isinstance(foreign_registry, Registry):
        raise Diagnostic("E_FOREIGN_CONFIG", "Foreign registry is required for foreign reconciliation")

    if is_retry_marker(address):
        raise Diagnostic("E_RECEIPT_IDENTITY", "A retry marker is not an intent")

    store = GeneralStore(path)
    try:
        with store.transaction():
            run_row = store.db.execute("SELECT identity FROM g_runs WHERE id=?", (run_id,)).fetchone()
            if run_row is None:
                raise Diagnostic("E_RUN_MISSING", "No general run")
            try:
                run_identity = json.loads(run_row[0])
            except ValueError as exc:
                raise Diagnostic("E_JOURNAL", "Malformed run identity") from exc
            if not isinstance(run_identity, dict) or run_identity.get("foreign_registry") != foreign_registry.identity:
                raise Diagnostic("E_RUN_MISMATCH", "Foreign registry does not match run identity")
            row = store.db.execute("SELECT identity FROM g_intents WHERE run=? AND address=?", (run_id, address)).fetchone()
            if row is None:
                raise Diagnostic("E_RECEIPT_IDENTITY", "No uncertain intent at this address")
            try:
                intent = json.loads(row[0])
            except ValueError as exc:
                raise Diagnostic("E_JOURNAL", "Malformed intent") from exc
            if not isinstance(intent, dict):
                raise Diagnostic("E_JOURNAL", "Malformed intent")
            if store.db.execute("SELECT 1 FROM g_events WHERE run=? AND address=?", (run_id, address)).fetchone():
                raise Diagnostic("E_RECEIPT_REUSE", "Intent already completed")
            if intent.get("kind") != "foreign":
                raise Diagnostic("E_RECONCILE_UNSUPPORTED", "Foreign reconciliation adapter applies only to foreign intents")
            if intent.get("run_id") != run_id or intent.get("address") != address:
                raise Diagnostic("E_JOURNAL", "Malformed foreign intent")
            op = intent.get("operation")
            if not isinstance(op, str) or op not in foreign_registry.endpoints:
                raise Diagnostic("E_FOREIGN_SIGNATURE", "Foreign registry does not define intent operation")
            intent_input_hash = intent.get("input_hash")
            if not isinstance(intent_input_hash, str) or not intent_input_hash:
                raise Diagnostic("E_JOURNAL", "Original intent has no input hash")
            endpoint = foreign_registry.endpoints[op]
            if intent.get("endpoint") != endpoint.descriptor:
                raise Diagnostic("E_FOREIGN_SIGNATURE", "Foreign intent endpoint does not match registry")

        # Invoke external adapter outside any database lock/transaction.
        payload = canonical({"run_id": run_id, "address": address, "intent": intent}).encode("utf-8")
        with tempfile.TemporaryDirectory(prefix="primordial-reconcile-") as cwd:
            raw = run_bounded([adapter_path], payload, cwd=cwd, timeout=float(timeout), max_output=1048576)
        response = strict_json(raw)
        if not isinstance(response, dict):
            raise Diagnostic("E_RECEIPT", "Malformed foreign reconciliation response")
        status = response.get("status")
        if status == "not_committed":
            if set(response) - {"status", "receipt_id", "authority", "evidence"}:
                raise Diagnostic("E_RECEIPT", "Malformed foreign reconciliation response")
            if not clear_uncommitted:
                raise Diagnostic("E_RECONCILE_NOT_COMMITTED", "Foreign provider adapter reported intent was not committed")
            receipt_id = response.get("receipt_id")
            if not isinstance(receipt_id, str) or not receipt_id.strip():
                raise Diagnostic("E_RECEIPT", "Foreign reconciliation response requires non-empty receipt_id")
            authority = response.get("authority")
            if not isinstance(authority, str) or not authority.strip():
                raise Diagnostic("E_RECEIPT_UNVERIFIED", "Foreign reconciliation response requires non-empty authority")
            evidence = response.get("evidence")
            if evidence is None or (isinstance(evidence, (dict, list, str)) and not evidence):
                raise Diagnostic("E_RECEIPT", "Foreign reconciliation response requires evidence")
            holder = intent.get("holder")
            if holder_alive(holder):
                raise Diagnostic("E_RECONCILE_CONFLICT", "Foreign intent holder is still alive")
            evidence_record = {
                "adapter": adapter_path,
                "adapter_sha256": adapter_sha,
                "authority": authority,
                "authority_kind": "foreign-provider-adapter",
                "evidence": evidence,
                "input_hash": intent_input_hash,
                "operation": op,
                "provider_verified": True,
                "receipt_id": receipt_id,
                "registry": foreign_registry.identity,
                "status": "not_committed",
            }
            with store.transaction():
                row2 = store.db.execute("SELECT identity FROM g_intents WHERE run=? AND address=?", (run_id, address)).fetchone()
                if row2 is None or json.loads(row2[0]) != intent:
                    raise Diagnostic("E_RECEIPT_IDENTITY", "Intent changed before reconciliation commit")
                if store.db.execute("SELECT 1 FROM g_events WHERE run=? AND address=?", (run_id, address)).fetchone():
                    raise Diagnostic("E_RECEIPT_REUSE", "Intent already completed")
                if store.db.execute("SELECT 1 FROM g_reconciliations WHERE receipt_id=?", (receipt_id,)).fetchone():
                    raise Diagnostic("E_RECEIPT_REUSE", "Receipt was already used")
                if store.db.execute("SELECT 1 FROM g_provider_receipts WHERE run=? AND address=?", (run_id, address)).fetchone():
                    raise Diagnostic("E_RECEIPT_REUSE", "Receipt already exists for intent")
                prefix = address + RETRY_MARK
                prior = store.db.execute(
                    "SELECT count(*) FROM g_intents WHERE run=? AND substr(address, 1, length(?)) = ?",
                    (run_id, prefix, prefix),
                ).fetchone()[0]
                cleared_addr = retry_address(address, prior + 1)
                store.db.execute(
                    "INSERT INTO g_reconciliations VALUES (?,?,?,?)",
                    (receipt_id, run_id, cleared_addr, canonical(evidence_record)),
                )
                store.db.execute(
                    "UPDATE g_intents SET address=? WHERE run=? AND address=?",
                    (cleared_addr, run_id, address),
                )
            return {
                "status": "cleared_uncommitted",
                "authority_kind": "foreign-provider-adapter",
                "provider_verified": True,
                "run_id": run_id,
                "address": address,
                "cleared_address": cleared_addr,
                "receipt_id": receipt_id,
                "operation": op,
            }
        if status != "committed":
            raise Diagnostic("E_RECEIPT", "Foreign reconciliation response status must be committed or not_committed")

        required = {"status", "receipt_id", "authority", "evidence", "input_hash", "result"}
        if set(response) != required:
            raise Diagnostic("E_RECEIPT", "Incomplete foreign reconciliation response")
        receipt_id = response["receipt_id"]
        if not isinstance(receipt_id, str) or not receipt_id.strip():
            raise Diagnostic("E_RECEIPT", "Foreign reconciliation response requires non-empty receipt_id")
        authority = response["authority"]
        if not isinstance(authority, str) or not authority.strip():
            raise Diagnostic("E_RECEIPT_UNVERIFIED", "Foreign reconciliation response requires non-empty authority")
        evidence = response["evidence"]
        if evidence is None or (isinstance(evidence, (dict, list, str)) and not evidence):
            raise Diagnostic("E_RECEIPT", "Foreign reconciliation response requires evidence")
        if not isinstance(response["input_hash"], str) or response["input_hash"] != intent_input_hash:
            raise Diagnostic("E_RECEIPT_IDENTITY", "Reconciliation response input_hash does not match intent")
        result = validate_plain(response["result"], endpoint.result)
        encoded_result = canonical(result)
        value_hash = digest(encoded_result)

        evidence_record = {
            "adapter": adapter_path,
            "adapter_sha256": adapter_sha,
            "authority": authority,
            "authority_kind": "foreign-provider-adapter",
            "evidence": evidence,
            "input_hash": intent_input_hash,
            "operation": op,
            "provider_verified": True,
            "receipt_id": receipt_id,
            "registry": foreign_registry.identity,
            "value_hash": value_hash,
        }
        provider_receipt = {
            "authority": authority,
            "authority_kind": "foreign-provider-adapter",
            "kind": "foreign-reconciliation",
            "opaque_external_effects": True,
            "operation": op,
            "receipt_id": receipt_id,
            "registry": foreign_registry.identity,
            "value_hash": value_hash,
            "verified_provenance": True,
        }

        with store.transaction():
            row2 = store.db.execute("SELECT identity FROM g_intents WHERE run=? AND address=?", (run_id, address)).fetchone()
            if row2 is None or json.loads(row2[0]) != intent:
                raise Diagnostic("E_RECEIPT_IDENTITY", "Intent changed before reconciliation commit")
            if store.db.execute("SELECT 1 FROM g_events WHERE run=? AND address=?", (run_id, address)).fetchone():
                raise Diagnostic("E_RECEIPT_REUSE", "Intent already completed")
            if store.db.execute("SELECT 1 FROM g_reconciliations WHERE receipt_id=?", (receipt_id,)).fetchone():
                raise Diagnostic("E_RECEIPT_REUSE", "Receipt was already used")
            if store.db.execute("SELECT 1 FROM g_provider_receipts WHERE run=? AND address=?", (run_id, address)).fetchone():
                raise Diagnostic("E_RECEIPT_REUSE", "Receipt already exists for intent")
            store.db.execute(
                "INSERT INTO g_reconciliations VALUES (?,?,?,?)",
                (receipt_id, run_id, address, canonical(evidence_record)),
            )
            store.db.execute(
                "INSERT INTO g_events VALUES (?,?,?,?,?)",
                (run_id, address, op, intent_input_hash, encoded_result),
            )
            store.db.execute(
                "INSERT INTO g_provider_receipts VALUES (?,?,?)",
                (run_id, address, canonical(provider_receipt)),
            )
        return {
            "status": "reconciled",
            "authority_kind": "foreign-provider-adapter",
            "provider_verified": True,
            "run_id": run_id,
            "address": address,
            "receipt_id": receipt_id,
            "operation": op,
            "result": result,
        }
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
