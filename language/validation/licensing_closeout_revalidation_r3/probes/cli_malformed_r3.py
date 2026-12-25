# SPDX-License-Identifier: Apache-2.0
"""CLI entry-point attack driver (revalidation r3, VAL-F-LICENSE after repair round 3).

Copies language/primordial/ to <scratch>/cli-r3-<tag>/pkg, tampers one SOURCE.json per case
(crate record system-configuration-0.5.1 or rust-std-1.99.1), runs
`python -m primordial notices --output <bundle> --json` from the copy, restores the record and checks:
  * stdout is exactly one JSON line; stderr is empty (anything else is a traceback or stray output);
  * an error carries a code registered in design/editor/diagnostic-codes.json;
  * nothing is written outside the bundle directory (mtime scan of the scratch tree, planted victims hashed);
  * the outcome matches the expectation computed for this interpreter before the run.
Usage: cli_malformed_r3.py <scratch> <python> [--sweep A B]   (sweep: ref.x nesting depths A..B, inclusive)
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
LANGUAGE = REPO / 'language'
REGISTRY = json.loads((LANGUAGE / 'design' / 'editor' / 'diagnostic-codes.json').read_text())['codes']
CRATE = 'system-configuration-0.5.1'
STD = 'rust-std-1.99.1'


def deep_list(d):
    return '[' * d + ']' * d


def deep_obj(d):
    return '{"a":' * d + '1' + '}' * d


def main():
    scratch = Path(sys.argv[1]).resolve()
    py = sys.argv[2]
    sweep = None
    if '--sweep' in sys.argv:
        i = sys.argv.index('--sweep')
        sweep = (int(sys.argv[i + 1]), int(sys.argv[i + 2]))
    ver = subprocess.run([py, '-c', 'import sys;print("%d.%d.%d"%sys.version_info[:3])'], capture_output=True, text=True).stdout.strip()
    tag = 'py' + ver.replace('.', '')[:3]
    # does this interpreter's decoder recurse? (decides the expectation for deep shapes)
    probe = subprocess.run([py, '-c', 'import json\ntry:\n json.loads("["*1000+"]"*1000); print("iterative")\nexcept RecursionError: print("recursive")'], capture_output=True, text=True).stdout.strip()
    recursive = probe == 'recursive'
    C = scratch / ('cli-r3-' + tag + ('-sweep' if sweep else ''))
    if C.exists():
        shutil.rmtree(C)
    (C / 'pkg').mkdir(parents=True)
    shutil.copytree(LANGUAGE / 'primordial', C / 'pkg' / 'primordial', ignore=shutil.ignore_patterns('__pycache__'))
    victim_dir = scratch / 'victim'
    victim_dir.mkdir(exist_ok=True)
    victim = victim_dir / 'planted.txt'
    victim.write_bytes(b'planted by validator r3\n')
    victim2 = victim_dir / 'sub' / 'planted2.txt'
    victim2.parent.mkdir(exist_ok=True)
    victim2.write_bytes(b'planted2 by validator r3\n')
    vsha = hashlib.sha256(victim.read_bytes()).hexdigest()
    v2sha = hashlib.sha256(victim2.read_bytes()).hexdigest()
    victim_snapshot = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in (victim, victim2)}
    res = C / 'pkg' / 'primordial' / 'notice_resources'
    originals = {k: (res / k / 'SOURCE.json').read_bytes() for k in (CRATE, STD)}
    # a copy of the real LICENSE-MIT content hash, to make a "same file, odd path" case verifiable
    crate_record = json.loads(originals[CRATE])
    mit_sha = crate_record['files'][0]['sha256']

    def mutate(fn):
        def apply(kind):
            data = json.loads(originals[kind])
            fn(data)
            return json.dumps(data).encode()
        return apply

    def add(path, sha=vsha):
        return mutate(lambda d: d['files'].append({'path': path, 'sha256': sha, 'url': 'validator'}))

    def raw(b):
        return lambda kind: b

    # (name, kinds, payload, expectation) ; expectation: 'refused:<fragment>' | 'benign:<status>' | callable(kind)->expectation
    def deep_expect(frag_iterative):
        return ('refused:not valid JSON' if recursive else frag_iterative)
    cases = [
        ('deep-array-1000', ('crate', 'std'), raw(deep_list(1000).encode()), deep_expect('refused:not a JSON object')),
        ('deep-array-100000', ('crate', 'std'), raw(deep_list(100000).encode()), deep_expect('refused:not a JSON object')),
        ('deep-object-chain-1000', ('crate', 'std'), raw(deep_obj(1000).encode()), deep_expect('benign:incomplete')),
        ('deep-object-chain-100000', ('crate', 'std'), raw(deep_obj(100000).encode()), deep_expect('benign:incomplete')),
        ('deep-value-under-schema-1000', ('crate', 'std'), raw(('{"schema": "primordial-notice-resource-1", "x": ' + deep_list(1000) + '}').encode()), deep_expect('benign:incomplete')),
        ('deep-ref-extra-key-1000', ('crate', 'std'), lambda kind: originals[kind].replace(b'"ref": {', b'"ref": {"x": ' + deep_list(1000).encode() + b', ', 1), deep_expect('benign:complete')),
        ('deep-ref-extra-key-100000', ('crate', 'std'), lambda kind: originals[kind].replace(b'"ref": {', b'"ref": {"x": ' + deep_list(100000).encode() + b', ', 1), deep_expect('benign:complete')),
        ('deep-files-item-extra-key-1000', ('crate', 'std'), lambda kind: originals[kind].replace(b'"bytes":', b'"deep": ' + deep_list(1000).encode() + b', "bytes":', 1), deep_expect('benign:complete')),
        # (first attempt built this payload with json.loads in the driver process, which is 3.11 and recurses: driver bug, log retained)
        ('deep-notes-1000', ('crate', 'std'), lambda kind: originals[kind].replace(b'"notes": [', b'"notes": [' + deep_list(1000).encode() + b', ', 1), deep_expect('refused:notes[0] is not a string')),
        ('deep-repository-1000', ('crate', 'std'), lambda kind: originals[kind].replace(b'"repository": "', b'"repository": ' + deep_list(1000).encode() + b', "repository_old": "', 1), deep_expect('refused:repository is not a string')),
        ('deep-limits-1000', ('std',), lambda kind: originals[kind].replace(b'"limits": [', b'"limits": [' + deep_list(1000).encode() + b', ', 1), deep_expect('refused:limits[0] is not a string')),
        ('nul-raw-byte-in-file', ('crate', 'std'), lambda kind: originals[kind].replace(b'"schema"', b'"sch\x00ema"', 1), 'refused:not valid JSON'),
        ('nul-escaped-in-path', ('crate', 'std'), add('LICENSE\u0000MIT'), 'refused:contains a NUL byte'),
        ('nul-escaped-in-repository', ('crate', 'std'), mutate(lambda d: d.update(repository='https://x\u0000y')), 'benign:complete'),
        ('nul-escaped-in-ref-name', ('crate', 'std'), mutate(lambda d: d['ref'].update(name='v\u00000')), 'benign:complete'),
        ('nul-escaped-in-sha256', ('crate', 'std'), mutate(lambda d: d['files'][0].update(sha256='\u0000' + d['files'][0]['sha256'][1:])), 'benign:incomplete'),
        ('path-int', ('crate', 'std'), add(12345), 'refused:path is not a string'),
        ('path-float', ('crate', 'std'), add(1.5), 'refused:path is not a string'),
        ('path-list', ('crate', 'std'), add(['LICENSE-MIT']), 'refused:path is not a string'),
        ('path-dict', ('crate', 'std'), add({'p': 'LICENSE-MIT'}), 'refused:path is not a string'),
        ('path-null', ('crate', 'std'), add(None), 'refused:path is not a string'),
        ('path-bool', ('crate', 'std'), add(True), 'refused:path is not a string'),
        ('missing-files', ('crate', 'std'), mutate(lambda d: d.pop('files')), 'refused:files is not a list'),
        ('missing-ref', ('crate', 'std'), mutate(lambda d: d.pop('ref')), 'refused:ref lacks string kind, name and commit'),
        ('missing-ref-commit', ('crate', 'std'), mutate(lambda d: d['ref'].pop('commit')), 'refused:ref lacks string kind, name and commit'),
        ('missing-repository', ('crate', 'std'), mutate(lambda d: d.pop('repository')), 'refused:repository is not a string'),
        ('missing-schema', ('crate', 'std'), mutate(lambda d: d.pop('schema')), 'benign:incomplete'),
        ('missing-package', ('crate', 'std'), mutate(lambda d: d.pop('package')), 'benign:incomplete'),
        ('missing-version', ('crate', 'std'), mutate(lambda d: d.pop('version')), 'benign:incomplete'),
        ('item-missing-path', ('crate', 'std'), mutate(lambda d: d['files'][0].pop('path')), 'refused:files[0].path is not a string'),
        ('item-missing-sha256', ('crate', 'std'), mutate(lambda d: d['files'][0].pop('sha256')), 'refused:files[0].sha256 is not a string'),
        ('item-missing-url', ('crate', 'std'), mutate(lambda d: d['files'][0].pop('url')), 'refused:files[0].url is not a string'),
        ('empty-object', ('crate', 'std'), raw(b'{}'), 'benign:incomplete'),
        ('empty-file', ('crate', 'std'), raw(b''), 'refused:not valid JSON'),
        ('invalid-utf8', ('crate', 'std'), raw(b'\xff\xfe{}'), 'refused:not valid JSON'),
        ('utf16-encoded', ('crate', 'std'), lambda kind: originals[kind].decode().encode('utf-16'), 'refused:not valid JSON'),
        ('files-empty-list', ('crate', 'std'), mutate(lambda d: d.update(files=[])), 'benign:incomplete'),
        ('limits-int', ('crate', 'std'), mutate(lambda d: d.update(limits=5)), 'refused:limits is not a list'),
        ('limits-null', ('crate', 'std'), mutate(lambda d: d.update(limits=None)), 'refused:limits is not a list'),
        ('limits-dict', ('crate', 'std'), mutate(lambda d: d.update(limits={'a': 1})), 'refused:limits is not a list'),
        ('notes-int', ('crate', 'std'), mutate(lambda d: d.update(notes=5)), 'refused:notes is not a list'),
        ('notes-null', ('crate', 'std'), mutate(lambda d: d.update(notes=None)), 'refused:notes is not a list'),
        ('notes-dict', ('crate', 'std'), mutate(lambda d: d.update(notes={'a': 1})), 'refused:notes is not a list'),
        ('vcs-flag-int', ('crate', 'std'), mutate(lambda d: d['ref'].update(matches_cargo_vcs_info=0)), 'refused:ref.matches_cargo_vcs_info is not a boolean'),
        ('path-dotdot', ('crate', 'std'), add('../planted.txt'), 'refused:escapes its directory'),
        ('path-dotdot-to-victim', ('crate', 'std'), add(os.path.relpath(victim, res / CRATE)), 'refused:escapes its directory'),
        ('path-absolute-victim', ('crate', 'std'), add(str(victim)), 'refused:escapes its directory'),
        ('path-absolute-etc-hosts', ('crate', 'std'), add('/etc/hosts', hashlib.sha256(Path('/etc/hosts').read_bytes()).hexdigest()), 'refused:escapes its directory'),
        ('path-double-slash-absolute', ('crate', 'std'), add('//' + str(victim).lstrip('/')), 'refused:escapes its directory'),
        ('path-symlink-file-to-victim', ('crate', 'std'), ('symlink', 'escape-link', victim, add('escape-link')), 'refused:escapes its directory'),
        ('path-symlink-dir-to-victim-dir', ('crate', 'std'), ('symlink', 'escape-dir', victim_dir, add('escape-dir/planted.txt')), 'refused:escapes its directory'),
        ('path-symlink-dir-sub-to-victim', ('crate', 'std'), ('symlink', 'escape-dir2', victim_dir, add('escape-dir2/sub/planted2.txt', v2sha)), 'refused:escapes its directory'),
        ('path-trailing-slash', ('crate',), mutate(lambda d: d['files'][0].update(path='LICENSE-MIT/')), 'benign:complete'),
        ('path-dot-slash-prefix', ('crate',), mutate(lambda d: d['files'][0].update(path='./LICENSE-MIT')), 'benign:complete'),
        ('path-trailing-slash-dot', ('crate',), mutate(lambda d: d['files'][0].update(path='LICENSE-MIT/.')), 'benign:complete'),
        ('path-empty-string', ('crate', 'std'), add(''), 'refused:escapes its directory'),
        ('path-dot', ('crate', 'std'), add('.'), 'refused:escapes its directory'),
        ('path-root-slash', ('crate', 'std'), add('/'), 'refused:escapes its directory'),
        ('path-dotdot-mid', ('crate', 'std'), add('a/../../planted.txt'), 'refused:escapes its directory'),
        ('path-backslash-dotdot', ('crate', 'std'), add('..\\planted.txt'), 'benign:incomplete'),
        ('path-tilde', ('crate', 'std'), add('~/planted.txt'), 'benign:incomplete'),
        ('path-newline', ('crate', 'std'), add('LICENSE\nMIT'), 'benign:incomplete'),
        ('path-5000-chars', ('crate', 'std'), add('x' * 5000), None),  # 3.11 E_HOST_IO (ENAMETOOLONG) / 3.15 incomplete: any registered outcome without traceback
        ('record-is-symlink-to-etc-hosts', ('crate', 'std'), ('record-symlink', Path('/etc/hosts')), 'refused:not valid JSON'),
        ('record-is-directory', ('crate', 'std'), ('record-dir',), 'benign:incomplete'),
        ('record-is-symlink-to-victim-dir', ('crate', 'std'), ('record-symlink', victim_dir), 'benign:incomplete'),
    ]
    if sweep:
        cases = [('sweep-deep-ref-extra-key-%d' % d, ('crate',), (lambda d: (lambda kind: originals[kind].replace(b'"ref": {', b'"ref": {"x": ' + deep_list(d).encode() + b', ', 1)))(d), None) for d in range(sweep[0], sweep[1] + 1)]

    env = dict(os.environ, PYTHONPATH=str(C / 'pkg'), PRIMORDIAL_CARGO_TARGET_DIR='/private/tmp/primordial-native-readiness/target')
    env.pop('PRIMORDIAL_LIVE_TRIAL', None)
    results = []
    log = []
    marker = C / 'marker'

    def restore(kind):
        rec = res / kind / 'SOURCE.json'
        if rec.is_symlink() or rec.is_file():
            rec.unlink()
        elif rec.is_dir():
            shutil.rmtree(rec)
        rec.write_bytes(originals[kind])
        for extra in ('escape-link', 'escape-dir', 'escape-dir2'):
            p = res / kind / extra
            if p.is_symlink():
                p.unlink()

    def run(name, kind, payload, expectation):
        rec = res / kind / 'SOURCE.json'
        if isinstance(payload, tuple):
            if payload[0] == 'symlink':
                (res / kind / payload[1]).symlink_to(payload[2])
                rec.write_bytes(payload[3](kind))
            elif payload[0] == 'record-symlink':
                rec.unlink(); rec.symlink_to(payload[1])
            elif payload[0] == 'record-dir':
                rec.unlink(); rec.mkdir()
        else:
            rec.write_bytes(payload(kind))
        bundle = C / ('bundle-' + kind + '-' + name)
        marker.write_bytes(b'')
        t0 = time.time()
        time.sleep(0.02)
        proc = subprocess.run([py, '-m', 'primordial', 'notices', '--output', str(bundle), '--json'], cwd=str(C), env=env, capture_output=True, timeout=300)
        elapsed = time.time() - t0
        restore(kind)
        out = proc.stdout.decode('utf-8', 'replace')
        err = proc.stderr.decode('utf-8', 'replace')
        lines = [l for l in out.splitlines() if l.strip()]
        parsed = None
        try:
            parsed = json.loads(lines[0]) if len(lines) == 1 else None
        except ValueError:
            parsed = None
        traceback_ = bool(err) or parsed is None
        code = message = None
        status = None
        if parsed is not None:
            status = parsed.get('status')
            if status == 'error':
                code = parsed['diagnostic'].get('code'); message = parsed['diagnostic'].get('message', '')
        registered = code in REGISTRY if code else None
        # files written outside the bundle: anything under scratch newer than the marker, except the bundle, the restored record, the marker
        outside = []
        mtime = marker.stat().st_mtime
        for root_, dirs, files in os.walk(scratch):
            if Path(root_) == bundle or str(Path(root_)).startswith(str(bundle) + os.sep):
                dirs[:] = []; continue
            for f in files:
                p = Path(root_) / f
                try:
                    st = p.lstat()
                except OSError:
                    continue
                if st.st_mtime >= mtime and p != marker and p.name != 'SOURCE.json' and not p.name.startswith('bundle-'):
                    outside.append(str(p))
        victims_ok = all(hashlib.sha256(p.read_bytes()).hexdigest() == h for p, h in victim_snapshot.items())
        hosts_ok = True
        bundle_entries = len(list(bundle.iterdir())) if bundle.is_dir() else None
        summary_json_ok = None
        if bundle.is_dir() and (bundle / 'third-party-notices.json').is_file():
            try:
                json.loads((bundle / 'third-party-notices.json').read_text()); summary_json_ok = True
            except (ValueError, RecursionError):
                summary_json_ok = False
        if expectation is None:
            matched = (not traceback_) and (status == 'error' and registered or status in ('complete', 'incomplete'))
        elif expectation.startswith('refused:'):
            matched = status == 'error' and code == 'E_PACKAGE_INPUT' and expectation[8:] in (message or '')
        else:
            matched = status == expectation[7:]
        verdict = 'PASS' if (matched and not traceback_ and not outside and victims_ok and registered is not False) else 'FAIL'
        row = {'case': name, 'kind': kind, 'exit': proc.returncode, 'stdout_lines': len(lines), 'stderr_bytes': len(proc.stderr),
               'status': status, 'code': code, 'message': message, 'registered': registered, 'traceback': traceback_,
               'written_outside': outside, 'victims_unchanged': victims_ok, 'bundle_entries': bundle_entries,
               'summary_json_valid': summary_json_ok, 'expected': expectation, 'matched': matched, 'verdict': verdict, 'seconds': round(elapsed, 2)}
        results.append(row)
        line = '[%s/%s] %s exit %d stdout-lines %d stderr %dB status=%s code=%s msg=%s outside=%s victims_ok=%s bundle=%s summary_json=%s expected=%s %s' % (
            kind, name, verdict, proc.returncode, len(lines), len(proc.stderr), status, code, (message or '')[:140].replace('\n', ' '), outside, victims_ok, bundle_entries, summary_json_ok, expectation,
            ('STDERR: ' + err.strip().splitlines()[-1][:200]) if err else '')
        log.append(line); print(line, flush=True)

    header = 'cli_malformed_r3 interpreter %s (%s; decoder %s) copy %s' % (py, ver, probe, C)
    print(header); log.append(header)
    for name, kinds, payload, expectation in cases:
        for kind in kinds:
            run(name, CRATE if kind == 'crate' else STD, payload, expectation)
    for k in (CRATE, STD):
        same = (res / k / 'SOURCE.json').read_bytes() == originals[k]
        line = 'restored %s identical: %s' % (k, same); print(line); log.append(line)
    totals = {'runs': len(results), 'pass': sum(r['verdict'] == 'PASS' for r in results), 'fail': sum(r['verdict'] == 'FAIL' for r in results),
              'tracebacks': [r['kind'] + '/' + r['case'] for r in results if r['traceback']],
              'written_outside_any': [r['kind'] + '/' + r['case'] for r in results if r['written_outside']],
              'victims_changed': [r['kind'] + '/' + r['case'] for r in results if not r['victims_unchanged']],
              'unregistered_codes': sorted({r['code'] for r in results if r['registered'] is False}),
              'mismatched_expectation': [r['kind'] + '/' + r['case'] for r in results if not r['matched']],
              'refused': sum(r['status'] == 'error' for r in results), 'complete': sum(r['status'] == 'complete' for r in results), 'incomplete': sum(r['status'] == 'incomplete' for r in results)}
    print(json.dumps(totals, indent=1)); log.append(json.dumps(totals, indent=1))
    (C / 'results.json').write_text(json.dumps({'interpreter': py, 'version': ver, 'decoder': probe, 'totals': totals, 'results': results}, indent=1))
    (C / 'log.txt').write_text('\n'.join(log) + '\n')
    return 0 if totals['fail'] == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
