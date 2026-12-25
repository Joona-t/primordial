# SPDX-License-Identifier: Apache-2.0
"""Fresh adversarial pass (revalidation r2) on notices.collect_package / stdlib_notice after repair round 2.

Shapes neither earlier probe tried, aimed at the fields repair round 2 added to `validate_resource_record`
(`limits`, `notes`, `ref.matches_cargo_vcs_info`) and at the JSON reader in `supplied_resource`:
limits as dict / string / nested list / bool item / empty list / very large list; notes as dict / nested;
vcs flag as 0, 1, null, "true", or removed; path as bool; sha uppercase / wrong length; url and repository
empty strings; ref.kind with a newline; schema / version mismatch; extra top-level keys; deeply nested JSON
(RecursionError on 3.11); JSON with NaN; duplicate keys; UTF-8 BOM; whole-record atomicity (good entry first,
escaping entry second); pre-existing destination symlink pointing to another crate directory inside the
bundle; pre-existing destination hard link to a victim file (function level only: the CLI refuses an existing
output directory, so this precondition is unreachable through `primordial notices`).
Run: PYTHONPATH=language <python> fresh_attack_r2.py <scratch>
"""
import hashlib, json, os, shutil, sys, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from primordial.frontend import Diagnostic
from primordial.notices import collect_package, stdlib_notice

LANGUAGE = Path(__file__).resolve().parents[3]
RES = LANGUAGE / 'primordial' / 'notice_resources'
scratch = Path(sys.argv[1]) / 'fresh-r2'
if scratch.exists():
    shutil.rmtree(scratch)
scratch.mkdir(parents=True)
planted = scratch / 'planted.txt'; planted.write_text('planted by validator r2\n')
DIGEST = hashlib.sha256(planted.read_bytes()).hexdigest()
victim = scratch / 'victim.txt'; victim.write_text('victim content must survive\n')
VICTIM = victim.read_bytes()
TOOLCHAIN = 'release: 1.99.1\ncommit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67\n'
manifest = scratch / 'registry' / 'system-configuration-0.5.1' / 'Cargo.toml'
manifest.parent.mkdir(parents=True); manifest.write_text('[package]\nname = "system-configuration"\nversion = "0.5.1"\n')
PACKAGE = {'name': 'system-configuration', 'version': '0.5.1', 'license': 'MIT OR Apache-2.0', 'license_file': None,
           'source': 'registry+https://github.com/rust-lang/crates.io-index', 'manifest_path': str(manifest)}
sysroot = scratch / 'sysroot'; sysroot.mkdir()
results = []


def snapshot(root):
    out = {}
    for p in root.rglob('*'):
        if p.is_file() or p.is_symlink():
            out[str(p)] = (p.lstat().st_size, p.lstat().st_mtime_ns)
    return out


def case(name, kind, patch, pre_output=None, raw=None):
    """patch(data, resource_dir) mutates the record dict; raw(record_path) overwrites the record bytes instead."""
    base = scratch / ('case-' + name); base.mkdir()
    res = base / 'resources'; shutil.copytree(RES, res)
    directory = 'system-configuration-0.5.1' if kind == 'crate' else 'rust-std-1.99.1'
    record = res / directory / 'SOURCE.json'
    if raw is not None:
        raw(record)
    else:
        data = json.loads(record.read_text())
        patch(data, res / directory)
        record.write_text(json.dumps(data))
    output = base / 'out'
    if pre_output:
        pre_output(output / directory)
    before = snapshot(scratch)
    v = {'case': name, 'kind': kind}
    try:
        if kind == 'crate':
            entry, unresolved = collect_package(PACKAGE, output, resources=res)
            v['outcome'] = 'returned'; v['entry_files'] = [f['path'] for f in entry['files']]; v['unresolved'] = unresolved
            v['notice_source'] = entry['notice_source']
            json.dumps(entry)
        else:
            entry = stdlib_notice(output, TOOLCHAIN, sysroot=str(sysroot), resources=res)
            v['outcome'] = 'returned'; v['status'] = entry['status']; v['entry_files'] = [f['path'] for f in entry.get('files', [])]
            v['reason'] = entry.get('reason'); v['limits_len'] = len(entry.get('limits', [])) if isinstance(entry.get('limits'), list) else entry.get('limits')
            json.dumps(entry)
    except Diagnostic as d:
        v['outcome'] = 'Diagnostic'; v['code'] = d.code; v['message'] = d.message[:300]
    except Exception as e:  # noqa: BLE001
        v['outcome'] = 'EXCEPTION ' + type(e).__name__; v['message'] = str(e)[:300]; v['traceback'] = traceback.format_exc()[-700:]
    after = snapshot(scratch)
    changed = sorted(k for k in after if k not in before or after[k] != before[k])
    v['written_outside_output'] = [k for k in changed if not k.startswith(str(output)) and k != str(record)]
    v['output_dir_left'] = output.exists()
    v['planted_intact'] = planted.read_text() == 'planted by validator r2\n'
    v['victim_intact'] = victim.read_bytes() == VICTIM
    v['refused'] = v['outcome'] == 'Diagnostic' and v.get('code') == 'E_PACKAGE_INPUT'
    results.append(v); print(json.dumps(v, default=str))


