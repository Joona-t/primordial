# SPDX-License-Identifier: Apache-2.0
"""Function-level driver (revalidation r3): the same record shapes as cli_malformed_r3.py, applied directly to
notices.supplied_resource / collect_package / stdlib_notice against a per-case copy of notice_resources/.
Any exception that is not a Diagnostic with a registered code is a traceback. Also sweeps `ref.x` nesting depth
D in [A, B] to look for a window where the decoder reads the record but a later consumer (json.dumps of the
summary) gives up. Usage: PYTHONPATH=language <python> fn_probe_r3.py <scratch> [A B]
"""
import hashlib
import json
import os
import shutil
import sys
import traceback
from pathlib import Path

from primordial.frontend import Diagnostic
from primordial.notices import supplied_resource, collect_package, stdlib_notice, build_bundle  # noqa: F401

REPO = Path(__file__).resolve().parents[4]
LANGUAGE = REPO / 'language'
RES = LANGUAGE / 'primordial' / 'notice_resources'
REGISTRY = json.loads((LANGUAGE / 'design' / 'editor' / 'diagnostic-codes.json').read_text())['codes']
CRATE = 'system-configuration-0.5.1'
STD = 'rust-std-1.99.1'
TOOLCHAIN = 'rustc 1.99.1\nhost: aarch64-apple-darwin\nrelease: 1.99.1\ncommit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67\n'


def deep_list(d):
    return '[' * d + ']' * d


