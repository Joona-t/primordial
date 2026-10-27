"""D4 independent check: every E_ code literal the Python package (and the Rust sources) emit vs design/editor/diagnostic-codes.json.
Run: python3.11 probe_registry.py <language-dir>"""
import json, re, sys
from pathlib import Path
L = Path(sys.argv[1]).resolve()
reg = json.loads((L / 'design' / 'editor' / 'diagnostic-codes.json').read_text())
codes = reg['codes']
print('schema', reg['schema'], 'registered', len(codes), 'sorted', sorted(codes) == list(codes))
# any E_ literal anywhere in python sources (wider than the repair's Diagnostic|fail|error pattern)
py_all = {}
for p in sorted((L / 'primordial').rglob('*.py')):
    for c in re.findall(r"""['"](E_[A-Z0-9_]+)['"]""", p.read_text(encoding='utf-8')):
        py_all.setdefault(c, set()).add(p.relative_to(L).as_posix())
emit = {}
for p in sorted((L / 'primordial').rglob('*.py')):
    for c in re.findall(r"""(?:Diagnostic|fail|error)\(\s*['"](E_[A-Z0-9_]+)['"]""", p.read_text(encoding='utf-8')):
        emit.setdefault(c, set()).add(p.relative_to(L).as_posix())
rs = {}
for p in sorted((L / 'primordial' / 'native_src').rglob('*.rs')):
    for c in re.findall(r'"(E_[A-Z0-9_]+)"', p.read_text(encoding='utf-8')):
        rs.setdefault(c, set()).add(p.relative_to(L).as_posix())
print('python emission-site codes', len(emit), 'unregistered:', sorted(c for c in emit if c not in codes))
print('python any-literal codes', len(py_all), 'unregistered (any literal, may include tests/compare strings):', {c: sorted(v) for c, v in py_all.items() if c not in codes})
print('rust literal codes', len(rs), 'unregistered:', sorted(c for c in rs if c not in codes))
print('registered but never a python emission literal:', sorted(c for c in codes if c not in emit))
for want in ('E_NATIVE_BUILD', 'E_NATIVE_RESOURCES', 'E_PACKAGE_INPUT', 'E_MIGRATION_BACKUP', 'E_LOCK_MISSING', 'E_LOCK_ENTRY', 'E_IMPORT'):
    print(want, 'registered' if want in codes else 'MISSING', codes.get(want))
