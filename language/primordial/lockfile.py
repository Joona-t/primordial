# SPDX-License-Identifier: AGPL-3.0-or-later
"""Content-identity lockfile for Primordial module closures.

The loader already resolves imports under a host root and binds the closure hash into
durable run identity. The lockfile adds a committed statement of exactly which bytes a
program depends on, verified before anything is loaded, stored or compiled. Paths are
relative and derived from logical module names, so the lock does not depend on where
the package lives. See design/lockfile.md.
"""
import hashlib
import json
import os
from pathlib import Path
import tempfile

from .frontend import Diagnostic, MAX_SOURCE_BYTES
from .general import load, SEMANTICS
from .general.checker import resolve_existing, resolve_path

SCHEMA = 'primordial-lock-1'
MAX_LOCK_BYTES = 4 * 1024 * 1024


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(',', ':'))


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def module_relative_path(name):
    return '/'.join(name.split('.')) + '.prm'


def resolve_root(path, root):
    try:
        path = resolve_path(path)
        root = resolve_path(root) if root else path.parent
    except OSError:
        raise Diagnostic('E_LOCK_ENTRY', 'Entry source or package root cannot be resolved')
    try:
        entry_path = path.relative_to(root).as_posix()
    except ValueError:
        raise Diagnostic('E_LOCK_ENTRY', 'Entry source escapes package root')
    return path, root, entry_path


def lock_from_program(program, path, root=None):
    """Describe a loaded closure as a lock document; every path is relative to the root."""
    path, root, entry_path = resolve_root(path, root)
    modules = {}
    identities = {}
    for name, module in sorted(program.modules.items()):
        relative = entry_path if name == program.entry_module else module_relative_path(name)
        location = root / relative
        try:
            real = resolve_existing(location)
            real.relative_to(root)
        except (OSError, ValueError):
            raise Diagnostic('E_LOCK_ESCAPE', 'Module ' + name + ' is missing or escapes the package root')
        raw = module.source.encode('utf-8')
        stat = real.stat()
        identity = (stat.st_dev, stat.st_ino)
        if identity in identities:
            raise Diagnostic('E_LOCK_COLLISION', 'Modules ' + identities[identity] + ' and ' + name + ' resolve to one file')
        identities[identity] = name
        modules[name] = {'path': relative, 'sha256': sha256(raw), 'bytes': len(raw), 'imports': sorted(module.imports)}
    document = {'schema': SCHEMA, 'semantics': program.semantics, 'entry': program.entry_module, 'entry_path': entry_path,
                'modules': modules, 'closure_hash': program.closure_hash}
    document['lock_hash'] = sha256(canonical(document).encode('utf-8'))
    return document


def build_lock(path, root=None, intrinsics=None):
    path, root, _ = resolve_root(path, root)
    program = load(path, root=root, intrinsics=intrinsics)
    return lock_from_program(program, path, root)


def read_lock(lock_path):
    lock_path = Path(lock_path)
    try:
        with lock_path.open('rb') as stream:
            raw = stream.read(MAX_LOCK_BYTES + 1)
    except OSError as exc:
        raise Diagnostic('E_LOCK_MISSING', 'Lockfile cannot be read: ' + str(exc))
    if len(raw) > MAX_LOCK_BYTES:
        raise Diagnostic('E_LOCK_INVALID', 'Lockfile exceeds 4 MiB')
    try:
        document = json.loads(raw.decode('utf-8'))
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise Diagnostic('E_LOCK_INVALID', 'Lockfile is not valid JSON')
    if not isinstance(document, dict):
        raise Diagnostic('E_LOCK_INVALID', 'Lockfile must be a JSON object')
    if document.get('schema') != SCHEMA:
        raise Diagnostic('E_LOCK_SCHEMA', 'Unsupported lockfile schema')
    if document.get('semantics') != SEMANTICS:
        raise Diagnostic('E_LOCK_SCHEMA', 'Lockfile semantics do not match this implementation')
    required = {'schema', 'semantics', 'entry', 'entry_path', 'modules', 'closure_hash', 'lock_hash'}
    if set(document) != required:
        raise Diagnostic('E_LOCK_INVALID', 'Lockfile has unexpected or missing fields')
    recorded = document['lock_hash']
    body = {key: value for key, value in document.items() if key != 'lock_hash'}
    if not isinstance(recorded, str) or sha256(canonical(body).encode('utf-8')) != recorded:
        raise Diagnostic('E_LOCK_INVALID', 'Lockfile hash does not match its content')
    modules = document['modules']
    if not isinstance(modules, dict) or not modules:
        raise Diagnostic('E_LOCK_INVALID', 'Lockfile lists no modules')
    for name, entry in modules.items():
        if not isinstance(entry, dict) or set(entry) != {'path', 'sha256', 'bytes', 'imports'}:
            raise Diagnostic('E_LOCK_INVALID', 'Malformed lock entry for ' + str(name))
        if not isinstance(entry['path'], str) or not isinstance(entry['sha256'], str) or not isinstance(entry['bytes'], int) or isinstance(entry['bytes'], bool):
            raise Diagnostic('E_LOCK_INVALID', 'Malformed lock entry for ' + str(name))
        # No module can be larger than the source limit, so a size outside it describes nothing loadable; refuse
        # it here rather than letting verify_lock size a read by it (2**70 overflowed, 2**62 exhausted memory).
        if not 0 <= entry['bytes'] <= MAX_SOURCE_BYTES:
            raise Diagnostic('E_LOCK_INVALID', 'Malformed lock entry for ' + str(name))
    # `entry` must be a module name: a list or object here was a TypeError traceback (lock_corpus_r1 F1); the
    # binary already answers this statement for any non-string.
    if not isinstance(document['entry'], str) or document['entry'] not in modules:
        raise Diagnostic('E_LOCK_INVALID', 'Lockfile entry module is not listed')
    if not isinstance(document['entry_path'], str):
        # verify_lock compares and prints this field; a compiled binary makes the same statement (native lock.rs).
        raise Diagnostic('E_LOCK_INVALID', 'Lockfile entry path must be text')
    return document


