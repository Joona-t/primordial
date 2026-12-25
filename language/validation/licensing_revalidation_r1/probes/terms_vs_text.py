"""Validator probe: every selected term has a matching marker in the crate's copied texts; crate-source files equal the registry copy."""
import hashlib, json, sys
from pathlib import Path
bundle = Path(sys.argv[1]); expected = json.load(open(sys.argv[2]))
detail = json.load(open(bundle / 'third-party-notices.json'))
manifest = {(p['name'], p['version']): p['manifest_path'].replace('~', str(Path.home())) for p in expected}
MARK = {'Apache-2.0': ['apache license'], 'MIT': ['mit license', 'permission is hereby granted'], 'BSD-3-Clause': ['redistribution and use in source and binary forms'],
        'Unicode-3.0': ['unicode license', 'unicode, inc'], 'ISC': ['isc'], 'Zlib': ['zlib'], 'BSL-1.0': ['boost software license'], 'Unlicense': ['unlicense']}
from collections import Counter
terms = Counter(); problems = []; registry_mismatch = []; missing_in_bundle = []
for p in detail['packages']:
    d = bundle / f"{p['name']}-{p['version']}"
    text = ''.join((d / f['path']).read_text(errors='replace').lower() for f in p['files'])
    for t in p['selected_terms'] or []:
        terms[t] += 1
        if not any(m in text for m in MARK.get(t, [t.lower()])): problems.append((p['name'], p['version'], t))
    if p['selected_terms'] == ['MIT'] and 'copyright' not in text: problems.append((p['name'], p['version'], 'MIT without copyright line'))
    if p['notice_source'] == 'crate source':
        src = Path(manifest[(p['name'], p['version'])]).parent
        for f in p['files']:
            a = (d / f['path']).read_bytes(); b = (src / f['path']).read_bytes()
            if a != b: registry_mismatch.append((p['name'], f['path']))
        import re
        for q in src.rglob('*'):
            rel = q.relative_to(src)
            if q.is_file() and not q.is_symlink() and re.match(r'^(licen[cs]e|copying|copyright|notice|authors|patents)', q.name, re.I) and not any(x in {'target','tests','benches','examples','.git'} for x in rel.parts[:-1]) and q.stat().st_size <= 1024*1024:
                if str(rel) not in [f['path'] for f in p['files']]: missing_in_bundle.append((p['name'], str(rel)))
print('selected terms over graph:', dict(terms)); print('term/text problems:', problems)
print('crate-source files differing from registry:', registry_mismatch); print('registry notice files absent from bundle:', missing_in_bundle)
