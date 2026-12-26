# SPDX-License-Identifier: AGPL-3.0-or-later
"""Editor CLI registration, independent of durable runtime dispatch."""
import os
from pathlib import Path
import tempfile
from .frontend import Diagnostic
from .formatter import format_source


def register_editor(commands):
    fmt = commands.add_parser('fmt', help='Check and format canonical source')
    fmt.add_argument('file', type=Path, help='Source file (.prm) to format; canonical source goes to stdout by default')
    fmt.add_argument('--root', type=Path, help='Host-selected package root')
    fmt.add_argument('--json', action='store_true', help='Emit machine-readable output (formatted source and change status)')
    fmt.add_argument('--foreign-registry', type=Path, help='Host-selected typed foreign registry')
    mode = fmt.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='Exit 1 with E_FORMAT if the file is not in canonical form')
    mode.add_argument('--write', action='store_true', help='Rewrite the file in canonical form once it checks')
    lsp = commands.add_parser('lsp', help='Serve LSP over framed stdin/stdout')
    lsp.add_argument('--root', type=Path, help='Host-selected package root')
    lsp.add_argument('--foreign-registry', type=Path, help='Host-selected typed foreign registry')


def dispatch_editor(args, read_source, registry=None):
    source = read_source(args.file)
    result = format_source(source, args.file, args.root, registry=registry)
    changed = result != source
    if args.check and changed:
        raise Diagnostic('E_FORMAT', 'Source requires canonical formatting')
    if args.write and changed:
        # Atomic replacement in the same directory; preserve ordinary mode bits.
        target = args.file.resolve()
        name = None
        try:
            with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n',
                                             dir=target.parent, delete=False) as file:
                name = file.name
                file.write(result)
                file.flush()
                os.fsync(file.fileno())
            os.chmod(name, target.stat().st_mode & 0o777)
            os.replace(name, target)
        finally:
            if name and os.path.exists(name):
                os.unlink(name)
    return {'status': 'formatted', 'changed': changed, 'source': result}
