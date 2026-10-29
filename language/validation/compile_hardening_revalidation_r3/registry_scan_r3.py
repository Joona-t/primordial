"""Rescan every Rust source under language/ for E_ codes and compare with the diagnostic registry (python -I)."""
import json, re, sys, os
from pathlib import Path
root = Path(sys.argv[1])
reg = json.loads((root/'language/design/editor/diagnostic-codes.json').read_text())
codes = reg['codes']
registered = set(codes)
out = {'schema': reg.get('schema'), 'registry_count': len(codes), 'sorted': list(codes) == sorted(codes)}
dups = re.findall(r'"(E_[A-Z0-9_]+)"\s*:', (root/'language/design/editor/diagnostic-codes.json').read_text())
out['duplicate_raw_keys'] = sorted({c for c in dups if dups.count(c) > 1})
out['categories_ok'] = all(isinstance(v, dict) and isinstance(v.get('category'), str) and v['category'] for v in codes.values())
out['categories'] = sorted({v.get('category') for v in codes.values() if isinstance(v, dict)})
lit = re.compile(r'"(E_[A-Z0-9_]+)"')
def scan(paths):
    found = {}
    for p in paths:
        for m in lit.finditer(p.read_text(encoding='utf-8', errors='replace')):
            found.setdefault(m.group(1), set()).add(str(p.relative_to(root)))
    return found
native = sorted((root/'language/primordial/native_src/src').rglob('*.rs'))
all_rs = sorted(p for p in (root/'language').rglob('*.rs') if '/target/' not in str(p))
n = scan(native); a = scan(all_rs)
out['native_src_files'] = len(native); out['all_rs_files'] = len(all_rs)
out['native_src_codes'] = len(n); out['native_src_unregistered'] = sorted(c for c in n if c not in registered)
out['all_rs_codes'] = len(a); out['all_rs_unregistered'] = {c: sorted(a[c]) for c in sorted(a) if c not in registered}
# constructor sites in native_src: fail("...", fail_at(..., "E_", Diagnostic::new("E_"
site = re.compile(r'\b(fail|fail_at|bad|Diagnostic::new|Diagnostic\s*\{\s*code\s*:)\s*\(?\s*([^,)]*)')
sites = []; ident_sites = []
for p in native:
    text = p.read_text(encoding='utf-8', errors='replace')
    for i, line in enumerate(text.splitlines(), 1):
        for m in re.finditer(r'\b(fail|fail_at)\s*\(\s*([^,)]+)', line):
            arg = m.group(2).strip()
            if lit.fullmatch(arg): sites.append(arg.strip('"'))
            else: ident_sites.append(f'{p.relative_to(root)}:{i}: {m.group(0).strip()}')
out['constructor_literal_sites'] = len(sites); out['constructor_distinct_codes'] = len(set(sites))
out['constructor_unregistered'] = sorted(c for c in set(sites) if c not in registered)
out['constructor_identifier_sites'] = ident_sites
# format! building a code anywhere
fmt = []
for p in all_rs:
    for i, line in enumerate(p.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
        if 'format!' in line and 'E_' in line: fmt.append(f'{p.relative_to(root)}:{i}: {line.strip()[:120]}')
out['format_lines_with_E_'] = fmt
# python package
py = sorted(p for p in (root/'language/primordial').rglob('*.py'))
pyc = scan(py)
out['python_codes'] = len(pyc); out['python_unregistered'] = sorted(c for c in pyc if c not in registered)
# registered but emitted nowhere (python package + native_src + legacy native)
emitted = set(n) | set(pyc) | set(scan(sorted((root/'language/native').rglob('*.rs'))))
out['registered_never_emitted'] = sorted(registered - emitted)
print(json.dumps(out, indent=2))
