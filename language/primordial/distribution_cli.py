# SPDX-License-Identifier: AGPL-3.0-or-later
"""CLI surface for distribution tooling: notice bundles, reproducible package builds."""
from pathlib import Path

from .packaging import DEFAULT_EPOCH


def register_distribution(commands):
    notices = commands.add_parser('notices', help='Assemble third-party license notices for compiled programs')
    notices.add_argument('--output', required=True, type=Path, help='New directory for the notice bundle')
    notices.add_argument('--target', help='Rust target triple; defaults to the installed rustc host')
    notices.add_argument('--native-root', type=Path, help='Alternative native runtime source root (testing)')
    notices.add_argument('--json', action='store_true', help='Emit machine-readable output')
    package = commands.add_parser('package', help='Build sdist and wheel reproducibly with a hashed receipt')
    package.add_argument('--source', required=True, type=Path, help='The language/ directory holding pyproject.toml')
    package.add_argument('--output', required=True, type=Path, help='New directory for artifacts and build-receipt.json')
    package.add_argument('--epoch', type=int, default=DEFAULT_EPOCH, help='SOURCE_DATE_EPOCH and archive mtime')
    package.add_argument('--json', action='store_true', help='Emit machine-readable output')
    compare = commands.add_parser('package-compare', help='Compare two build receipts for identical artifacts')
    compare.add_argument('first', type=Path, help='build-receipt.json of one clean root')
    compare.add_argument('second', type=Path, help='build-receipt.json of another clean root')
    compare.add_argument('--json', action='store_true', help='Emit machine-readable output')


def configure_compile(command):
    """Distribution options of the `compile` command.

    The third-party notice bundle is written beside each compiled binary by default (owner
    decision 2026-10-27); `--no-notices` skips it. The compile parser lives in `__main__`,
    which calls this on it and passes `notices=notices_enabled(args)` to `compile_program`.
    """
    command.add_argument('--no-notices', action='store_true', help='Do not write the third-party notice bundle beside the binary')


def notices_enabled(args):
    return not getattr(args, 'no_notices', False)


def dispatch_distribution(args):
    if args.command == 'notices':
        from .notices import build_bundle
        summary = build_bundle(args.output, target=args.target, root=args.native_root)
        return {'status': summary['status'], 'output': summary['output'], 'target': summary['target'],
                'packages': len(summary['packages']), 'unresolved': summary['unresolved'],
                'caveats': summary['caveats'], 'own_files_included': summary['own_files_included'],
                'rust_std': summary['rust_std']['status']}
    if args.command == 'package':
        from .packaging import build_distribution
        receipt = build_distribution(args.source, args.output, epoch=args.epoch)
        return {'status': 'built', 'output': str(args.output), 'epoch': receipt['epoch'], 'artifacts': receipt['artifacts'],
                'inputs_sha256': receipt['inputs_sha256'], 'setuptools': receipt['setuptools'], 'interpreter': receipt['interpreter']}
    if args.command == 'package-compare':
        from .packaging import compare_receipts
        report = compare_receipts(args.first, args.second)
        return {'status': 'identical' if report['identical'] else 'different', **report}
    return None
