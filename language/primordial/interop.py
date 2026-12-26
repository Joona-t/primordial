# SPDX-License-Identifier: AGPL-3.0-or-later
"""Host registered, typed foreign observations. Never a source import facility."""
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import sys
import tempfile
from types import MappingProxyType
from urllib.parse import urlsplit
from .frontend import Diagnostic
from .general import Type, Intrinsic
from .general.checker import resolve_existing
from .capabilities import ALL_EFFECTS
from .runtime import canonical, digest
from .providers import run_bounded

ABI = "primordial-foreign-1"
REGISTRY_V2 = "primordial-registry-2"
BROKER_SEMANTICS = "primordial-transport-1"


def foreign_type(text, depth=0):
    if not isinstance(text, str) or depth > 32:
        raise Diagnostic("E_FOREIGN_CONFIG", "Invalid foreign type")
    if text in {"Text", "I64", "Bool", "Unit"}:
        return Type(text)
    for name in ("List", "Outcome"):
        if text.startswith(name + "<") and text.endswith(">"):
            return Type(name, (foreign_type(text[len(name)+1:-1], depth+1),))
    raise Diagnostic("E_FOREIGN_CONFIG", "Foreign ABI accepts plain types only; opaque/nominal types require a separate host bridge")


def validate_plain(value, ty, depth=0):
    if depth > 64:
        raise Diagnostic("E_FOREIGN_VALUE", "Foreign value nesting exceeds64")
    valid = False
    if ty.name == "Text":
        valid = type(value) is str
        if valid:
            try: valid = len(value.encode("utf-8")) <= 1048576
            except UnicodeError: valid = False
    elif ty.name == "I64": valid = type(value) is int and -(2**63) <= value < 2**63
    elif ty.name == "Bool": valid = type(value) is bool
    elif ty.name == "Unit": valid = value is None
    elif ty.name == "List":
        valid = type(value) is list and len(value) <= 100000
        if valid:
            for item in value: validate_plain(item, ty.args[0], depth+1)
    elif ty.name == "Outcome":
        valid = (type(value) is dict and set(value) == {"$type", "tag", "values"}
                 and value["$type"] == str(ty) and value["tag"] in ("Ok", "Err")
                 and type(value["values"]) is list and len(value["values"]) == 1)
        if valid: validate_plain(value["values"][0], ty.args[0] if value["tag"] == "Ok" else Type("Text"), depth+1)
    if not valid:
        raise Diagnostic("E_FOREIGN_VALUE", "Foreign observation does not match " + str(ty))
    return value


def strict_json(raw):
    def pairs(items):
        result = {}
        for k,v in items:
            if k in result: raise ValueError("duplicate key")
            result[k] = v
        return result
    try:
        return json.loads(raw, object_pairs_hook=pairs, parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite")))
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise Diagnostic("E_FOREIGN_PROTOCOL", "Invalid bounded JSON response") from exc


def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""): h.update(chunk)
    return h.hexdigest()


def direct_script_index(argv, interpreter):
    """Locate a Python script after interpreter flags, without resolving imports."""
    if interpreter.startswith(("python", "pypy")):
        index = 1
        while index < len(argv):
            arg = argv[index]
            if arg == "--": return index + 1 if index + 1 < len(argv) else None
            if arg.startswith(("-c", "-m")): return None
            if arg in {"-W", "-X"}: index += 2; continue
            if arg.startswith("-"): index += 1; continue
            return index
        return None
    if (interpreter.startswith(("node", "ruby", "bash")) and len(argv) > 1
            and not argv[1].startswith("-")):
        return 1
    return None


