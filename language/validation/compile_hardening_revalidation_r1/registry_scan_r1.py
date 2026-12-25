"""Independent registry completeness scan: every E_ literal in Rust sources (all .rs under language/, excluding target
dirs) and every E_ literal in the Python package, compared with design/editor/diagnostic-codes.json."""
import json, os, re, sys
from pathlib import Path
ROOT = Path(os.path.expanduser('~/Documents/primordial/language'))
reg_path = ROOT / 'design/editor/diagnostic-codes.json'
reg = json.loads(reg_path.read_text())
codes = reg['codes']
out = {'schema': reg.get('schema'), 'registered': len(codes), 'sorted': sorted(codes) == list(codes),
       'categories': sorted(set(codes.values())), 'empty_category': [c for c, v in codes.items() if not isinstance(v, str) or not v]}
any_lit = re.compile(r"(?<![A-Za-z0-9_])E_[A-Z][A-Z0-9_]*")
quoted = re.compile(r'"(E_[A-Z0-9_]+)"')
rust = {}
rust_files = []
for p in sorted(ROOT.rglob('*.rs')):
    if 'target' in p.parts: continue
    rust_files.append(str(p.relative_to(ROOT)))
    text = p.read_text()
    for m in any_lit.finditer(text):
        rust.setdefault(m.group(), set()).add(str(p.relative_to(ROOT)))
rust_quoted = set()
for p in sorted((ROOT / 'primordial/native_src/src').rglob('*.rs')):
    rust_quoted |= set(quoted.findall(p.read_text()))
py = {}
for p in sorted((ROOT / 'primordial').rglob('*.py')):
    for m in any_lit.finditer(p.read_text()):
        py.setdefault(m.group(), set()).add(str(p.relative_to(ROOT)))
def unreg(d): return {c: sorted(v) for c, v in d.items() if c not in codes}
out['rust_files_scanned'] = rust_files
out['rust_any_literal_codes'] = len(rust)
out['rust_quoted_codes_native_src'] = len(rust_quoted)
out['rust_unregistered_any_literal'] = unreg(rust)
out['python_any_literal_codes'] = len(py)
out['python_unregistered_any_literal'] = unreg(py)
out['registered_but_never_mentioned'] = sorted(c for c in codes if c not in rust and c not in py)
out['ir_codes_category'] = {c: codes[c] for c in codes if c.startswith('E_IR')}
print(json.dumps(out, indent=1))
