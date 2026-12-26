# SPDX-License-Identifier: AGPL-3.0-or-later
"""Host-owned, resource-scoped authority. Source values never create grants."""
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from urllib.parse import urlsplit
from .frontend import Diagnostic
from .general.checker import resolve_existing, resolve_path
from .general.evaluator import host_stack

ALL_EFFECTS = frozenset({"store.read", "store.write", "outbox.write", "model.call",
    "file.read", "state.read", "state.write", "task.spawn", "task.join", "task.cancel",
    "mailbox.send", "mailbox.receive", "mailbox.read", "foreign.call",
    "board.read", "board.write"})

DEFAULT_BOARD_CAPACITY = 10000

# Host input files (`--input-file`) are bounded to 16 MiB in both engines, matching the
# text value limit (owner decision 2026-10-27; ops/decisions/native-input-boundaries.md).
# Source, IR, provider, foreign and configuration-file limits are separate and unchanged.
HOST_INPUT_FILE_LIMIT = 16 * 1048576
# Host configuration files (capabilities, receipts) stay at 1 MiB in both engines.
HOST_CONFIG_FILE_LIMIT = 1048576


def read_input_file(path):
    """Read a host JSON input file for `run --input-file` under the 16 MiB host bound.

    The same bytes, code and message as the native CLI: a file of exactly the bound is
    read, one byte more is E_LIMIT before any store is opened. Decoding is UTF-8.
    """
    with open(path, "rb") as source:
        raw = source.read(HOST_INPUT_FILE_LIMIT + 1)
    if len(raw) > HOST_INPUT_FILE_LIMIT:
        raise Diagnostic("E_LIMIT", "Host input file exceeds 16 MiB")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise Diagnostic("E_ENCODING", "Input file must be valid UTF-8") from exc


# Host JSON inputs (`--inputs`, `--input-file`) are parsed as strictly as the native codec
# (`codec::parse_inputs`): more than 2048 open containers (the outer object counts), a
# non-finite number (NaN, Infinity, -Infinity, 1e999) or a lone surrogate is E_INPUT on
# both engines whatever the Python version; duplicate keys keep the last value, as there.
# boundary_revalidation_r2 found the reference lenient here (design/host-input-boundary.md,
# repair round 3); checked through both CLIs by tests/test_input_boundary.py.
JSON_NESTING_LIMIT = 2048
_JSON_STRING = re.compile(r'"[^"\\]*(?:\\.[^"\\]*)*"', re.DOTALL)
_JSON_BRACKET = re.compile(r"[\[\]{}]")
_SURROGATE = re.compile("[\ud800-\udfff]")
_SURROGATE_ESCAPE = re.compile(r"\\u[dD][89a-fA-F]")


def _nonfinite(token):
    raise ValueError("Nonfinite number")


def _finite_float(token):
    value = float(token)
    if value != value or value in (float("inf"), float("-inf")):
        raise ValueError("Nonfinite number")
    return value


def _nesting_exceeds(text, bound):
    """True when more than `bound` containers are open at once, strings skipped, as the native pre-scan counts."""
    skeleton = _JSON_STRING.sub("", text)
    if skeleton.count("[") + skeleton.count("{") <= bound:
        return False
    depth = 0
    for match in _JSON_BRACKET.finditer(skeleton):
        if match.group() in "[{":
            depth += 1
            if depth > bound:
                return True
        elif depth:
            depth -= 1
    return False


def _holds_lone_surrogate(value):
    """A decoded key or string holding a surrogate code point, which no valid JSON text can carry."""
    pending = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            if _SURROGATE.search(item):
                return True
        elif isinstance(item, dict):
            pending.extend(item.keys())
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
    return False


def _integer_like_native(literal):
    """serde_json's reading of a JSON integer literal, so the typed check sees what the native codec sees.

    `-0` is the float -0.0 (serde_json keeps the sign); a literal outside i64..u64 is an f64; one
    beyond f64's range is non-finite and refused as E_INPUT like `1e999`. Python's own `int` kept
    `-0` as 0 and a 400-digit literal exact, so the engines named these two shapes differently
    (boundary_revalidation_r3). Primordial has no float type, so a float here is always E_INPUT_TYPE.
    """
    if literal == '-0':
        return -0.0
    value = int(literal)
    if -(1 << 63) <= value <= (1 << 64) - 1:
        return value
    as_float = float(literal)
    if as_float in (float('inf'), float('-inf')):
        raise ValueError('Nonfinite number')
    return as_float


