"""CLI surface for distribution tooling: third-party notice bundles."""
from pathlib import Path


def register_distribution(commands):
    notices = commands.add_parser('notices', help='Assemble third-party license notices for compiled programs')
    notices.add_argument('--output', required=True, type=Path, help='New directory for the notice bundle')
    notices.add_argument('--target', help='Rust target triple; defaults to the installed rustc host')
    notices.add_argument('--native-root', type=Path, help='Alternative native runtime source root (testing)')
    notices.add_argument('--json', action='store_true', help='Emit machine-readable output')


def dispatch_distribution(args):
    if args.command != 'notices':
        return None
    from .notices import build_bundle
    summary = build_bundle(args.output, target=args.target, root=args.native_root)
    return {'status': summary['status'], 'output': summary['output'], 'target': summary['target'],
            'packages': len(summary['packages']), 'unresolved': summary['unresolved'],
            'own_files_included': summary['own_files_included'], 'rust_std': summary['rust_std']['status']}