real = lambda rd: hashlib.sha256((rd / 'LICENSE-MIT').read_bytes()).hexdigest()
setk = lambda key, value: (lambda d, rd: d.__setitem__(key, value))
setref = lambda key, value: (lambda d, rd: d['ref'].__setitem__(key, value))
for kind in ('crate', 'std'):
    # fields repair round 2 added
    case(kind + '-limits-dict', kind, setk('limits', {'a': 1}))
    case(kind + '-limits-string', kind, setk('limits', 'a single limit as text'))
    case(kind + '-limits-nested-list', kind, setk('limits', [['nested']]))
    case(kind + '-limits-bool-item', kind, setk('limits', [True]))
    case(kind + '-limits-dict-item', kind, setk('limits', [{'text': 'x'}]))
    case(kind + '-limits-empty-list', kind, setk('limits', []))
    case(kind + '-limits-huge-list', kind, setk('limits', ['L' * 10000] * 1000))
    case(kind + '-limits-control-chars', kind, setk('limits', ['a\x00b', '| c |\n# d']))
    case(kind + '-notes-dict', kind, setk('notes', {'n': 1}))
    case(kind + '-notes-nested', kind, setk('notes', [['x']]))
    case(kind + '-notes-bool-item', kind, setk('notes', [False]))
    case(kind + '-vcs-int-0', kind, setref('matches_cargo_vcs_info', 0))
    case(kind + '-vcs-int-1', kind, setref('matches_cargo_vcs_info', 1))
    case(kind + '-vcs-null', kind, setref('matches_cargo_vcs_info', None))
    case(kind + '-vcs-string-true', kind, setref('matches_cargo_vcs_info', 'true'))
    case(kind + '-vcs-list', kind, setref('matches_cargo_vcs_info', [True]))
    case(kind + '-vcs-removed', kind, lambda d, rd: d['ref'].pop('matches_cargo_vcs_info', None))
    case(kind + '-ref-extra-key-dict', kind, setref('extra', {'deep': [1, 2]}))
    case(kind + '-ref-kind-newline', kind, setref('kind', 'tag\n| injected |'))
    case(kind + '-ref-commit-empty', kind, setref('commit', ''))
    # the copier's fields, shapes not yet tried
    case(kind + '-path-bool', kind, lambda d, rd: d['files'].append({'path': True, 'sha256': DIGEST, 'url': 'x'}))
    case(kind + '-path-float', kind, lambda d, rd: d['files'].append({'path': 1.5, 'sha256': DIGEST, 'url': 'x'}))
    case(kind + '-sha-uppercase', kind, lambda d, rd: d['files'].append({'path': 'LICENSE-MIT', 'sha256': real(rd).upper(), 'url': 'x'}))
    case(kind + '-sha-wrong-length', kind, lambda d, rd: d['files'].append({'path': 'LICENSE-MIT', 'sha256': 'abc', 'url': 'x'}))
    case(kind + '-url-empty', kind, lambda d, rd: d['files'].append({'path': 'LICENSE-MIT', 'sha256': real(rd), 'url': ''}))
    case(kind + '-repository-empty', kind, setk('repository', ''))
    case(kind + '-schema-mismatch', kind, setk('schema', 'primordial-notice-resource-2'))
    case(kind + '-version-mismatch', kind, setk('version', '9.9.9'))
    case(kind + '-package-list', kind, setk('package', ['system-configuration']))
    case(kind + '-extra-top-keys', kind, lambda d, rd: d.update(bytes='many', fetched_utc=5, unknown={'x': [None]}))
    # whole-record atomicity: good entry first, escaping entry second
    case(kind + '-atomicity-good-then-escape', kind,
         lambda d, rd: d['files'].append({'path': '../../planted.txt', 'sha256': DIGEST, 'url': 'x'}))
    case(kind + '-atomicity-good-then-bad-type', kind,
         lambda d, rd: d['files'].append({'path': None, 'sha256': DIGEST, 'url': 'x'}))
    # the JSON reader
    case(kind + '-json-deep-array-1000', kind, None, raw=lambda r: r.write_text('[' * 1000 + ']' * 1000))
    case(kind + '-json-deep-object-value-1000', kind, None,
         raw=lambda r: r.write_text('{"schema": "primordial-notice-resource-1", "x": ' + '[' * 1000 + ']' * 1000 + '}'))
    case(kind + '-json-deep-array-100000', kind, None, raw=lambda r: r.write_text('[' * 100000 + ']' * 100000))
    case(kind + '-json-nan-schema', kind, None, raw=lambda r: r.write_text('{"schema": NaN, "package": "x", "version": "y"}'))
    case(kind + '-json-duplicate-files-key', kind, None,
         raw=lambda r: r.write_text(r.read_text().rstrip().rstrip('}') + ', "files": 5}'))
    case(kind + '-json-utf8-bom', kind, None, raw=lambda r: r.write_bytes(b'\xef\xbb\xbf' + r.read_bytes()))
    case(kind + '-json-trailing-garbage', kind, None, raw=lambda r: r.write_bytes(r.read_bytes() + b'\n{}'))
    case(kind + '-json-huge-string-field', kind, setk('repository', 'r' * 5_000_000))
    # destination side
    def dest_symlink_to_sibling_crate(out_dir):
        sibling = out_dir.parent / 'other-crate-1.0.0'; sibling.mkdir(parents=True)
        (sibling / 'LICENSE').write_text('sibling notice\n')
        out_dir.mkdir(parents=True); (out_dir / 'LICENSE-MIT').symlink_to(sibling / 'LICENSE')
    case(kind + '-dest-symlink-into-sibling-crate-dir', kind, lambda d, rd: None, pre_output=dest_symlink_to_sibling_crate)
    def dest_hardlink_to_victim(out_dir):
        out_dir.mkdir(parents=True); os.link(victim, out_dir / 'LICENSE-MIT')
    case(kind + '-dest-hardlink-to-victim (function-level precondition only)', kind, lambda d, rd: None, pre_output=dest_hardlink_to_victim)
    def dest_dir_where_file_goes(out_dir):
        out_dir.mkdir(parents=True); (out_dir / 'LICENSE-MIT').mkdir()
    case(kind + '-dest-directory-where-file-goes', kind, lambda d, rd: None, pre_output=dest_dir_where_file_goes)

summary = {'python': sys.version.split()[0], 'cases': len(results),
           'refused_E_PACKAGE_INPUT': sum(1 for r in results if r.get('refused')),
           'returned': [r['case'] + (':' + r.get('status', '') if r.get('status') else '') for r in results if r['outcome'] == 'returned'],
           'other_diagnostics': [r['case'] + ':' + r['code'] for r in results if r['outcome'] == 'Diagnostic' and not r['refused']],
           'tracebacks': [r['case'] + ': ' + r['outcome'] + ' ' + r.get('message', '')[:120] for r in results if r['outcome'].startswith('EXCEPTION')],
           'written_outside_output_any': [r['case'] for r in results if r['written_outside_output']],
           'planted_damaged': [r['case'] for r in results if not r['planted_intact']],
           'victim_damaged': [r['case'] for r in results if not r['victim_intact']],
           'output_dir_left_after_non_return': [r['case'] for r in results if r['output_dir_left'] and r['outcome'] != 'returned']}
print('SUMMARY', json.dumps(summary, indent=1))
json.dump({'python': sys.version, 'results': results, 'summary': summary}, open(Path(sys.argv[1]) / 'fresh-attack-r2-results.json', 'w'), indent=1, default=str)