def parse_inputs(text):
    """Parse host JSON inputs with the native codec's strictness.

    E_INPUT "Inputs must be valid JSON" for malformed text, trailing data, more than
    JSON_NESTING_LIMIT open containers, a non-finite number (including an integer literal beyond
    f64) or a lone surrogate, so the typed check (E_INPUT_TYPE) only ever sees values both engines
    parse alike; integer literals are read as serde_json reads them (`_integer_like_native`).
    """
    if _nesting_exceeds(text, JSON_NESTING_LIMIT):
        raise Diagnostic("E_INPUT", "Inputs must be valid JSON")
    try:
        # CPython 3.11's decoder spends one host frame per container; the shared bound,
        # not the interpreter's default recursion limit, decides what is accepted.
        with host_stack(JSON_NESTING_LIMIT + 64):
            value = json.loads(text, parse_float=_finite_float, parse_constant=_nonfinite, parse_int=_integer_like_native)
    except (ValueError, RecursionError) as exc:
        raise Diagnostic("E_INPUT", "Inputs must be valid JSON") from exc
    if (_SURROGATE_ESCAPE.search(text) or _SURROGATE.search(text)) and _holds_lone_surrogate(value):
        raise Diagnostic("E_INPUT", "Inputs must be valid JSON")
    return value