def safe_relative(text):
    if not text or text.startswith('/') or '\\' in text or any(part in {'', '.', '..'} for part in text.split('/')):
        return False
    return True


def verify_lock(lock_path, path, root=None):
    """Check every locked module on disk before anything is loaded. Returns the lock document."""
    document = read_lock(lock_path)
    path, root, entry_path = resolve_root(path, root)
    if document['entry_path'] != entry_path:
        raise Diagnostic('E_LOCK_ENTRY', 'Lockfile was created for entry ' + document['entry_path'] + ', not ' + entry_path)
    identities = {}
    for name in sorted(document['modules']):
        entry = document['modules'][name]
        relative = entry['path']
        if not safe_relative(relative):
            raise Diagnostic('E_LOCK_ESCAPE', 'Lock entry for ' + name + ' is not a safe relative path')
        expected = entry_path if name == document['entry'] else module_relative_path(name)
        if relative != expected:
            raise Diagnostic('E_LOCK_INVALID', 'Lock entry for ' + name + ' points at ' + relative + ' instead of ' + expected)
        location = root / relative
        try:
            real = resolve_existing(location)
        except OSError:
            raise Diagnostic('E_LOCK_MISSING', 'Locked module ' + name + ' is missing at ' + relative)
        try:
            real.relative_to(root)
        except ValueError:
            raise Diagnostic('E_LOCK_ESCAPE', 'Locked module ' + name + ' escapes the package root')
        if not real.is_file():
            raise Diagnostic('E_LOCK_MISSING', 'Locked module ' + name + ' is not a file')
        stat = real.stat()
        identity = (stat.st_dev, stat.st_ino)
        if identity in identities:
            raise Diagnostic('E_LOCK_COLLISION', 'Locked modules ' + identities[identity] + ' and ' + name + ' resolve to one file')
        identities[identity] = name
        with real.open('rb') as stream:
            raw = stream.read(entry['bytes'] + 1)
        if len(raw) != entry['bytes'] or sha256(raw) != entry['sha256']:
            raise Diagnostic('E_LOCK_MISMATCH', 'Locked module ' + name + ' has changed')
    return document


def locked_load(path, lock_path, root=None, intrinsics=None):
    """Verify the lock, then load, then confirm the loaded closure is exactly the locked one."""
    document = verify_lock(lock_path, path, root)
    path, root, _ = resolve_root(path, root)
    program = load(path, root=root, intrinsics=intrinsics)
    if set(program.modules) != set(document['modules']):
        extra = sorted(set(program.modules) - set(document['modules']))
        missing = sorted(set(document['modules']) - set(program.modules))
        raise Diagnostic('E_LOCK_MISMATCH', 'Closure differs from lock; unlocked: ' + str(extra) + ', unused: ' + str(missing))
    if program.closure_hash != document['closure_hash'] or program.entry_module != document['entry']:
        raise Diagnostic('E_LOCK_MISMATCH', 'Closure hash differs from lock')
    return program


def diff_locks(old, new):
    changed = sorted(name for name in set(old['modules']) & set(new['modules']) if old['modules'][name] != new['modules'][name])
    return {'added': sorted(set(new['modules']) - set(old['modules'])), 'removed': sorted(set(old['modules']) - set(new['modules'])),
            'changed': changed}


def write_lock(document, output, update=False):
    output = Path(output)
    text = canonical(document) + '\n'
    if output.is_symlink():
        raise Diagnostic('E_HOST_IO', 'Lockfile path is a symbolic link')
    if output.exists():
        existing = read_lock(output)
        if existing['lock_hash'] == document['lock_hash']:
            return {'status': 'unchanged', 'lockfile': str(output), 'lock_hash': document['lock_hash'],
                    'closure_hash': document['closure_hash'], 'modules': sorted(document['modules'])}
        if not update:
            raise Diagnostic('E_LOCK_EXISTS', 'Lockfile exists and differs; pass --update to replace it')
        changes = diff_locks(existing, document)
        status = 'updated'
    else:
        if not output.parent.is_dir():
            raise Diagnostic('E_HOST_IO', 'Lockfile parent directory does not exist')
        changes = {'added': sorted(document['modules']), 'removed': [], 'changed': []}
        status = 'created'
    handle, temporary = tempfile.mkstemp(prefix='.primordial-lock-', dir=str(output.parent))
    try:
        with os.fdopen(handle, 'w', encoding='utf-8') as stream:
            stream.write(text)
        os.replace(temporary, output)
    except OSError:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise
    return {'status': status, 'lockfile': str(output), 'lock_hash': document['lock_hash'],
            'closure_hash': document['closure_hash'], 'modules': sorted(document['modules']), **changes}
