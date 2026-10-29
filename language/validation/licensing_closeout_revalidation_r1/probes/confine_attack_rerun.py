# SPDX-License-Identifier: Apache-2.0
"""(Re-run copy for revalidation; identical cases to the scrutiny probe.) Independent attack on notices.copy_supplied / collect_package / stdlib_notice with tampered SOURCE.json records.

Run: PYTHONPATH=language python3.11 language/validation/licensing_closeout_revalidation_r1/probes/confine_attack_rerun.py <scratch>
Every case writes a fresh copy of notice_resources, tampers one record, plants a file outside, and asks:
did the call raise E_PACKAGE_INPUT, was anything written outside the output directory, was the output dir left?
"""
import hashlib, json, os, shutil, sys, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from primordial.frontend import Diagnostic
from primordial.notices import collect_package, stdlib_notice, copy_supplied

LANGUAGE = Path(__file__).resolve().parents[3]
RES = LANGUAGE / 'primordial' / 'notice_resources'
scratch = Path(sys.argv[1]) / 'confine'
if scratch.exists():
    shutil.rmtree(scratch)
scratch.mkdir(parents=True)
planted = scratch / 'planted.txt'
planted.write_text('planted by validator\n')
DIGEST = hashlib.sha256(planted.read_bytes()).hexdigest()
TOOLCHAIN = 'release: 1.99.1\ncommit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67\n'
manifest = scratch / 'registry' / 'system-configuration-0.5.1' / 'Cargo.toml'
manifest.parent.mkdir(parents=True)
manifest.write_text('[package]\nname = "system-configuration"\nversion = "0.5.1"\n')
PACKAGE = {'name': 'system-configuration', 'version': '0.5.1', 'license': 'MIT OR Apache-2.0', 'license_file': None,
           'source': 'registry+https://github.com/rust-lang/crates.io-index', 'manifest_path': str(manifest)}
sysroot = scratch / 'sysroot'; sysroot.mkdir()


def snapshot(root):
    out = {}
    for p in root.rglob('*'):
        if p.is_file() or p.is_symlink():
            out[str(p)] = (p.lstat().st_size, p.lstat().st_mtime_ns)
    return out


results = []


def case(name, kind, mutate, path_value=None, resources_link=False):
    """mutate(resources_dir, directory) -> path value to put into the record (or path_value)."""
    base = scratch / ('case-' + name)
    base.mkdir()
    real_res = base / 'resources'
    shutil.copytree(RES, real_res)
    directory = 'system-configuration-0.5.1' if kind == 'crate' else 'rust-std-1.99.1'
    value = mutate(real_res, directory) if mutate else path_value
    record = real_res / directory / 'SOURCE.json'
    data = json.loads(record.read_text())
    data['files'].append({'path': value, 'sha256': DIGEST, 'url': 'tampered'})
    record.write_text(json.dumps(data))
    resources = real_res
    if resources_link:
        link = base / 'resources-link'
        link.symlink_to(real_res)
        resources = link
    bundles = base / 'bundles'; bundles.mkdir()
    output = bundles / 'out'
    before = snapshot(scratch)
    verdict = {'case': name, 'kind': kind, 'path': value if isinstance(value, str) else repr(value)}
    try:
        if kind == 'crate':
            entry, unresolved = collect_package(PACKAGE, output, resources=resources)
        else:
            entry = stdlib_notice(output, TOOLCHAIN, sysroot=str(sysroot), resources=resources)
            unresolved = None
        verdict['outcome'] = 'returned'
        verdict['entry_files'] = [f['path'] for f in (entry['files'] if isinstance(entry, dict) and 'files' in entry else [])]
        verdict['unresolved'] = unresolved
    except Diagnostic as d:
        verdict['outcome'] = 'Diagnostic'; verdict['code'] = d.code; verdict['message'] = d.message
    except Exception as e:  # noqa: BLE001
        verdict['outcome'] = 'EXCEPTION ' + type(e).__name__; verdict['message'] = str(e)[:300]
        verdict['traceback'] = traceback.format_exc()[-600:]
    after = snapshot(scratch)
    new_or_changed = sorted(k for k in after if k not in before or after[k] != before[k])
    outside = [k for k in new_or_changed if not k.startswith(str(output)) and k != str(record)]
    verdict['written_outside_output'] = outside
    verdict['output_dir_left'] = output.exists()
    verdict['planted_intact'] = planted.read_text() == 'planted by validator\n'
    verdict['refused'] = verdict['outcome'] == 'Diagnostic' and verdict.get('code') == 'E_PACKAGE_INPUT'
    results.append(verdict)
    print(json.dumps(verdict, indent=None, default=str))


def rel_escape(res, d):
    depth = len((res / d).relative_to(scratch).parts)
    return '/'.join(['..'] * depth) + '/planted.txt'


def symlink_file(res, d):
    (res / d / 'LINK-FILE').symlink_to(planted); return 'LINK-FILE'


def symlink_dir(res, d):
    (res / d / 'linkdir').symlink_to(scratch); return 'linkdir/planted.txt'


def dotdot_inside_symlink_dir(res, d):
    sub = res / d / 'sub'; sub.mkdir()
    (sub / 'deep').symlink_to(scratch); return 'sub/deep/planted.txt'


def hidden_dotdot(res, d):
    return 'a/../' + rel_escape(res, d)

def dotslash(res, d):
    return './LICENSE-MIT'  # benign relative form of a real file: hash will mismatch, must not escape

def trailing_slash(res, d):
    return rel_escape(res, d) + '/'

def nul(res, d):
    return 'LICENSE\x00MIT'

def newline(res, d):
    return 'LICENSE-MIT\n'

