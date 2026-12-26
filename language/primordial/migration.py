# SPDX-License-Identifier: AGPL-3.0-or-later
"""Explicit, transactional store migration with backups and receipts.

Engines mark stores with SQLite's user_version alone and never migrate on open. This
module describes a store read-only, refuses anything it does not recognise before
touching it, backs the store up with SQLite's online backup API, and applies one
additive migration inside a single transaction. See design/migration.md.
"""
import datetime
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import unicodedata

from . import VERSION
from .frontend import Diagnostic
from .runtime import UndecodableText, tolerant_text

LEGACY_TABLES = {'artifacts', 'runs', 'steps', 'effects', 'outbox'}
GENERAL_TABLES = {'artifacts', 'g_runs', 'g_events', 'g_intents', 'g_provider_receipts', 'g_reconciliations',
                  'g_outbox', 'g_state', 'g_children', 'g_mailboxes', 'g_messages'}
SWARM_TABLES = {'g_boards', 'g_board_entries'}
FORMATS = {1: ('primordial-core-1', '0.1.0', LEGACY_TABLES), 2: ('primordial-general-2', 'primordial-general-1', GENERAL_TABLES)}
KNOWN_SEMANTICS = {'0.1.0', 'primordial-general-1'}
META_TABLES = {'store_meta', 'store_migrations'}
MIGRATIONS = ('meta-1', 'swarm-2')
FAULTS = ('after-backup', 'before-commit')


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(',', ':'), default=str)


def read_only(path):
    path = Path(path)
    if not path.is_file():
        raise Diagnostic('E_HOST_IO', 'Store does not exist: ' + str(path))
    uri = path.resolve().as_uri() + '?mode=ro'
    return sqlite3.connect(uri, uri=True, timeout=10)