def main():
    scratch = Path(sys.argv[1]).resolve()
    sweep = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else None
    tag = 'py%d%d%d' % sys.version_info[:3]
    try:
        json.loads(deep_list(1000)); recursive = False
    except RecursionError:
        recursive = True
    W = scratch / ('fn-r3-' + tag + ('-sweep' if sweep else ''))
    if W.exists():
        shutil.rmtree(W)
    W.mkdir(parents=True)
    victim = W / 'victim.txt'; victim.write_bytes(b'fn victim\n'); vsha = hashlib.sha256(victim.read_bytes()).hexdigest()
    sysroot = W / 'empty-sysroot'; sysroot.mkdir()
    originals = {k: (RES / k / 'SOURCE.json').read_bytes() for k in (CRATE, STD)}

    def mutate(fn):
        def apply(kind):
            d = json.loads(originals[kind]); fn(d); return json.dumps(d).encode()
        return apply

    def add(path, sha=vsha):
        return mutate(lambda d: d['files'].append({'path': path, 'sha256': sha, 'url': 'validator'}))

    def ref_deep(depth):
        return lambda kind: originals[kind].replace(b'"ref": {', b'"ref": {"x": ' + deep_list(depth).encode() + b', ', 1)

    cases = [
        ('deep-array-1000', lambda k: deep_list(1000).encode()), ('deep-array-100000', lambda k: deep_list(100000).encode()),
        ('deep-object-chain-1000', lambda k: ('{"a":' * 1000 + '1' + '}' * 1000).encode()),
        ('deep-ref-extra-key-1000', ref_deep(1000)), ('deep-ref-extra-key-100000', ref_deep(100000)),
        ('deep-notes-1000', lambda k: originals[k].replace(b'"notes": [', b'"notes": [' + deep_list(1000).encode() + b', ', 1)),
        ('nul-raw-byte', lambda k: originals[k].replace(b'"schema"', b'"sch\x00ema"', 1)),
        ('nul-in-path', add('LICENSE\u0000MIT')), ('path-int', add(1)), ('path-null', add(None)), ('path-dict', add({})),
        ('missing-files', mutate(lambda d: d.pop('files'))), ('missing-ref', mutate(lambda d: d.pop('ref'))),
        ('missing-repository', mutate(lambda d: d.pop('repository'))), ('missing-schema', mutate(lambda d: d.pop('schema'))),
        ('limits-int', mutate(lambda d: d.update(limits=1))), ('limits-null', mutate(lambda d: d.update(limits=None))), ('limits-dict', mutate(lambda d: d.update(limits={}))),
        ('notes-dict', mutate(lambda d: d.update(notes={}))),
        ('path-dotdot', add('../x')), ('path-absolute', add(str(victim))), ('path-trailing-slash', mutate(lambda d: d['files'][0].update(path=d['files'][0]['path'] + '/'))),
        ('path-empty', add('')), ('path-dot', add('.')), ('path-symlink-escape', ('symlink', add('escape-link'))),
        ('empty-file', lambda k: b''), ('invalid-utf8', lambda k: b'\xff{}'),
    ]
    if sweep:
        cases = [('sweep-ref-%d' % d, ref_deep(d)) for d in range(sweep[0], sweep[1] + 1)]
    results = []
    i = 0
    for name, payload in cases:
        for kind in (CRATE, STD):
            i += 1
            resources = W / ('res-%03d' % i); shutil.copytree(RES, resources)
            rec = resources / kind / 'SOURCE.json'
            if isinstance(payload, tuple):
                (resources / kind / 'escape-link').symlink_to(victim); rec.write_bytes(payload[1](kind))
            else:
                rec.write_bytes(payload(kind))
            out = W / ('out-%03d' % i)
            row = {'case': name, 'kind': kind}
            before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in (victim,)}
            try:
                if kind == CRATE:
                    manifest = resources / 'registry' / CRATE / 'Cargo.toml'; manifest.parent.mkdir(parents=True)
                    manifest.write_text('[package]\nname = "system-configuration"\nversion = "0.5.1"\n')
                    package = {'name': 'system-configuration', 'version': '0.5.1', 'license': 'MIT OR Apache-2.0', 'license_file': None,
                               'source': 'registry+https://github.com/rust-lang/crates.io-index', 'manifest_path': str(manifest)}
                    entry, unresolved = collect_package(package, out, resources=resources)
                    # the bundle writer's consumers: what build_bundle does with the entry
                    summary = {'packages': [entry], 'unresolved': unresolved}
                    json.dumps(summary, indent=2, sort_keys=True, default=str)
                    json.dumps(summary, default=str)
                    row.update(outcome='returned', files=len(entry['files']), unresolved=[u['reason'][:80] for u in unresolved])
                else:
                    std = stdlib_notice(out, TOOLCHAIN, sysroot=str(sysroot), resources=resources)
                    json.dumps(std, indent=2, sort_keys=True); json.dumps(std)
                    row.update(outcome='returned', status=std['status'], reason=std.get('reason', '')[:80])
            except Diagnostic as exc:
                row.update(outcome='refused', code=exc.code, registered=exc.code in REGISTRY, message=exc.message[:160])
            except BaseException as exc:  # noqa: BLE001
                row.update(outcome='TRACEBACK', exc=type(exc).__name__, where=traceback.format_exc().strip().splitlines()[-3:])
            row['output_exists'] = out.exists()
            row['victim_changed'] = any(hashlib.sha256(p.read_bytes()).hexdigest() != h for p, h in before.items())
            # anything written outside out/ and the resources copy?
            stray = [str(p) for p in W.rglob('*') if p.is_file() and not str(p).startswith(str(out)) and not str(p).startswith(str(resources)) and p != victim and p.stat().st_mtime > before_time] if (before_time := os.stat(resources).st_mtime) else []
            row['stray_files'] = stray
            results.append(row)
            print(json.dumps(row, default=str), flush=True)
    totals = {'cases': len(results), 'refused': sum(r['outcome'] == 'refused' for r in results), 'returned': sum(r['outcome'] == 'returned' for r in results),
              'tracebacks': [r['kind'] + '/' + r['case'] + ':' + r.get('exc', '') for r in results if r['outcome'] == 'TRACEBACK'],
              'unregistered': [r for r in results if r.get('registered') is False], 'victim_changed': [r['case'] for r in results if r['victim_changed']],
              'stray': [r['case'] for r in results if r['stray_files']], 'output_left_after_refusal': [r['case'] for r in results if r['outcome'] == 'refused' and r['output_exists']]}
    print(json.dumps(totals, indent=1))
    (W / 'results.json').write_text(json.dumps({'version': sys.version, 'recursive_decoder': recursive, 'totals': totals, 'results': results}, indent=1, default=str))
    return 0 if not totals['tracebacks'] and not totals['unregistered'] and not totals['victim_changed'] else 1


if __name__ == '__main__':
    sys.exit(main())
