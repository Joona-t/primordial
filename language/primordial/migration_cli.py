# SPDX-License-Identifier: AGPL-3.0-or-later
"""CLI surface for store inspection and explicit migration."""
from pathlib import Path

from .migration import MIGRATIONS, FAULTS


def register_migration(commands):
    info = commands.add_parser('store-info', help='Describe a store read-only: schema, format, declared semantics, migrations')
    info.add_argument('--store', required=True, type=Path, help='SQLite store to describe')
    info.add_argument('--json', action='store_true', help='Emit machine-readable output')
    migrate = commands.add_parser('migrate', help='Apply one explicit, transactional store migration after a backup')
    migrate.add_argument('--store', required=True, type=Path, help='SQLite store to migrate')
    migrate.add_argument('--to', required=True, metavar='MIGRATION', help='Migration name; supported: ' + ', '.join(MIGRATIONS))
    migrate.add_argument('--backup', type=Path, help='Backup path; defaults to <store>.pre-<migration>.bak')
    migrate.add_argument('--fault', choices=list(FAULTS), help='Test-only injected failure point')
    migrate.add_argument('--json', action='store_true', help='Emit machine-readable output')


def dispatch_migration(args):
    if args.command == 'store-info':
        from .migration import store_info
        return store_info(args.store)
    if args.command == 'migrate':
        from .migration import migrate
        return migrate(args.store, args.to, backup=args.backup, fault=args.fault)
    return None
