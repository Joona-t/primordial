"""Independent check of a primordial notices bundle against cargo metadata (validator probe)."""
import hashlib, json, sys
from pathlib import Path
bundle = Path(sys.argv[1]); expected = json.load(open(sys.argv[2]))
detail = json.load(open(bundle / 'third-party-notices.json'))
md = (bundle / 'THIRD-PARTY-NOTICES.md').read_text()
exp = {(p['name'], p['version']): p for p in expected}
got = {(p['name'], p['version']): p for p in detail['packages']}
r = {'bundle': str(bundle), 'status': detail['status'], 'target': detail['target'], 'expected_crates': len(exp), 'bundle_crates': len(got),
     'missing_from_bundle': sorted(f'{n}@{v}' for n, v in exp if (n, v) not in got),
     'extra_in_bundle': sorted(f'{n}@{v}' for n, v in got if (n, v) not in exp)}
nofiles, hashbad, missingfile, nosource, wrongdecl = [], [], [], [], []
for key, p in got.items():
    label = f'{p["name"]}@{p["version"]}'
    if not p['files']: nofiles.append(label)
    if not p['notice_source']: nosource.append(label)
    if key in exp and exp[key]['license'] != p['declared_license']: wrongdecl.append(label)
    for f in p['files']:
        path = bundle / f'{p["name"]}-{p["version"]}' / f['path']
        if not path.is_file(): missingfile.append(label + ':' + f['path']); continue
        if hashlib.sha256(path.read_bytes()).hexdigest() != f['sha256']: hashbad.append(label + ':' + f['path'])
r.update(crates_without_files=nofiles, crates_without_notice_source=nosource, declared_license_mismatch=wrongdecl,
         listed_files_missing_on_disk=missingfile, listed_file_hash_mismatch=hashbad)
# AND components
def files_of(n): return sorted(f['path'] for p in detail['packages'] if p['name'] == n for f in p['files'])
def terms_of(n): return [p['selected_terms'] for p in detail['packages'] if p['name'] == n]
r['encoding_rs'] = {'files': files_of('encoding_rs'), 'selected_terms': terms_of('encoding_rs')}
r['unicode_ident'] = {'files': files_of('unicode-ident'), 'selected_terms': terms_of('unicode-ident')}
uni = []
for p in detail['packages']:
    if p['declared_license'] and 'Unicode' in p['declared_license']:
        texts = ''.join((bundle / f'{p["name"]}-{p["version"]}' / f['path']).read_text(errors='replace') for f in p['files'])
        uni.append({'crate': f'{p["name"]}@{p["version"]}', 'files': [f['path'] for f in p['files']],
                    'unicode_in_terms': 'Unicode-3.0' in (p['selected_terms'] or []),
                    'text_mentions_unicode': 'unicode' in texts.lower(), 'text_has_permission_notice': 'permission is hereby granted' in texts.lower()})
r['unicode_crates'] = uni
# supplied entries
sup = []
for p in detail['packages']:
    if p.get('supplied'):
        sup.append({'crate': f'{p["name"]}@{p["version"]}', 'notice_source': p['notice_source'], 'ref': p['supplied']['ref'],
                    'files': [{'path': f['path'], 'sha256': f['sha256'], 'url': f.get('url')} for f in p['files']]})
r['supplied_crates'] = sup
std = detail['rust_std']; r['rust_std'] = {k: std.get(k) for k in ('status', 'basis', 'release', 'label', 'rustc_commit_hash', 'commit_matches_tag', 'limits', 'sysroot')}
r['rust_std_files'] = [{'path': f['path'], 'sha256': f['sha256'], 'url': f.get('url'),
                        'on_disk_hash_ok': (bundle / std.get('directory', '') / f['path']).is_file() and hashlib.sha256((bundle / std['directory'] / f['path']).read_bytes()).hexdigest() == f['sha256']} for f in std.get('files', [])] if std['status'] == 'supplied' else std.get('files')
r['own'] = detail['own']; r['own_files_included'] = detail['own_files_included']
r['bundle_LICENSE_sha256'] = hashlib.sha256((bundle / 'LICENSE').read_bytes()).hexdigest() if (bundle / 'LICENSE').is_file() else None
r['bundle_NOTICE_sha256'] = hashlib.sha256((bundle / 'NOTICE').read_bytes()).hexdigest() if (bundle / 'NOTICE').is_file() else None
r['unresolved'] = detail['unresolved']; r['caveats'] = detail['caveats']
r['cargo_lock_sha256'] = detail['cargo_lock_sha256']; r['cargo_toml_sha256'] = detail['cargo_toml_sha256']
r['markdown_status_line'] = [l for l in md.splitlines() if l.startswith('Status:')]
r['markdown_rows'] = sum(1 for l in md.splitlines() if l.startswith('| ') and not l.startswith('| Crate') and '---' not in l)
r['dirs_on_disk'] = len([d for d in bundle.iterdir() if d.is_dir()])
json.dump(r, open(sys.argv[3], 'w'), indent=1)
print(json.dumps({k: r[k] for k in ('status', 'expected_crates', 'bundle_crates', 'missing_from_bundle', 'extra_in_bundle', 'crates_without_files', 'crates_without_notice_source', 'declared_license_mismatch', 'listed_files_missing_on_disk', 'listed_file_hash_mismatch', 'encoding_rs', 'unicode_ident', 'rust_std', 'bundle_LICENSE_sha256', 'markdown_status_line', 'markdown_rows', 'dirs_on_disk')}, indent=1))
print('unicode crates:', len(uni), 'all have Unicode in terms:', all(u['unicode_in_terms'] for u in uni), 'all texts mention unicode:', all(u['text_mentions_unicode'] for u in uni))
for u in uni:
    if not (u['unicode_in_terms'] and u['text_mentions_unicode']): print('  PROBLEM', u)
print('supplied crates:'); print(json.dumps(sup, indent=1))
