"""Round-2 registry completeness scan (independent of the lane test): every E_ literal in Rust sources under
language/ (target dirs excluded), every quoted "E_..." literal in native_src, every E_ literal in the Python package,
compared against design/editor/diagnostic-codes.json. Also: constructor sites in native_src whose first argument is not a
quoted literal (to trace by hand), and codes a format!/concat could build."""
import json, os, re
from pathlib import Path
ROOT = Path(os.path.expanduser('~/Documents/primordial/language'))
reg_path = ROOT / 'design/editor/diagnostic-codes.json'
reg = json.loads(reg_path.read_text())
codes = reg['codes']
out = {'schema': reg.get('schema'), 'registered': len(codes), 'sorted': sorted(codes) == list(codes),
       'categories': sorted(set(codes.values())), 'empty_category': [c for c, v in codes.items() if not isinstance(v, str) or not v],
       'duplicate_keys_possible': False}
# duplicate keys would be collapsed by json.loads: count raw occurrences
raw = reg_path.read_text()
keys = re.findall(r'^\s*"(E_[A-Z0-9_]+)"\s*:', raw, re.M)
out['raw_key_count'] = len(keys); out['duplicate_keys'] = sorted({k for k in keys if keys.count(k) > 1})
any_lit = re.compile(r"(?<![A-Za-z0-9_])E_[A-Z][A-Z0-9_]*")
quoted = re.compile(r'"(E_[A-Z0-9_]+)"')
rust, rust_files = {}, []
for p in sorted(ROOT.rglob('*.rs')):
    if 'target' in p.parts: continue
    rust_files.append(str(p.relative_to(ROOT)))
    for m in any_lit.finditer(p.read_text()):
        rust.setdefault(m.group(), set()).add(str(p.relative_to(ROOT)))
rust_quoted = {}
for p in sorted((ROOT / 'primordial/native_src/src').rglob('*.rs')):
    for m in quoted.finditer(p.read_text()):
        rust_quoted.setdefault(m.group(1), set()).add(str(p.relative_to(ROOT)))
py = {}
for p in sorted((ROOT / 'primordial').rglob('*.py')):
    for m in any_lit.finditer(p.read_text()):
        py.setdefault(m.group(), set()).add(str(p.relative_to(ROOT)))
def unreg(d): return {c: sorted(v) for c, v in d.items() if c not in codes}
out['rust_files_scanned'] = len(rust_files)
out['rust_any_literal_codes'] = len(rust)
out['rust_quoted_codes_native_src'] = len(rust_quoted)
out['rust_quoted_native_src_unregistered'] = unreg(rust_quoted)
out['rust_unregistered_any_literal'] = unreg(rust)
out['python_any_literal_codes'] = len(py)
out['python_unregistered_any_literal'] = unreg(py)
out['registered_but_never_mentioned'] = sorted(c for c in codes if c not in rust and c not in py)
out['ir_codes_category'] = {c: codes[c] for c in codes if c.startswith('E_IR')}
# constructor sites
site = re.compile(r'\b(fail_at|fail|Diagnostic::new)\(\s*([^,\)]+)', re.S)
lit_sites, other, site_codes = 0, [], set()
for p in sorted((ROOT / 'primordial/native_src/src').rglob('*.rs')):
    text = p.read_text()
    for m in site.finditer(text):
        arg = m.group(2).strip(); line = text[:m.start()].count('\n') + 1
        if p.name == 'diagnostic.rs' and 'pub fn' in text[max(0, m.start()-200):m.start()]: continue
        lit = re.fullmatch(r'"(E_[A-Z0-9_]+)"', arg)
        if lit: lit_sites += 1; site_codes.add(lit.group(1))
        else: other.append({'file': str(p.relative_to(ROOT)), 'line': line, 'first_arg': arg[:70]})
out['native_src_literal_sites'] = lit_sites; out['native_src_distinct_site_codes'] = len(site_codes)
out['native_src_site_unregistered'] = sorted(c for c in site_codes if c not in codes)
out['native_src_non_literal_sites'] = other
# any format!("E_...") or concatenation building a code
fmt = []
for p in sorted(ROOT.rglob('*.rs')):
    if 'target' in p.parts: continue
    for m in re.finditer(r'format!\(\s*"[^"]*E_[^"]*"', p.read_text()):
        fmt.append({'file': str(p.relative_to(ROOT)), 'snippet': m.group()[:80]})
out['rust_format_macros_mentioning_E_'] = fmt
print(json.dumps(out, indent=1))
