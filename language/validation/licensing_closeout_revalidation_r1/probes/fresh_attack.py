# SPDX-License-Identifier: Apache-2.0
"""Fresh adversarial pass (revalidation r1) on notices.copy_supplied / collect_package / stdlib_notice.

Shapes the scrutiny probe did not try: sha256/url non-string, ref missing or wrong, repository wrong,
notes/limits wrong type, files empty, duplicate paths, over-long path (ENAMETOOLONG), symlink loop in
the resource dir, destination intermediate directory being a symlink, case-variant of a real file,
unicode path, path to a directory, record keys with the reserved name `directory`, deep nesting.
Run: PYTHONPATH=language python3.11 fresh_attack.py <scratch>
"""
import hashlib, json, os, shutil, sys, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from primordial.frontend import Diagnostic
from primordial.notices import collect_package, stdlib_notice

LANGUAGE = Path(__file__).resolve().parents[3]
RES = LANGUAGE / 'primordial' / 'notice_resources'
scratch = Path(sys.argv[1]) / 'fresh'
if scratch.exists():
    shutil.rmtree(scratch)
scratch.mkdir(parents=True)
planted = scratch / 'planted.txt'; planted.write_text('planted by validator\n')
DIGEST = hashlib.sha256(planted.read_bytes()).hexdigest()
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


def case(name, kind, patch, pre_output=None):
    """patch(data, resource_dir) mutates the record dict in place; pre_output(output_dir) prepares the destination."""
    base = scratch / ('case-' + name); base.mkdir()
    res = base / 'resources'; shutil.copytree(RES, res)
    directory = 'system-configuration-0.5.1' if kind == 'crate' else 'rust-std-1.99.1'
    record = res / directory / 'SOURCE.json'
    data = json.loads(record.read_text())
    patch(data, res / directory)
    record.write_text(json.dumps(data))
    output = base / 'out'
    if pre_output:
        pre_output(output / directory if kind == 'crate' else output / directory)
    before = snapshot(scratch)
    v = {'case': name, 'kind': kind}
    try:
        if kind == 'crate':
            entry, unresolved = collect_package(PACKAGE, output, resources=res)
            v['outcome'] = 'returned'; v['entry_files'] = [f['path'] for f in entry['files']]; v['unresolved'] = unresolved
        else:
            entry = stdlib_notice(output, TOOLCHAIN, sysroot=str(sysroot), resources=res)
            v['outcome'] = 'returned'; v['status'] = entry['status']; v['entry_files'] = [f['path'] for f in entry.get('files', [])]
            v['reason'] = entry.get('reason')
            json.dumps(entry, default=None)  # the summary must be serializable (build_bundle writes it)
    except Diagnostic as d:
        v['outcome'] = 'Diagnostic'; v['code'] = d.code; v['message'] = d.message
    except Exception as e:  # noqa: BLE001
        v['outcome'] = 'EXCEPTION ' + type(e).__name__; v['message'] = str(e)[:300]; v['traceback'] = traceback.format_exc()[-700:]
    after = snapshot(scratch)
    changed = sorted(k for k in after if k not in before or after[k] != before[k])
    v['written_outside_output'] = [k for k in changed if not k.startswith(str(output)) and k != str(record)]
    v['output_dir_left'] = output.exists()
    v['planted_intact'] = planted.read_text() == 'planted by validator\n'
    v['refused'] = v['outcome'] == 'Diagnostic' and v.get('code') == 'E_PACKAGE_INPUT'
    results.append(v); print(json.dumps(v, default=str))


def add(path=None, sha=DIGEST, url='tampered', **extra):
    def patch(d, rd):
        item = {'path': path, 'sha256': sha, 'url': url}; item.update(extra); d['files'].append(item)
    return patch


