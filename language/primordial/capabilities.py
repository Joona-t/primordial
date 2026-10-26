"""Host-owned, resource-scoped authority. Source values never create grants."""
import os
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from urllib.parse import urlsplit
from .frontend import Diagnostic

ALL_EFFECTS = frozenset({"store.read", "store.write", "outbox.write", "model.call",
    "file.read", "state.read", "state.write", "task.spawn", "task.join", "task.cancel",
    "mailbox.send", "mailbox.receive", "mailbox.read", "foreign.call"})


@dataclass(frozen=True)
class Capabilities:
    grants: object = field(default_factory=dict)
    files: object = field(default_factory=dict)
    root: object = None
    mailboxes: object = field(default_factory=dict)

    def __post_init__(self):
        normalized = {}
        for effect, resources in self.grants.items():
            if effect not in ALL_EFFECTS:
                raise Diagnostic("E_GRANT_UNKNOWN", "Unknown effect: " + effect)
            if not isinstance(resources, (list, tuple, set, frozenset)) or not all(isinstance(r, str) and r for r in resources):
                raise Diagnostic("E_SCOPE", "Grant scopes must be nonempty names")
            normalized[effect] = frozenset(resources)
        root = Path(self.root).resolve() if self.root is not None else None
        object.__setattr__(self, "grants", MappingProxyType(normalized))
        object.__setattr__(self, "files", MappingProxyType(dict(self.files)))
        object.__setattr__(self, "root", root)
        boxes = dict(self.mailboxes)
        if any(not isinstance(k, str) or not k or type(v) is not int or v < 1 for k, v in boxes.items()):
            raise Diagnostic("E_SCOPE", "Mailbox capacities must be positive integers")
        object.__setattr__(self, "mailboxes", MappingProxyType(boxes))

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
        child = Capabilities(grants, self.files, self.root, self.mailboxes)
        for effect, resources in child.grants.items():
            parent = self.grants.get(effect, frozenset())
            if "*" not in parent and ("*" in resources or not resources <= parent):
                raise Diagnostic("E_DELEGATION", "Child cannot widen host authority")
        return child

    def file_path(self, name, declared=None):
        self.admit("file.read", name, declared)
        if name not in self.files or self.root is None:
            raise Diagnostic("E_SCOPE", "Unknown host file resource")
        configured = Path(self.files[name])
        if ".." in configured.parts:
            raise Diagnostic("E_SCOPE", "Parent traversal is not an admitted file resource")
        path = configured if configured.is_absolute() else self.root / configured
        resolved = path.resolve(strict=True)
        if not resolved.is_relative_to(self.root) or not resolved.is_file():
            raise Diagnostic("E_SCOPE", "File resource escapes host root")
        return resolved

    def read_file(self, name, declared=None, limit=1048576):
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