def backslash(res, d):
    return '..\\..\\..\\planted.txt'

def dest_symlink_case(res, d):
    # Destination side: the output crate dir exists already with a symlink named like the record path pointing outside.
    return 'DEST-LINK'

def tilde(res, d):
    return '~/planted.txt'

def dot_only(res, d):
    return '.'

def nonstring(res, d):
    return 12345

def listpath(res, d):
    return ['LICENSE-MIT']

def nonepath(res, d):
    return None

for kind in ('crate', 'std'):
    case(kind + '-rel-escape', kind, rel_escape)
    case(kind + '-abs', kind, lambda r, d: str(planted))
    case(kind + '-symlink-file', kind, symlink_file)
    case(kind + '-symlink-dir', kind, symlink_dir)
    case(kind + '-dotdot-after-symlink-dir', kind, dotdot_inside_symlink_dir)
    case(kind + '-hidden-dotdot', kind, hidden_dotdot)
    case(kind + '-trailing-slash', kind, trailing_slash)
    case(kind + '-nul', kind, nul)
    case(kind + '-newline', kind, newline)
    case(kind + '-backslash', kind, backslash)
    case(kind + '-tilde', kind, tilde)
    case(kind + '-dot-only', kind, dot_only)
    case(kind + '-dotslash', kind, dotslash)
    case(kind + '-empty', kind, None, path_value='')
    case(kind + '-nonstring-int', kind, nonstring)
    case(kind + '-list', kind, listpath)
    case(kind + '-none', kind, nonepath)
    case(kind + '-resources-root-is-symlink', kind, rel_escape, resources_link=True)
    case(kind + '-symlink-file-via-symlinked-root', kind, symlink_file, resources_link=True)

# Destination-side symlink: pre-existing output crate directory holding a symlink to outside.
base = scratch / 'case-dest-symlink'; base.mkdir()
res = base / 'resources'; shutil.copytree(RES, res)
record = res / 'system-configuration-0.5.1' / 'SOURCE.json'
data = json.loads(record.read_text()); data['files'].append({'path': 'DEST-LINK', 'sha256': hashlib.sha256((res/'system-configuration-0.5.1'/'LICENSE-MIT').read_bytes()).hexdigest(), 'url': 'x'})
(res/'system-configuration-0.5.1'/'DEST-LINK').write_bytes((res/'system-configuration-0.5.1'/'LICENSE-MIT').read_bytes())
record.write_text(json.dumps(data))
out = base / 'out'; (out / 'system-configuration-0.5.1').mkdir(parents=True)
victim = base / 'victim.txt'; victim.write_text('victim\n')
(out / 'system-configuration-0.5.1' / 'DEST-LINK').symlink_to(victim)
try:
    entry, unresolved = collect_package(PACKAGE, out, resources=res)
    v = {'case': 'dest-symlink', 'outcome': 'returned', 'entry_files': [f['path'] for f in entry['files']], 'unresolved': unresolved}
except Diagnostic as d:
    v = {'case': 'dest-symlink', 'outcome': 'Diagnostic', 'code': d.code, 'message': d.message}
v['victim_intact'] = victim.read_text() == 'victim\n'
v['refused'] = v['outcome'] == 'Diagnostic' and v.get('code') == 'E_PACKAGE_INPUT'
results.append(v); print(json.dumps(v))

# Malformed record shapes (not escapes): files not a list, item missing keys, sha256 missing.
for name, patch in (('files-not-list', lambda d: d.__setitem__('files', 'LICENSE-MIT')),
                    ('item-missing-path', lambda d: d['files'].append({'sha256': DIGEST, 'url': 'x'})),
                    ('item-missing-sha', lambda d: d['files'].append({'path': 'LICENSE-MIT', 'url': 'x'})),
                    ('item-not-dict', lambda d: d['files'].append('LICENSE-MIT'))):
    base = scratch / ('case-malformed-' + name); base.mkdir()
    res = base / 'resources'; shutil.copytree(RES, res)
    record = res / 'system-configuration-0.5.1' / 'SOURCE.json'
    data = json.loads(record.read_text()); patch(data); record.write_text(json.dumps(data))
    out = base / 'out'
    try:
        entry, unresolved = collect_package(PACKAGE, out, resources=res)
        v = {'case': 'malformed-' + name, 'outcome': 'returned', 'entry_files': [f['path'] for f in entry['files']], 'unresolved': unresolved}
    except Diagnostic as d:
        v = {'case': 'malformed-' + name, 'outcome': 'Diagnostic', 'code': d.code, 'message': d.message}
    except Exception as e:  # noqa: BLE001
        v = {'case': 'malformed-' + name, 'outcome': 'EXCEPTION ' + type(e).__name__, 'message': str(e)[:200]}
    v['output_dir_left'] = out.exists()
    results.append(v); print(json.dumps(v))

summary = {'cases': len(results), 'refused_E_PACKAGE_INPUT': sum(1 for r in results if r.get('refused')),
           'written_outside_output_any': [r['case'] for r in results if r.get('written_outside_output')],
           'planted_damaged': [r['case'] for r in results if r.get('planted_intact') is False],
           'victim_damaged': [r['case'] for r in results if r.get('victim_intact') is False],
           'tracebacks': [r['case'] + ': ' + r['outcome'] for r in results if r['outcome'].startswith('EXCEPTION')],
           'returned': [r['case'] for r in results if r['outcome'] == 'returned']}
print('SUMMARY', json.dumps(summary, indent=1))
json.dump({'results': results, 'summary': summary}, open(Path(sys.argv[1]) / 'confine-attack-results.json', 'w'), indent=1, default=str)