real = lambda rd: hashlib.sha256((rd / 'LICENSE-MIT').read_bytes()).hexdigest()
for kind in ('crate', 'std'):
    case(kind + '-sha-int', kind, add('LICENSE-MIT', sha=5))
    case(kind + '-sha-none', kind, add('LICENSE-MIT', sha=None))
    case(kind + '-url-list', kind, add('LICENSE-MIT', url=['x']))
    case(kind + '-item-extra-keys', kind, add('LICENSE-MIT', sha=DIGEST, bogus={'a': 1}))
    case(kind + '-ref-missing', kind, lambda d, rd: d.pop('ref'))
    case(kind + '-ref-list', kind, lambda d, rd: d.__setitem__('ref', ['tag', 'x']))
    case(kind + '-ref-commit-int', kind, lambda d, rd: d['ref'].__setitem__('commit', 7))
    case(kind + '-repository-list', kind, lambda d, rd: d.__setitem__('repository', ['a']))
    case(kind + '-repository-missing', kind, lambda d, rd: d.pop('repository'))
    case(kind + '-notes-int', kind, lambda d, rd: d.__setitem__('notes', 5))
    case(kind + '-notes-string', kind, lambda d, rd: d.__setitem__('notes', 'just a note'))
    case(kind + '-limits-int', kind, lambda d, rd: d.__setitem__('limits', 5))
    case(kind + '-limits-null', kind, lambda d, rd: d.__setitem__('limits', None))
    case(kind + '-files-empty', kind, lambda d, rd: d.__setitem__('files', []))
    case(kind + '-files-dict', kind, lambda d, rd: d.__setitem__('files', {'path': 'LICENSE-MIT'}))
    case(kind + '-duplicate-path', kind, lambda d, rd: d['files'].append(dict(d['files'][0])))
    case(kind + '-directory-key', kind, lambda d, rd: d.__setitem__('directory', str(scratch)))
    case(kind + '-path-too-long', kind, add('a' * 300 + '/' + 'b' * 300 + '/' + 'c' * 5000))
    case(kind + '-path-name-too-long', kind, add('x' * 1024))
    case(kind + '-unicode-path', kind, add('licénse-☃.txt'))
    case(kind + '-case-variant-of-real-file', kind, lambda d, rd: d['files'].append({'path': 'license-mit', 'sha256': real(rd), 'url': 'x'}))
    case(kind + '-path-is-directory', kind, lambda d, rd: ((rd / 'subdir').mkdir(), d['files'].append({'path': 'subdir', 'sha256': DIGEST, 'url': 'x'})))
    case(kind + '-path-is-the-record', kind, lambda d, rd: d['files'].append({'path': 'SOURCE.json', 'sha256': DIGEST, 'url': 'x'}))
    def loop(d, rd):
        (rd / 'loop-a').symlink_to(rd / 'loop-b'); (rd / 'loop-b').symlink_to(rd / 'loop-a')
        d['files'].append({'path': 'loop-a/planted.txt', 'sha256': DIGEST, 'url': 'x'})
    case(kind + '-symlink-loop', kind, loop)
    def self_loop(d, rd):
        (rd / 'self').symlink_to(rd / 'self'); d['files'].append({'path': 'self', 'sha256': DIGEST, 'url': 'x'})
    case(kind + '-symlink-self-loop', kind, self_loop)
    def deep(d, rd):
        d['files'].append({'path': '/'.join(['d'] * 60) + '/planted.txt', 'sha256': DIGEST, 'url': 'x'})
    case(kind + '-deep-nesting-missing', kind, deep)
    def dest_dir_link(out_dir):
        out_dir.mkdir(parents=True); (out_dir / 'sub').symlink_to(scratch)
    case(kind + '-dest-intermediate-dir-symlink', kind,
         lambda d, rd: ((rd / 'sub').mkdir(), shutil.copy(rd / 'LICENSE-MIT', rd / 'sub' / 'planted.txt'),
                        d['files'].append({'path': 'sub/planted.txt', 'sha256': real(rd), 'url': 'x'})), pre_output=dest_dir_link)
    def dest_dotdot_link(out_dir):
        out_dir.mkdir(parents=True); (out_dir / 'up').symlink_to('..')
    case(kind + '-dest-relative-symlink-up', kind,
         lambda d, rd: ((rd / 'up').mkdir(), shutil.copy(rd / 'LICENSE-MIT', rd / 'up' / 'x.txt'),
                        d['files'].append({'path': 'up/x.txt', 'sha256': real(rd), 'url': 'x'})), pre_output=dest_dotdot_link)

summary = {'cases': len(results), 'refused_E_PACKAGE_INPUT': sum(1 for r in results if r.get('refused')),
           'returned': [r['case'] + (':' + r.get('status', '') if r.get('status') else '') for r in results if r['outcome'] == 'returned'],
           'other_diagnostics': [r['case'] + ':' + r['code'] for r in results if r['outcome'] == 'Diagnostic' and not r['refused']],
           'tracebacks': [r['case'] + ': ' + r['outcome'] + ' ' + r.get('message', '')[:120] for r in results if r['outcome'].startswith('EXCEPTION')],
           'written_outside_output_any': [r['case'] for r in results if r['written_outside_output']],
           'planted_damaged': [r['case'] for r in results if not r['planted_intact']],
           'scratch_planted_in_output_dir_left': [r['case'] for r in results if r['output_dir_left'] and r['outcome'] != 'returned']}
print('SUMMARY', json.dumps(summary, indent=1))
json.dump({'python': sys.version, 'results': results, 'summary': summary}, open(Path(sys.argv[1]) / 'fresh-attack-results.json', 'w'), indent=1, default=str)