@dataclass(frozen=True)
class Endpoint:
    name: str
    params: tuple
    result: Type
    effects: frozenset
    encoded: str

    @property
    def descriptor(self): return json.loads(self.encoded)

    @property
    def intrinsic(self): return Intrinsic(self.name, self.params, self.result, self.effects)

    def validate_args(self, args):
        if type(args) is not list or len(args) != len(self.params):
            raise Diagnostic("E_FOREIGN_VALUE", "Foreign argument arity mismatch")
        for value, ty in zip(args, self.params): validate_plain(value, ty)
        if len(canonical(args).encode()) > 1048576:
            raise Diagnostic("E_LIMIT", "Foreign arguments exceed1MiB")

    def admit(self, capabilities, declared):
        config = self.descriptor
        for effect, resource in config["scopes"].items(): capabilities.admit(effect, resource, declared)

    def verify_files(self):
        config = self.descriptor
        try:
            for alias, target in config.get("path_bindings", {}).items():
                if str(resolve_existing(alias)) != target:
                    raise Diagnostic("E_FOREIGN_IDENTITY", "Registered dependency path changed target")
            for path, expected in config["files"].items():
                if str(resolve_existing(path)) != path or file_hash(path) != expected:
                    raise Diagnostic("E_FOREIGN_IDENTITY", "Registered executable/dependency changed")
        except OSError as exc:  # resolve_existing reports a symlink loop as OSError(ELOOP) on every Python
            raise Diagnostic("E_FOREIGN_IDENTITY", "Registered file is missing or no longer resolves") from exc

    def invoke(self, args, *, cancellation, budget):
        self.verify_files()
        config = self.descriptor
        transport = config["transport"]
        if transport in {"python", "rust"}:
            argv = config["argv"]
            payload = {"abi": ABI, "arguments": args}
        else:
            argv = [sys.executable, str(Path(__file__).with_name("interop_broker.py"))]
            payload = {"config": config, "arguments": args}
        with tempfile.TemporaryDirectory(prefix="primordial-foreign-") as cwd:
            raw = run_bounded(argv, canonical(payload).encode(), cwd=cwd,
                timeout=config["timeout"], max_output=config["max_output"],
                cancellation=cancellation, budget=budget)
        envelope = strict_json(raw)
        if type(envelope) is not dict or set(envelope) != {"value"}:
            raise Diagnostic("E_FOREIGN_PROTOCOL", "Foreign response must be exactly {value: ...}")
        return validate_plain(envelope["value"], self.result)


