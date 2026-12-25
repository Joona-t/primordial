"""Every Rust diagnostic constructor site (fail / fail_at / Diagnostic::new) in native_src and the first argument it passes.
A site whose first argument is not a quoted E_ literal is listed with the identifier so it can be traced by hand."""
import json, os, re
from pathlib import Path
ROOT = Path(os.path.expanduser('~/Documents/primordial/language/primordial/native_src/src'))
reg = json.loads(Path(os.path.expanduser('~/Documents/primordial/language/design/editor/diagnostic-codes.json')).read_text())['codes']
site = re.compile(r'\b(fail_at|fail|Diagnostic::new)\(\s*([^,\)]+)', re.S)
literal_sites, other_sites, codes = 0, [], set()
for p in sorted(ROOT.rglob('*.rs')):
    text = p.read_text()
    for m in site.finditer(text):
        arg = m.group(2).strip()
        line = text[:m.start()].count('\n') + 1
        if p.name == 'diagnostic.rs' and 'pub fn' in text[max(0, m.start()-200):m.start()]:
            continue  # the definitions of fail/fail_at themselves
        lit = re.fullmatch(r'"(E_[A-Z0-9_]+)"', arg)
        if lit:
            literal_sites += 1; codes.add(lit.group(1))
        else:
            other_sites.append({'file': str(p.relative_to(ROOT)), 'line': line, 'first_arg': arg[:60]})
out = {'literal_sites': literal_sites, 'distinct_literal_codes': len(codes), 'unregistered_literal_codes': sorted(c for c in codes if c not in reg),
       'non_literal_sites': other_sites}
print(json.dumps(out, indent=1))