@dataclass(frozen=True)
class Capabilities:
    grants: object = field(default_factory=dict)
    files: object = field(default_factory=dict)
    root: object = None
    mailboxes: object = field(default_factory=dict)
    boards: object = field(default_factory=dict)
    child_profiles: object = field(default_factory=dict)

    def __post_init__(self):
        normalized = {}
        for effect, resources in self.grants.items():
            if effect not in ALL_EFFECTS:
                raise Diagnostic("E_GRANT_UNKNOWN", "Unknown effect: " + effect)
            if not isinstance(resources, (list, tuple, set, frozenset)) or not all(isinstance(r, str) and r for r in resources):
                raise Diagnostic("E_SCOPE", "Grant scopes must be nonempty names")
            normalized[effect] = frozenset(resources)
        root = None
        if self.root is not None:
            # Like the native engine (`canonicalize().unwrap_or(absolute)`): a root that cannot be resolved,
            # absent or a symlink loop, is kept as an absolute path on every interpreter and every file read
            # under it fails closed in file_path/read_file (E_FILE_READ). Before Python 3.13 a bare
            # Path.resolve raised RuntimeError on a loop here.
            try:
                root = resolve_path(self.root)
            except OSError:
                root = Path(self.root).absolute()
        object.__setattr__(self, "grants", MappingProxyType(normalized))
        object.__setattr__(self, "files", MappingProxyType(dict(self.files)))
        object.__setattr__(self, "root", root)
        boxes = dict(self.mailboxes)
        if any(not isinstance(k, str) or not k or type(v) is not int or v < 1 for k, v in boxes.items()):
            raise Diagnostic("E_SCOPE", "Mailbox capacities must be positive integers")
        object.__setattr__(self, "mailboxes", MappingProxyType(boxes))
        boards = {}
        for k, v in dict(self.boards).items():
            if not isinstance(k, str) or not k:
                raise Diagnostic("E_SCOPE", "Board capacities must be positive integers")
            if isinstance(v, dict):
                if set(v) != {"capacity"} or type(v["capacity"]) is not int or v["capacity"] < 1:
                    raise Diagnostic("E_SCOPE", "Board capacities must be positive integers")
                cap = v["capacity"]
            elif type(v) is int and v >= 1:
                cap = v
            else:
                raise Diagnostic("E_SCOPE", "Board capacities must be positive integers")
            boards[k] = cap
        object.__setattr__(self, "boards", MappingProxyType(boards))
        profiles = {}
        for pname, spec in dict(self.child_profiles).items():
            if not isinstance(pname, str) or not pname or not isinstance(spec, dict):
                raise Diagnostic("E_CONFIG", "Invalid child_profiles entry")
            if "grants" in spec:
                if set(spec) != {"grants"} or not isinstance(spec["grants"], dict):
                    raise Diagnostic("E_CONFIG", "child_profiles entry must have only grants")
                raw_grants = spec["grants"]
            else:
                raw_grants = spec
            # Validate effect names & scope lists eagerly via Capabilities.
            validated = Capabilities(raw_grants)
            profiles[pname] = validated.grants
        object.__setattr__(self, "child_profiles", MappingProxyType(profiles))

    def validate_profiles(self):
        for pname in self.child_profiles:
            self.delegate_profile(pname)

    @classmethod
    def unrestricted_names(cls, effects):
        # Explicit host convenience, not a default and not source authority.
        return cls({effect: {"*"} for effect in effects})

    def admit(self, effect, resource="default", declared=None):
        if declared is not None and effect not in declared:
            raise Diagnostic("E_EFFECT", "Task did not declare " + effect)
        allowed = self.grants.get(effect, frozenset())
        if resource not in allowed and "*" not in allowed:
            raise Diagnostic("E_PERMISSION", "Host did not grant " + effect + " on " + resource)

    def delegate(self, grants):
        child = Capabilities(grants, self.files, self.root, self.mailboxes, self.boards,
                             {k: {"grants": dict(v)} for k, v in self.child_profiles.items()})
        for effect, resources in child.grants.items():
            parent = self.grants.get(effect, frozenset())
            if "*" not in parent and ("*" in resources or not resources <= parent):
                raise Diagnostic("E_DELEGATION", "Child cannot widen host authority")
        return child

    def delegate_profile(self, profile_name):
        if profile_name not in self.child_profiles:
            raise Diagnostic("E_SCOPE", "Unknown child capability profile: " + str(profile_name))
        return self.delegate(dict(self.child_profiles[profile_name]))

    def board_capacity(self, name, effect, declared=None):
        self.admit(effect, name, declared)
        return self.boards.get(name, DEFAULT_BOARD_CAPACITY)

    def file_path(self, name, declared=None):
        self.admit("file.read", name, declared)
        if name not in self.files or self.root is None:
            raise Diagnostic("E_SCOPE", "Unknown host file resource")
        configured = Path(self.files[name])
        if ".." in configured.parts:
            raise Diagnostic("E_SCOPE", "Parent traversal is not an admitted file resource")
        path = configured if configured.is_absolute() else self.root / configured
        # A symlink loop is OSError(ELOOP) on every supported Python here (before 3.13
        # pathlib raised RuntimeError); callers map OSError to E_FILE_READ.
        resolved = resolve_existing(path)
        if not resolved.is_relative_to(self.root) or not resolved.is_file():
            raise Diagnostic("E_SCOPE", "File resource escapes host root")
        return resolved

    def read_file(self, name, declared=None, limit=HOST_INPUT_FILE_LIMIT):
        # The caller decides what the length means (read_text refuses over 1 MiB in
        # both engines); the default only bounds how much is read: limit + 1 bytes.
        resolved = self.file_path(name, declared)
        relative = resolved.relative_to(self.root)
        # Walk using directory descriptors and O_NOFOLLOW. Replacing a path with
        # an escaping symlink between admission and open does not grant access.
        descriptor = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            for component in relative.parts[:-1]:
                next_fd = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=descriptor)
                os.close(descriptor); descriptor = next_fd
            fd = os.open(relative.parts[-1], os.O_RDONLY | os.O_NOFOLLOW, dir_fd=descriptor)
            with os.fdopen(fd, "rb") as stream:
                return stream.read(limit + 1)
        finally:
            os.close(descriptor)

    def mailbox_capacity(self, name, effect, declared=None):
        self.admit(effect, name, declared)
        if name not in self.mailboxes:
            raise Diagnostic("E_SCOPE", "Unknown host mailbox")
        return self.mailboxes[name]

    def admit_url(self, effect, url, declared=None):
        parsed = urlsplit(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
            raise Diagnostic("E_SCOPE", "Invalid scoped URL")
        # Exact origins; redirects must be admitted separately by the caller.
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        origin = f"{parsed.scheme}://{parsed.hostname}:{port}"
        self.admit(effect, origin, declared)
        return origin
