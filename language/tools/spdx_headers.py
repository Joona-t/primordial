# SPDX-License-Identifier: AGPL-3.0-or-later
"""Idempotent SPDX header check/apply for the Python, Rust, and Lean sources under language/.

Every ``*.py``, ``*.rs``, and ``*.lean`` under ``language/`` carries
``SPDX-License-Identifier: AGPL-3.0-or-later`` as its first line (Python: after a shebang if
present, before the module docstring). ``validation/`` and ``reports/`` hold evidence, not
product, and are excluded. No copyright line is added; NOTICE carries the copyright.

``--check`` never writes. ``--apply`` inserts the header into exactly the files that lack it and
leaves compliant files byte-identical. A file the header would break (PEP 263 ``coding``
declaration in its first two lines, UTF-8 BOM, undecodable first line) is refused and reported;
it still counts as missing.
"""
import argparse
import json
from pathlib import Path
import re
import sys

LANGUAGE = Path(__file__).resolve().parents[1]
EXPRESSION = 'AGPL-3.0-or-later'
TAG = 'SPDX-License-Identifier'
HEADERS = {
    '.py': '# %s: %s' % (TAG, EXPRESSION),
    '.rs': '// %s: %s' % (TAG, EXPRESSION),
    '.lean': '-- %s: %s' % (TAG, EXPRESSION),
}
EXCLUDED_DIRS = frozenset({'validation', 'reports', '__pycache__', 'target', 'out', '.venv', 'dist', '.git'})
CODING = re.compile(rb'^[ \t\f]*#.*?coding[:=][ \t]*([-\w.]+)')
BOM = b'\xef\xbb\xbf'


def in_scope(path, root=LANGUAGE):
    """True for a regular (non-symlink) *.py/*.rs/*.lean file under root outside the excluded trees."""
    path = Path(path)
    if path.suffix not in HEADERS or path.is_symlink() or not path.is_file():
        return False
    try:
        relative = path.resolve().relative_to(Path(root).resolve())
    except ValueError:
        return False
    return not any(part in EXCLUDED_DIRS for part in relative.parts[:-1])


def iter_sources(root=LANGUAGE):
    """Every in-scope file under root, sorted by relative POSIX path. Excluded trees are not descended."""
    root = Path(root).resolve()
    found = []
    stack = [root]
    while stack:
        folder = stack.pop()
        for entry in sorted(folder.iterdir()):
            if entry.is_symlink():
                continue
            if entry.is_dir():
                if entry.name not in EXCLUDED_DIRS:
                    stack.append(entry)
            elif entry.suffix in HEADERS and in_scope(entry, root):
                found.append(entry)
    return sorted(found, key=lambda p: p.relative_to(root).as_posix())


def split_lines(data, count):
    """First `count` lines of data as (line_without_ending, ending) pairs, plus the rest."""
    lines = []
    rest = data
    for _ in range(count):
        if not rest:
            break
        newline = rest.find(b'\n')
        if newline < 0:
            lines.append((rest, b''))
            rest = b''
            break
        line, rest = rest[:newline], rest[newline + 1:]
        if line.endswith(b'\r'):
            lines.append((line[:-1], b'\r\n'))
        else:
            lines.append((line, b'\n'))
    return lines, rest


def inspect(path):
    """Classify one file: {'status': 'ok'|'missing'|'refused'|'misplaced', 'reason': str, 'insert_at': int}.

    insert_at is the byte offset where the header line belongs (after a shebang line if any).
    """
    path = Path(path)
    data = path.read_bytes()
    header = HEADERS[path.suffix].encode('ascii')
    if data.startswith(BOM):
        return {'status': 'refused', 'reason': 'UTF-8 byte order mark before line 1', 'insert_at': None}
    lines, _ = split_lines(data, 3)
    insert_at = 0
    if path.suffix == '.py' and lines and lines[0][0].startswith(b'#!'):
        insert_at = len(lines[0][0]) + len(lines[0][1])
        candidate = 1
    else:
        candidate = 0
    if candidate < len(lines) and lines[candidate][0] == header:
        return {'status': 'ok', 'reason': '', 'insert_at': insert_at}
    try:
        for line, _ in lines[:2]:
            line.decode('utf-8')
    except UnicodeDecodeError:
        return {'status': 'refused', 'reason': 'first lines are not UTF-8', 'insert_at': None}
    if path.suffix == '.py' and any(CODING.match(line) for line, _ in lines[:2]):
        return {'status': 'refused', 'reason': 'PEP 263 coding declaration would leave lines 1-2', 'insert_at': None}
    if TAG.encode('ascii') in data:
        return {'status': 'misplaced', 'reason': 'an %s line exists but is not the header line' % TAG, 'insert_at': None}
    return {'status': 'missing', 'reason': 'no header', 'insert_at': insert_at}


def apply(path):
    """Insert the header into a 'missing' file. Returns the inspection result (status 'added' on write)."""
    path = Path(path)
    result = inspect(path)
    if result['status'] != 'missing':
        return result
    data = path.read_bytes()
    lines, _ = split_lines(data, 1)
    ending = lines[0][1] if lines and lines[0][1] else b'\n'
    at = result['insert_at']
    path.write_bytes(data[:at] + HEADERS[path.suffix].encode('ascii') + ending + data[at:])
    return {'status': 'added', 'reason': '', 'insert_at': at}


def run(root, mode):
    root = Path(root).resolve()
    report = {'root': str(root), 'mode': mode, 'header': HEADERS, 'scanned': 0, 'ok': 0, 'added': [],
              'missing': [], 'refused': [], 'misplaced': []}
    for path in iter_sources(root):
        relative = path.relative_to(root).as_posix()
        report['scanned'] += 1
        result = apply(path) if mode == 'apply' else inspect(path)
        if result['status'] == 'ok':
            report['ok'] += 1
        elif result['status'] == 'added':
            report['added'].append(relative)
        else:
            report[result['status']].append({'path': relative, 'reason': result['reason']})
    report['compliant'] = not (report['missing'] or report['refused'] or report['misplaced'])
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--check', action='store_true', help='report files without the header; write nothing')
    group.add_argument('--apply', action='store_true', help='insert the header where it is missing')
    parser.add_argument('--root', default=str(LANGUAGE), help='tree to scan (default: this language/ tree)')
    parser.add_argument('--json', action='store_true', help='machine-readable report on stdout')
    args = parser.parse_args(argv)
    report = run(args.root, 'apply' if args.apply else 'check')
    if args.json:
        json.dump(report, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write('\n')
    else:
        print('%s: %d source files scanned under %s' % (report['mode'], report['scanned'], report['root']))
        print('  with header: %d%s' % (report['ok'], ', added now: %d' % len(report['added']) if report['added'] else ''))
        for entry in report['added']:
            print('  added    %s' % entry)
        for key in ('missing', 'refused', 'misplaced'):
            for entry in report[key]:
                print('  %-9s%s (%s)' % (key, entry['path'], entry['reason']))
    return 0 if report['compliant'] else 1


if __name__ == '__main__':
    sys.exit(main())
