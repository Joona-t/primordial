"""F2 status (earlier report): which E_IR_* codes the native checker/CLI can emit (verify.rs, cli.rs) versus which are
registered in design/editor/diagnostic-codes.json ('Codes are stable'). Also the codes the public Python surface emits
for native builds (native_backend.py) for comparison."""
import json, re, pathlib
root = pathlib.Path('~/Documents/primordial/language').expanduser()
reg = json.loads((root/'design/editor/diagnostic-codes.json').read_text())
registered = set(reg['codes']) if 'codes' in reg else {k for k, v in reg.items() if isinstance(v, str) and k.startswith('E_')}
emitted = {}
for p in sorted((root/'primordial/native_src/src').glob('*.rs')):
    for c in re.findall(r'"(E_[A-Z_]+)"', p.read_text()): emitted.setdefault(c, set()).add(p.name)
py_native = set(re.findall(r"'(E_[A-Z_]+)'", (root/'primordial/native_backend.py').read_text()))
out = {'registered_E_IR': sorted(c for c in registered if c.startswith('E_IR')),
       'rust_emitted_E_IR': sorted(c for c in emitted if c.startswith('E_IR')),
       'rust_emitted_E_IR_unregistered': sorted(c for c in emitted if c.startswith('E_IR') and c not in registered),
       'rust_emitted_any_unregistered': sorted(c for c in emitted if c not in registered),
       'native_backend_py_unregistered': sorted(c for c in py_native if c not in registered),
       'registry_total': len(registered)}
pathlib.Path('~/Documents/primordial/language/validation/native_revalidation_r1/registry-check.json').expanduser().write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