class Registry:
    def __init__(self, entries, *, version=1):
        from .general_runtime import SIGNATURES
        if type(version) is not int or version not in {1, 2}:
            raise Diagnostic("E_FOREIGN_VERSION", "Unsupported registry version; retain the original configuration for existing journals")
        if type(entries) is not list or len(entries) > 256:
            raise Diagnostic("E_FOREIGN_CONFIG", "Registry requires at most256 entries")
        endpoints = {}
        for entry in entries:
            if type(entry) is not dict:
                raise Diagnostic("E_FOREIGN_CONFIG", "Registry entry must be an object")
            allowed = {"name", "params", "result", "revision", "transport", "argv", "dependencies",
                       "url", "tool", "parameter_names", "scopes", "timeout", "max_output"}
            if set(entry) - allowed:
                raise Diagnostic("E_FOREIGN_CONFIG", "Unknown registry fields")
            c = json.loads(canonical(entry))
            name = c.get("name")
            if not isinstance(name,str) or not re.fullmatch(r"foreign_[A-Za-z0-9_]+",name) or name in endpoints or name in SIGNATURES:
                raise Diagnostic("E_FOREIGN_CONFIG", "Foreign names must be unique foreign_ identifiers")
            if not isinstance(c.get("revision"),str) or not c["revision"].strip():
                raise Diagnostic("E_FOREIGN_CONFIG", "Host semantic revision required")
            if type(c.get("params")) is not list or len(c["params"]) > 64:
                raise Diagnostic("E_FOREIGN_CONFIG", "Explicit parameter types required")
            params = tuple(foreign_type(x) for x in c["params"])
            result = foreign_type(c.get("result"))
            scopes = c.setdefault("scopes", {})
            if type(scopes) is not dict or any(e not in ALL_EFFECTS or not isinstance(r,str) or not r for e,r in scopes.items()):
                raise Diagnostic("E_FOREIGN_CONFIG", "Explicit effect/resource scopes required")
            if "foreign.call" in scopes and scopes["foreign.call"] != name:
                raise Diagnostic("E_FOREIGN_CONFIG", "foreign.call scope must equal registration name")
            scopes["foreign.call"] = name
            timeout = c.setdefault("timeout", 10)
            limit = c.setdefault("max_output", 65536)
            if type(timeout) not in (int,float) or not math.isfinite(timeout) or timeout <= 0 or type(limit) is not int or not 1 <= limit <= 1048576:
                raise Diagnostic("E_FOREIGN_CONFIG", "Positive timeout and output bound up to1MiB required")
            transport = c.get("transport")
            if transport not in {"python", "rust", "mcp", "http"}:
                raise Diagnostic("E_FOREIGN_CONFIG", "Unknown foreign transport")
            dependencies = c.pop("dependencies", [])
            if type(dependencies) is not list or any(not isinstance(p,str) for p in dependencies):
                raise Diagnostic("E_FOREIGN_CONFIG", "Dependencies must be host paths")
            # Absolute lexical paths retain aliases (and any '..') for resolution
            # checks; canonical paths are the actual invocation/hash identities.
            dependency_paths = {}
            try:
                for path in dependencies:
                    dependency_paths[str(Path(path).absolute())] = str(resolve_existing(path))
            except OSError as exc:
                raise Diagnostic("E_FOREIGN_CONFIG", "Dependency path cannot be resolved") from exc
            files = set(dependency_paths.values())
            bindings = {alias:target for alias,target in dependency_paths.items() if alias != target}
            if bindings:
                c["path_bindings"] = bindings
            if transport != "http":
                argv = c.get("argv")
                if type(argv) is not list or not argv or any(not isinstance(a,str) for a in argv):
                    raise Diagnostic("E_FOREIGN_CONFIG", "Host argv required")
                executable = shutil.which(argv[0])
                if executable is None: raise Diagnostic("E_FOREIGN_CONFIG", "Executable unavailable")
                try: argv[0] = str(resolve_existing(executable))
                except OSError as exc: raise Diagnostic("E_FOREIGN_CONFIG", "Executable unavailable") from exc
                files.add(argv[0])
                interpreter = Path(argv[0]).name.lower()
                script_index = direct_script_index(argv, interpreter)
                for index, arg in enumerate(argv[1:], 1):
                    declared = dependency_paths.get(str(Path(arg).absolute()))
                    direct = index == script_index
                    recognized = Path(arg).suffix in {".py", ".js", ".mjs", ".sh", ".rb"} and Path(arg).is_file()
                    if declared or direct or recognized:
                        try:
                            target = declared or str(resolve_existing(arg))
                        except OSError as exc:
                            raise Diagnostic("E_FOREIGN_CONFIG", "Direct script path cannot be resolved") from exc
                        # Execute the very path whose bytes are committed. A loaded
                        # registration never follows a subsequently retargeted alias.
                        argv[index] = target
                        files.add(target)
                # Dynamically loaded imports still require explicit dependency
                # declarations; this is not a hermetic interpreter environment.
                if "url" in c: raise Diagnostic("E_FOREIGN_CONFIG", "URL belongs only to HTTP transport")
            else:
                if "argv" in c: raise Diagnostic("E_FOREIGN_CONFIG", "HTTP does not accept argv")
                url = c.get("url")
                if not isinstance(url, str) or any(ord(ch) <= 32 or ord(ch) == 127 for ch in url):
                    raise Diagnostic("E_FOREIGN_CONFIG", "URL must be a host string without whitespace/control characters")
                try:
                    u = urlsplit(url); _ = u.port
                except ValueError as exc: raise Diagnostic("E_FOREIGN_CONFIG", "Invalid URL") from exc
                if (u.scheme not in {"http","https"} or not u.hostname or u.username or u.password or u.fragment
                        or (u.scheme == "http" and u.hostname not in {"127.0.0.1","::1","localhost"})):
                    raise Diagnostic("E_FOREIGN_CONFIG", "Exact HTTPS or loopback HTTP URL required; no credentials/fragment")
                c["method"] = "POST"
            if transport == "mcp":
                names = c.get("parameter_names")
                if (not isinstance(c.get("tool"),str) or not c["tool"] or type(names) is not list
                        or len(names) != len(params)
                        or any(not isinstance(n,str) or not n for n in names) or len(set(names)) != len(names)):
                    raise Diagnostic("E_FOREIGN_CONFIG", "MCP requires fixed tool and unique parameter names")
                c["protocol_version"] = "2025-03-26"
            elif "tool" in c or "parameter_names" in c:
                raise Diagnostic("E_FOREIGN_CONFIG", "Tool configuration belongs only to MCP")
            if version == 1 and transport in {"mcp","http"}:
                files.add(str(Path(__file__).with_name("interop_broker.py").resolve()))
                files.add(str(Path(sys.executable).resolve()))
            c["files"] = {p:file_hash(p) for p in sorted(files)}
            c["abi"] = ABI
            if version == 2:
                # Explicit host opt-in trusts transport semantic compatibility
                # across engines. User-selected files/scopes are still byte-pinned.
                c["registry"] = REGISTRY_V2
                c["broker_semantics"] = BROKER_SEMANTICS
            endpoints[name] = Endpoint(name, params, result, frozenset(scopes), canonical(c))
        self.version = version
        self.endpoints = MappingProxyType(endpoints)
        self.identity = digest(canonical({name:ep.descriptor for name,ep in sorted(endpoints.items())}))

    def intrinsics(self): return {name:ep.intrinsic for name,ep in self.endpoints.items()}

    def validate_program(self, program):
        for name, ep in self.endpoints.items():
            if program.intrinsics.get(name) != ep.intrinsic:
                raise Diagnostic("E_FOREIGN_SIGNATURE", "Checked program and runtime registry signatures differ")