def table_names(db):
    return sorted(row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"))


def logical_hash(db):
    """SHA-256 over user_version, each table's declaration and its sorted rows."""
    digest = hashlib.sha256()
    digest.update(canonical({'user_version': db.execute('PRAGMA user_version').fetchone()[0]}).encode('utf-8'))
    with tolerant_text(db):
        for name in table_names(db):
            sql = db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone()[0]
            # A TEXT cell that is not UTF-8 is digested by its hex, distinct from a BLOB of the same
            # bytes (canonical renders a BLOB through str); every other cell is digested as before.
            rows = sorted(canonical([{'invalid_utf8_hex': cell.hex()} if isinstance(cell, UndecodableText) else cell for cell in row])
                          for row in db.execute('SELECT * FROM "' + name.replace('"', '""') + '"'))
            digest.update(canonical({'table': name, 'sql': sql, 'rows': rows}).encode('utf-8'))
    return digest.hexdigest()


def displayable(value):
    """store_meta and store_migrations hold TEXT, but SQLite keeps whatever a tool wrote; a BLOB is
    shown as hex so store-info can still describe such a store (durable_policy_scrutiny_r1 N2), and
    so is a TEXT cell whose bytes are not UTF-8 (durable_policy_revalidation_r1 N5)."""
    if isinstance(value, UndecodableText):
        return {'invalid_utf8_hex': value.hex()}
    return {'blob_hex': value.hex()} if isinstance(value, bytes) else value


def describe_connection(db):
    version = db.execute('PRAGMA user_version').fetchone()[0]
    tables = table_names(db)
    info = {'user_version': version, 'tables': tables, 'rows': {}, 'migrations': [], 'declared': {}}
    for name in tables:
        info['rows'][name] = db.execute('SELECT count(*) FROM "' + name.replace('"', '""') + '"').fetchone()[0]
    known = FORMATS.get(version)
    extra_allowed = SWARM_TABLES if version == 2 else set()
    if version == 0 and not tables:
        info.update(status='empty', format=None, semantics=None)
    elif known and known[2] <= set(tables) and set(tables) <= known[2] | META_TABLES | extra_allowed:
        info.update(status='known', format=known[0], semantics=known[1])
        if version == 2 and SWARM_TABLES <= set(tables):
            info['extensions'] = ['swarm-2']
    else:
        info.update(status='unknown', format=None, semantics=None)
    with tolerant_text(db):
        if 'store_meta' in tables:
            info['declared'] = {row[0] if isinstance(row[0], str) else repr(row[0]): displayable(row[1])
                                for row in db.execute('SELECT key, value FROM store_meta')}
            declared = info['declared'].get('semantics')
            if info['status'] == 'known' and (declared != known[1] or info['declared'].get('format') != known[0]):
                info.update(status='unknown', semantics_conflict=True)
        if 'store_migrations' in tables:
            info['migrations'] = [dict(zip(('name', 'format', 'pre_logical_sha256', 'backup', 'backup_sha256', 'tool_version', 'applied_at'), map(displayable, row)))
                                  for row in db.execute('SELECT name, format, pre_logical_sha256, backup, backup_sha256, tool_version, applied_at FROM store_migrations ORDER BY name')]
    info['logical_sha256'] = logical_hash(db)
    return info


def store_info(path):
    db = read_only(path)
    try:
        db.execute('BEGIN')
        info = describe_connection(db)
    finally:
        db.close()
    info['store'] = str(path)
    info['file_sha256'] = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    return info


def require_migratable(info):
    if info['status'] == 'empty':
        raise Diagnostic('E_STORE_EMPTY', 'Store has no schema to migrate')
    declared = info['declared'].get('semantics')
    # A non-text declaration is rendered as a dict by describe_connection and is never known.
    if info.get('semantics_conflict') or not (declared is None or (isinstance(declared, str) and declared in KNOWN_SEMANTICS)):
        raise Diagnostic('E_STORE_SEMANTICS', 'Store declares semantics this implementation does not know: ' + str(declared))
    if info['status'] != 'known':
        raise Diagnostic('E_STORE_SCHEMA', 'Unknown store schema (user_version ' + str(info['user_version']) + '); nothing was changed')


def aliases_store(store, backup):
    """True when the backup path names the store's own file: the same path or a hard link to it."""
    # os.path.realpath never raises on a symlink loop, unlike pathlib's resolve on Python before 3.13.
    if os.path.realpath(backup) == os.path.realpath(store):
        return True
    try:
        return os.path.samefile(store, backup)
    except OSError:
        return False


SIDECARS = ('-journal', '-wal', '-shm')


def folded(path):
    """NFC-normalized, case-folded path text: how the default APFS volume compares names."""
    return unicodedata.normalize('NFC', str(path)).casefold()


def is_sidecar(store, backup):
    """True when the backup names a file SQLite owns beside the store (rollback journal, WAL, WAL index).

    Real paths are compared after NFC normalization and case folding: on the default macOS volume
    S.SQLITE-journal or an NFD spelling of the store's name is the very file SQLite writes and deletes
    (durable_policy_scrutiny_r1 N1). The refusal does not depend on how the filesystem folds, so a
    case-sensitive volume refuses the same spellings.
    """
    real = folded(os.path.realpath(store))
    return folded(os.path.realpath(backup)) in {real + suffix for suffix in SIDECARS}


def make_backup(store, backup, expected_hash):
    backup = Path(backup)
    if backup.is_symlink():
        raise Diagnostic('E_MIGRATION_BACKUP', 'Backup path is a symbolic link')
    if aliases_store(store, backup):
        raise Diagnostic('E_MIGRATION_BACKUP', 'Backup path is the store itself; a backup must be a separate file')
    if is_sidecar(store, backup):
        # SQLite creates and deletes these names during the migration's own transaction (fgates_revalidation_r1 D5).
        raise Diagnostic('E_MIGRATION_BACKUP', 'Backup path is an SQLite sidecar of the store (' + '/'.join(SIDECARS) + '); choose another name')
    if backup.exists():
        existing = read_only(backup)
        try:
            existing.execute('BEGIN')
            existing_hash = logical_hash(existing)
        finally:
            existing.close()
        if existing_hash != expected_hash:
            raise Diagnostic('E_MIGRATION_BACKUP', 'A backup already exists at ' + str(backup) + ' and does not match the store')
        return 'reused'
    if not backup.parent.is_dir():
        raise Diagnostic('E_MIGRATION_BACKUP', 'Backup directory does not exist')
    source = sqlite3.connect(str(store), timeout=10)
    try:
        destination = sqlite3.connect(str(backup))
        try:
            source.backup(destination)
            destination.execute('BEGIN')
            copied = logical_hash(destination)
        finally:
            destination.close()
    finally:
        source.close()
    if copied != expected_hash:
        backup.unlink()
        raise Diagnostic('E_MIGRATION_BACKUP', 'Backup copy does not match the store')
    return 'created'


def migrate(path, target, *, backup=None, fault=None):
    """Apply one explicit migration. Returns a receipt; never changes user_version."""
    if target not in MIGRATIONS:
        raise Diagnostic('E_MIGRATION_UNKNOWN', 'Unknown migration ' + str(target) + '; supported: ' + ', '.join(MIGRATIONS))
    if fault is not None and fault not in FAULTS:
        raise Diagnostic('E_ARGUMENT', 'Unknown fault point')
    path = Path(path)
    info = store_info(path)
    require_migratable(info)
    if target == 'swarm-2' and info['user_version'] != 2:
        raise Diagnostic('E_STORE_SCHEMA', 'Migration swarm-2 requires a schema-2 store; schema-' + str(info['user_version']) + ' stores are unchanged')
    if any(m['name'] == target for m in info['migrations']):
        return {'status': 'unchanged', 'store': str(path), 'migration': target, 'format': info['format'],
                'logical_sha256': info['logical_sha256'], 'migrations': info['migrations']}
    backup_path = Path(backup) if backup else path.with_name(path.name + '.pre-' + target + '.bak')
    backup_status = make_backup(path, backup_path, info['logical_sha256'])
    backup_hash = hashlib.sha256(backup_path.read_bytes()).hexdigest()
    if fault == 'after-backup':
        raise Diagnostic('E_MIGRATION_INTERRUPTED', 'Injected fault after backup; store untouched')
    db = sqlite3.connect(str(path), isolation_level=None, timeout=10)
    try:
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('BEGIN IMMEDIATE')
        try:
            current = logical_hash(db)
            if current != info['logical_sha256']:
                raise Diagnostic('E_MIGRATION_INTERRUPTED', 'Store changed between inspection and migration')
            db.execute('CREATE TABLE IF NOT EXISTS store_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS store_migrations (name TEXT PRIMARY KEY, format TEXT NOT NULL, pre_logical_sha256 TEXT NOT NULL, '
                       'backup TEXT NOT NULL, backup_sha256 TEXT NOT NULL, tool_version TEXT NOT NULL, applied_at TEXT NOT NULL)')
            meta_rows = [('schema', str(info['user_version'])), ('format', info['format']), ('semantics', info['semantics']), ('migrated_by', VERSION)]
            if target == 'swarm-2':
                from .board import BOARD_DDL
                for ddl in BOARD_DDL:
                    db.execute(ddl)
                meta_rows.append(('extensions', 'swarm-2'))
            for key, value in meta_rows:
                db.execute('INSERT OR REPLACE INTO store_meta (key, value) VALUES (?, ?)', (key, value))
            applied_at = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
            db.execute('INSERT INTO store_migrations VALUES (?, ?, ?, ?, ?, ?, ?)',
                       (target, info['format'], info['logical_sha256'], str(backup_path), backup_hash, VERSION, applied_at))
            if fault == 'before-commit':
                raise Diagnostic('E_MIGRATION_INTERRUPTED', 'Injected fault before commit; transaction rolled back')
            if db.execute('PRAGMA user_version').fetchone()[0] != info['user_version']:
                raise Diagnostic('E_MIGRATION_INTERRUPTED', 'user_version must not change')
            # The backup is verified while the transaction can still be rolled back; a backup that
            # vanished or changed during the migration (SQLite reusing its name, another process)
            # leaves the store exactly as it was instead of a receipt row naming a missing file.
            if not backup_path.is_file() or hashlib.sha256(backup_path.read_bytes()).hexdigest() != backup_hash:
                raise Diagnostic('E_MIGRATION_BACKUP', 'Backup at ' + str(backup_path)
                                 + ' vanished or changed during the migration; the transaction was rolled back and nothing was changed')
            db.execute('COMMIT')
        except BaseException:
            db.execute('ROLLBACK')
            raise
    except sqlite3.Error as exc:
        raise Diagnostic('E_MIGRATION_INTERRUPTED', 'Migration failed and was rolled back: ' + str(exc))
    finally:
        db.close()
    if not backup_path.is_file() or hashlib.sha256(backup_path.read_bytes()).hexdigest() != backup_hash:
        raise Diagnostic('E_MIGRATION_BACKUP', 'The store was migrated but its backup at ' + str(backup_path)
                         + ' is missing or changed; the recorded receipt names a backup that cannot be trusted')
    after = store_info(path)
    return {'status': 'migrated', 'store': str(path), 'migration': target, 'format': info['format'], 'semantics': info['semantics'],
            'user_version': after['user_version'], 'pre_logical_sha256': info['logical_sha256'], 'post_logical_sha256': after['logical_sha256'],
            'backup': str(backup_path), 'backup_sha256': backup_hash, 'backup_status': backup_status, 'migrations': after['migrations']}
