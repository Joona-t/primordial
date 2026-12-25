"""Independent probes of `primordial trace` (VAL-F-TRACE) over stores this lane built itself.
Every expectation is computed here from SQL rows / source bytes, not copied from the receipt.
Usage: python probe_trace.py <stores-dir> <results-dir>
Writes <results-dir>/probe-results.json (one record per check: name, verdict, detail) and raw CLI outputs."""
import hashlib, json, os, shutil, sqlite3, subprocess, sys, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]  # repository root; LANG = REPO / 'language'
PY = os.path.expanduser('~/.local/bin/python3.11')
STORES = Path(sys.argv[1]); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
APPS = LANG / 'apps'
checks = []
def record(name, ok, detail=''):
    checks.append({'name': name, 'verdict': 'PASS' if ok else 'FAIL', 'detail': str(detail)[:1500]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  :: ' + str(detail)[:400]))

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def tilde(s): return s.replace(str(Path.home()), '~')

def cli(*args, save=None, cwd=None, timeout=120):
    env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
    env['PYTHONPATH'] = str(LANG); env['PRIMORDIAL_CARGO_TARGET_DIR'] = '/private/tmp/primordial-native-readiness/target'
    t0 = time.time()
    p = subprocess.run([PY, '-m', 'primordial', *map(str, args)], cwd=cwd or str(REPO), env=env, capture_output=True, text=True, timeout=timeout)
    dt = time.time() - t0
    if save:
        (OUT / (save + '.out.txt')).write_text(tilde(f"$ primordial {' '.join(map(str, args))}\nexit={p.returncode} seconds={dt:.2f}\n--- stdout ---\n{p.stdout}\n--- stderr ---\n{p.stderr}"))
    return p

def trace(store, run, *extra, save=None, expect=0):
    p = cli('trace', '--store', store, '--run-id', run, *extra, '--json', save=save)
    if p.returncode != expect: record(f'exit code for {save or run}', False, f'exit={p.returncode} stdout={p.stdout[:300]} stderr={p.stderr[:300]}')
    try: return json.loads(p.stdout)
    except ValueError: return {'_raw': p.stdout, '_stderr': p.stderr, '_exit': p.returncode}

def rows(store, sql, *a):
    db = sqlite3.connect(f'file:{Path(store).resolve()}?mode=ro', uri=True)
    try: return db.execute(sql, a).fetchall()
    finally: db.close()

apps, unc, legacy = STORES / 'apps.sqlite', STORES / 'uncertain.sqlite', STORES / 'legacy.sqlite'
before = {p: sha(p) for p in (apps, unc, legacy)}
listing_before = sorted(os.listdir(STORES))
stat_before = {p: (os.stat(p).st_mtime_ns, os.stat(p).st_size) for p in before}

# ------------------------------------------------------------------ 1. status per scenario (expectations from SQL)
def expected_status(store, run):
    res = rows(store, 'select result from g_runs where id=?', run)[0][0]
    ev = [r[0] for r in rows(store, 'select op from g_events where run=? order by rowid', run)]
    done = {r[0] for r in rows(store, 'select address from g_events where run=?', run)}
    pend = [r[0] for r in rows(store, 'select address from g_intents where run=?', run) if r[0] not in done]
    if res is not None:
        r = json.loads(res); outcome = 'value'
        if isinstance(r, dict) and str(r.get('$type', '')).startswith('Outcome<'): outcome = 'ok' if r['tag'] == 'Ok' else 'error'
        return 'complete', outcome, ev, pend
    if pend: return 'uncertain', None, ev, pend
    if ev and ev[-1] == 'checkpoint': return 'paused', None, ev, pend
    return 'error', None, ev, pend

scenarios = {apps: ['add-1', 'reserve-1', 'err-1', 'bad-1', 'pause-1', 'read-1', 'enqueue-1', 'worker-1', 'enqueue-2', 'worker-2'], unc: ['lost', 'ok', 'ok2']}
traces = {}
for store, runs in scenarios.items():
    for run in runs:
        t = trace(store, run, save=f'trace-{store.stem}-{run}'); traces[(store, run)] = t
        st, oc, ev, pend = expected_status(store, run)
        got_ops = [c['op'] for c in t['calls'] if c['state'] == 'complete']
        record(f'status {store.stem}/{run} = {st}/{oc}', (t.get('status'), t.get('outcome')) == (st, oc), f"got {t.get('status')}/{t.get('outcome')} reason={t.get('status_reason')}")
        record(f'journaled ops {store.stem}/{run} equal g_events order', got_ops == ev, f'{got_ops} vs {ev}')
        addr_sql = [r[0] for r in rows(store, 'select address from g_events where run=? order by rowid', run)]
        record(f'addresses {store.stem}/{run} equal g_events', [c['address'] for c in t['calls'] if c['state'] == 'complete'] == addr_sql)
        record(f'uncertain list {store.stem}/{run}', t['uncertain'] == pend, f"{t['uncertain']} vs {pend}")
        record(f'mode ro and file hash reported {store.stem}/{run}', t['store']['mode'] == 'ro' and t['store']['file_sha256'] == before[store])
        text = cli('trace', '--store', store, '--run-id', run, save=f'trace-{store.stem}-{run}-text')
        record(f'text rendering {store.stem}/{run} exit 0 and shows status', text.returncode == 0 and f'status: {st}' in text.stdout, text.stdout[:200])

# specific independently computed values
t = traces[(apps, 'add-1')]; snap = t['run']['result']['values'][0]['fields']
record('add-1 result Snapshot stock=12 version=1 (independently predicted)', snap['stock'] == {'kind': 'i64', 'value': 12} and snap['version'] == {'kind': 'i64', 'value': 1}, snap)
t = traces[(apps, 'read-1')]; snap = t['run']['result']['values'][0]['fields']
record('read-1 result stock=10 version=3 after paused pause-1 committed (predicted)', snap['stock']['value'] == 10 and snap['version']['value'] == 3, snap)
record('err-1 Err reason shown as program diagnostic', traces[(apps, 'err-1')]['run']['result']['values'] == [{'kind': 'reason', 'text': 'insufficient stock'}])
record('worker-2 Err reason E_MAILBOX_EMPTY', traces[(apps, 'worker-2')]['run']['result']['values'] == [{'kind': 'reason', 'text': 'E_MAILBOX_EMPTY'}])
record('bad-1 zero calls, no result, reason says no diagnostic in journal', traces[(apps, 'bad-1')]['calls'] == [] and traces[(apps, 'bad-1')]['run']['result'] is None and 'records no diagnostic' in traces[(apps, 'bad-1')]['status_reason'])
record('enqueue-2 (E_VERSION_CONFLICT after remember) is error with one call', traces[(apps, 'enqueue-2')]['status'] == 'error' and [c['op'] for c in traces[(apps, 'enqueue-2')]['calls']] == ['remember'])
lost = traces[(unc, 'lost')]
marked = [c for c in lost['calls'] if c['state'] == 'UNCERTAIN']
record('lost: exactly one UNCERTAIN derive with adapter scrutiny-adapter-v1, null result', len(marked) == 1 and marked[0]['op'] == 'derive' and marked[0]['intent'].get('adapter') == 'scrutiny-adapter-v1' and marked[0]['result'] is None, marked)
record('lost: no provider receipts listed', lost['provider_receipts'] == [])

# ------------------------------------------------------------------ 2. read-only
after = {p: sha(p) for p in before}
record('store hashes unchanged after all traces', after == before, {tilde(str(k)): v for k, v in after.items()})
record('store mtime/size unchanged', {p: (os.stat(p).st_mtime_ns, os.stat(p).st_size) for p in before} == stat_before)
record('no file created in stores dir (no -journal/-wal/-shm)', sorted(os.listdir(STORES)) == listing_before, os.listdir(STORES))
missing = STORES / 'does-not-exist.sqlite'
m = trace(missing, 'x', save='trace-missing-store', expect=1)
record('nonexistent store -> E_HOST_IO exit 1, not created', m.get('diagnostic', {}).get('code') == 'E_HOST_IO' and not missing.exists(), m)
m2 = trace(STORES / 'no-such-dir' / 'x.sqlite', 'x', save='trace-missing-dir', expect=1)
record('store in nonexistent directory -> E_HOST_IO, dir not created', m2.get('diagnostic', {}).get('code') == 'E_HOST_IO' and not (STORES / 'no-such-dir').exists(), m2)
for store in (apps, unc, legacy):
    r = trace(store, "nope' OR 1=1 --", save=f'trace-{store.stem}-unknown-run', expect=1)
    record(f'unknown/injected run id on {store.stem} -> E_RUN_MISSING', r.get('diagnostic', {}).get('code') == 'E_RUN_MISSING', r)
# read-only file and read-only directory
ro_dir = STORES.parent / 'ro-dir'; shutil.rmtree(ro_dir, ignore_errors=True); ro_dir.mkdir()
ro_store = ro_dir / 'apps.sqlite'; shutil.copyfile(apps, ro_store); os.chmod(ro_store, 0o444); os.chmod(ro_dir, 0o555)
t = trace(ro_store, 'worker-1', save='trace-readonly-fs')
record('trace works on 0444 store in 0555 directory', t.get('status') == 'complete' and sorted(os.listdir(ro_dir)) == ['apps.sqlite'], t.get('diagnostic') or os.listdir(ro_dir))
os.chmod(ro_dir, 0o755)
# WAL-mode copy
wal = STORES.parent / 'wal' ; shutil.rmtree(wal, ignore_errors=True); wal.mkdir(); wal_store = wal / 'apps.sqlite'; shutil.copyfile(apps, wal_store)
db = sqlite3.connect(str(wal_store)); db.execute('PRAGMA journal_mode=WAL'); db.execute('create table if not exists _scrutiny(x)'); db.execute('insert into _scrutiny values (1)'); db.commit(); db.close()
wal_before = sha(wal_store); wal_list = sorted(os.listdir(wal))
t = trace(wal_store, 'add-1', save='trace-wal-store')
record('WAL-mode store traced (status complete)', t.get('status') == 'complete', t.get('diagnostic') or t.get('_raw'))
record('WAL-mode store bytes unchanged; -wal/-shm set unchanged', sha(wal_store) == wal_before and sorted(os.listdir(wal)) == wal_list, (os.listdir(wal), wal_list))
os.chmod(wal, 0o555); t = trace(wal_store, 'add-1', save='trace-wal-store-ro-dir'); os.chmod(wal, 0o755)
record('WAL-mode store in read-only directory: clean outcome (status or Diagnostic, no traceback)', t.get('status') in {'complete', 'error'} or 'diagnostic' in t, t)
# locked by another process: EXCLUSIVE lock held while trace runs (timeout=10 in trace)
holder = subprocess.Popen([PY, '-c', f"import sqlite3,time; db=sqlite3.connect({str(apps)!r}, isolation_level=None); db.execute('BEGIN EXCLUSIVE'); time.sleep(14)"])
time.sleep(0.8); t0 = time.time(); p = cli('trace', '--store', apps, '--run-id', 'add-1', '--json', save='trace-locked-exclusive'); dt = time.time() - t0; holder.wait()
clean = p.returncode == 1 and 'Traceback' not in p.stderr
try: code = json.loads(p.stdout).get('diagnostic', {}).get('code')
except ValueError: code = None
record('store held EXCLUSIVE by another process: trace fails cleanly (no traceback) after wait', clean, f'exit={p.returncode} code={code} seconds={dt:.1f} stderr={p.stderr[:300]}')
record('store held EXCLUSIVE: diagnostic code is a Diagnostic (E_HOST_IO wrapping sqlite error)', code == 'E_HOST_IO', code)
record('store hash unchanged after lock probe', sha(apps) == before[apps])
# RESERVED lock (a writer mid-transaction) should still allow a read
holder = subprocess.Popen([PY, '-c', f"import sqlite3,time; db=sqlite3.connect({str(apps)!r}, isolation_level=None); db.execute('BEGIN IMMEDIATE'); time.sleep(6)"])
time.sleep(0.8); t = trace(apps, 'add-1', save='trace-locked-reserved'); holder.wait()
record('store with a writer holding RESERVED lock: trace still reads', t.get('status') == 'complete', t.get('diagnostic') or t.get('_raw'))
# interruption: kill trace mid-run many times
for i in range(20):
    env = dict(os.environ, PYTHONPATH=str(LANG)); pr = subprocess.Popen([PY, '-m', 'primordial', 'trace', '--store', str(apps), '--run-id', 'worker-1', '--json'], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.02 * (i % 7)); pr.kill(); pr.wait()
record('20 SIGKILL interruptions of trace: store hash and listing unchanged', sha(apps) == before[apps] and sorted(os.listdir(STORES)) == listing_before)
# concurrency: 8 traces at once on the same store
procs = [subprocess.Popen([PY, '-m', 'primordial', 'trace', '--store', str(unc), '--run-id', 'lost', '--json'], env=dict(os.environ, PYTHONPATH=str(LANG)), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(8)]
outs = [pr.communicate() for pr in procs]
record('8 concurrent traces all exit 0 with identical output', all(pr.returncode == 0 for pr in procs) and len({o[0] for o in outs}) == 1, [pr.returncode for pr in procs])
# uncertain intent untouched and retry still refuses
intents_before = rows(unc, "select address, identity from g_intents where run='lost'")
retry = subprocess.run([PY, '-c', """
import sys; sys.path.insert(0, %r)
from primordial.general import check_source
from primordial.general_runtime import execute_general, runtime_intrinsics, Capabilities
from primordial.frontend import Diagnostic
from primordial.providers import OfflineProvider
class A(OfflineProvider): identity='scrutiny-adapter-v1'
SRC='module main; task main(x: Text) -> Text effects [store.write,store.read,model.call] { let a=remember(x); let b=derive(a); return artifact_text(b); }'
p=check_source(SRC, intrinsics=runtime_intrinsics())
try:
    execute_general(p, {'x':'LOST-INPUT-TEXT alpha'}, %r, 'lost', Capabilities.unrestricted_names(['store.write','store.read','model.call']), adapter=A()); print('NO-DIAGNOSTIC')
except Diagnostic as e: print(e.code)
""" % (str(LANG), str(unc))], capture_output=True, text=True)
record('after tracing, a retry of the uncertain run still refuses E_EFFECT_UNCERTAIN and intent rows unchanged', retry.stdout.strip() == 'E_EFFECT_UNCERTAIN' and rows(unc, "select address, identity from g_intents where run='lost'") == intents_before, retry.stdout + retry.stderr[-300:])
before[unc] = sha(unc)  # the retry attempt may legitimately touch the file; re-baseline

# ------------------------------------------------------------------ 3. one-run scoping / leakage
all_art = {r[0] for r in rows(apps, 'select id from artifacts')}
def refs_of(store, run):
    found = set()
    import re
    REF = re.compile(r'sha256:[0-9a-f]{64}')
    for (res,) in rows(store, 'select result from g_events where run=?', run): found |= set(REF.findall(res))
    for (res,) in rows(store, 'select result from g_runs where id=?', run):
        if res: found |= set(REF.findall(res))
    for (a,) in rows(store, 'select artifact from g_outbox where run=?', run): found.add(a)
    for (s,) in rows(store, 'select source from g_children where run=?', run): found.add(s)
    for (ident,) in rows(store, 'select identity from g_intents where run=?', run):
        done = {r[0] for r in rows(store, 'select address from g_events where run=?', run)}
    return found
for store, runs in scenarios.items():
    for run in runs:
        t = traces[(store, run)]; dumped = json.dumps(t)
        exp = refs_of(store, run)
        # an unreceipted intent's source is also listed by design
        done = {r[0] for r in rows(store, 'select address from g_events where run=?', run)}
        for addr, ident in rows(store, 'select address, identity from g_intents where run=?', run):
            if addr not in done: exp.add(json.loads(ident)['source'])
        got = {a['id'] for a in t['artifacts']}
        record(f'artifact set {store.stem}/{run} equals ids this run references', got == exp, f'got={sorted(got)} exp={sorted(exp)}')
        others = {r[0] for r in rows(store, 'select id from artifacts')} - exp
        record(f'no other run artifact id in {store.stem}/{run}', not any(o in dumped for o in others))
        other_addr = {r[0] for r in rows(store, 'select address from g_events where run<>?', run)} - {r[0] for r in rows(store, 'select address from g_events where run=?', run)}
        # addresses are shared across runs of the same program, so test only run ids of other runs
        other_runs = {r[0] for r in rows(store, 'select id from g_runs where id<>?', run)}
        record(f'no other run id in {store.stem}/{run}', not any(('"' + o + '"') in dumped for o in other_runs), [o for o in other_runs if ('"' + o + '"') in dumped])
        record(f'g_state/g_mailboxes/g_messages not mentioned in {store.stem}/{run}', not any(k in dumped for k in ('g_state', 'g_mailboxes', 'g_messages')))
t = traces[(apps, 'worker-1')]
record('shared state value "warehouse" absent from worker-1 trace', 'warehouse' not in json.dumps(t))
record('mailbox message payload hash absent from worker-1 trace', '415709b669519c8a921ae8cae7a8a873387780b96b59f9da38f0666aa31e' not in json.dumps(t))
record('ok derived artifact absent from lost trace; ok2 text absent from ok trace', json.dumps(traces[(unc, 'ok')]).count('5af8652c') >= 1 and '5af8652c' not in json.dumps(lost) and 'gamma' not in json.dumps(traces[(unc, 'ok')]))

# ------------------------------------------------------------------ 4. bodies hidden by default
hidden = json.dumps(traces[(apps, 'worker-1')])
record('worker-1 default: envelope text, outbox text, input values absent', all(s not in hidden for s in ('3,-1,7', 'sum-1:9', '"jobs"', 'sum-1\\n')) and 'value' not in traces[(apps, 'worker-1')]['run']['identity']['inputs'], hidden[:200])
record('worker-1 default: artifacts have bytes+integrity ok and no text; outbox has bytes and no text', all(a['integrity'] == 'ok' and 'bytes' in a and 'text' not in a for a in traces[(apps, 'worker-1')]['artifacts']) and 'text' not in traces[(apps, 'worker-1')]['outbox'][0] and traces[(apps, 'worker-1')]['outbox'][0]['bytes'] == 7)
record('add-1 default: Snapshot.key Text summarized (no "warehouse")', 'warehouse' not in json.dumps(traces[(apps, 'add-1')]))
record('lost default: input text "LOST-INPUT-TEXT" absent (intent body embeds program.inputs)', 'LOST-INPUT-TEXT' not in json.dumps(lost))
record('ok default: artifact text / result text absent', 'OK-INPUT-TEXT' not in json.dumps(traces[(unc, 'ok')]) and 'DERIVED<' not in json.dumps(traces[(unc, 'ok')]))
shown = trace(apps, 'worker-1', '--show-bodies', save='trace-apps-worker-1-show-bodies')
record('worker-1 --show-bodies: texts and inputs present', {a['text'] for a in shown['artifacts']} == {'sum-1\nsum\n3,-1,7', 'sum-1:9'} and shown['outbox'][0]['text'] == 'sum-1:9' and shown['run']['identity']['inputs']['value'] == {'expected': 1, 'queue': 'jobs'})
shown_lost = trace(unc, 'lost', '--show-bodies', save='trace-unc-lost-show-bodies')
record('lost --show-bodies: input value shown', shown_lost['run']['identity']['inputs'].get('value') == {'x': 'LOST-INPUT-TEXT alpha'})
# text rendering hides too
textout = cli('trace', '--store', apps, '--run-id', 'worker-1', save='trace-apps-worker-1-text2').stdout
record('worker-1 text rendering hides bodies', all(s not in textout for s in ('3,-1,7', 'sum-1:9', 'jobs')))
# text summaries and hashes are consistent with the actual body
art = [a for a in traces[(apps, 'worker-1')]['artifacts'] if a['id'].endswith('ec397')][0]
record('artifact summary bytes/text_sha256 match actual body "sum-1:9"', art['bytes'] == 7 and art['text_sha256'] == hashlib.sha256(b'sum-1:9').hexdigest(), art)

# ------------------------------------------------------------------ 5. receipts redacted
ok = traces[(unc, 'ok')]; dumped = json.dumps(ok)
rc = ok['provider_receipts'][0]
record('ok default: argv and env values redacted', 'ARGV-SECRET-7731' not in dumped and 'ENV-SECRET-4410' not in dumped and '/Users/scrutiny-home' not in dumped and set(rc['redacted_fields']) >= {'argv', 'env'}, rc)
record('ok default: nested headers.Authorization redacted (case-insensitive key)', 'HDR-SECRET-5583' not in dumped, rc)
leaks = [s for s in ('URL-SECRET-9021', 'COOKIE-SECRET-6617', 'HYPHEN-SECRET-1188', 'BEARER-SECRET-2299') if s in dumped]
record('ok default: receipt fields outside the key set (url query token, Cookie, api-key, bearer) also hidden', not leaks, f'leaked values: {leaks}; redacted_fields={rc["redacted_fields"]}')
record('ok default: usage kept and receipt sha256 equals sha256 of canonical stored body', rc['body'].get('usage') == {'tokens': 11} and rc['sha256'] == hashlib.sha256(rows(unc, "select body from g_provider_receipts where run='ok'")[0][0].encode()).hexdigest(), rc)
full = trace(unc, 'ok', '--show-receipts', save='trace-unc-ok-show-receipts')
record('ok --show-receipts: argv/env present and sha256 identical', full['provider_receipts'][0]['body']['argv'][2] == 'ARGV-SECRET-7731' and full['provider_receipts'][0]['sha256'] == rc['sha256'])
record('--show-receipts does not reveal bodies/inputs', 'OK-INPUT-TEXT' not in json.dumps(full) and 'value' not in full['run']['identity']['inputs'])
record('--show-bodies does not reveal receipt secrets', 'ARGV-SECRET-7731' not in json.dumps(trace(unc, 'ok', '--show-bodies', save='trace-unc-ok-show-bodies')))

# ------------------------------------------------------------------ 6. source mapping (independent line/column from offsets)
srcs = {'inventory': (APPS / 'inventory.prm').read_text(), 'worker': (APPS / 'worker.prm').read_text()}
def pos(src, off):
    b = src[:off]; return b.count('\n') + 1, off - (b.rfind('\n') + 1) + 1
def expected_site(addr):
    frames = []
    for f in addr.split('/')[1:]:
        if f == 'child': continue
        m, off, n = f.rsplit(':', 2); l, c = pos(srcs[m], int(off)); frames.append((m, l, c))
    return frames
for run, src in (('worker-1', 'worker.prm'), ('add-1', 'inventory.prm'), ('err-1', 'inventory.prm'), ('pause-1', 'inventory.prm'), ('enqueue-1', 'worker.prm')):
    t = trace(apps, run, '--source', APPS / src, '--root', APPS, save=f'trace-apps-{run}-source')
    record(f'{run} --source {src}: matched', t['source'].get('status') == 'matched', t['source'])
    okall = True; detail = []
    for c in t['calls']:
        exp = expected_site(c['address']); got = c.get('source')
        if not got: okall = False; detail.append((c['address'], 'no source')); continue
        g = [(f['module'], f['line'], f['column']) for f in got['stack']] + [(got['module'], got['line'], got['column'])]
        src_text = srcs[got['module']]; line = src_text.split('\n')[got['line'] - 1]
        starts = line[got['column'] - 1:].startswith(c['op'])
        if g != exp or not starts: okall = False; detail.append((c['address'], g, exp, line[got['column'] - 1:got['column'] + 15]))
    record(f'{run}: every call line:column and stack equal independent offset computation and column starts the op name', okall, detail)
t = trace(apps, 'add-1', '--source', APPS / 'inventory.prm', '--root', APPS)
sp = [c for c in t['calls'] if c['op'] == 'state_put'][0]['source']
record('add-1 state_put mapped to inventory:32:17 called from inventory:50:30', (sp['line'], sp['column'], sp['stack'][0]['line'], sp['stack'][0]['column']) == (32, 17, 50, 30), sp)
# refusals
mis = trace(apps, 'worker-1', '--source', APPS / 'inventory.prm', '--root', APPS, save='trace-source-wrong-program')
record('wrong program source -> mismatch and no call carries source', mis['source'].get('status') == 'mismatch' and all('source' not in c for c in mis['calls']), mis['source'])
ed = STORES.parent / 'edited'; shutil.rmtree(ed, ignore_errors=True); ed.mkdir(); shutil.copyfile(APPS / 'apputil.prm', ed / 'apputil.prm')
variants = {'trailing-comment': srcs['worker'] + '\n# scrutiny\n', 'one-space-added': srcs['worker'].replace('let output = remember(text);', 'let output =  remember(text);', 1),
            'renamed-string': srcs['worker'].replace('"complete"', '"completed"', 1), 'crlf': srcs['worker'].replace('\n', '\r\n')}
for name, text in variants.items():
    (ed / 'worker.prm').write_text(text)
    r = trace(apps, 'worker-1', '--source', ed / 'worker.prm', save=f'trace-source-edited-{name}')
    record(f'edited source ({name}) -> mismatch, no mapping', r['source'].get('status') == 'mismatch' and all('source' not in c for c in r['calls']), r.get('source') or r.get('diagnostic'))
(ed / 'worker.prm').write_text(srcs['worker']); (ed / 'apputil.prm').write_text((APPS / 'apputil.prm').read_text() + '\n# dependency edited\n')
r = trace(apps, 'worker-1', '--source', ed / 'worker.prm', save='trace-source-edited-dependency')
record('edited imported dependency (apputil) -> mismatch', r['source'].get('status') == 'mismatch', r.get('source'))
shutil.copyfile(APPS / 'apputil.prm', ed / 'apputil.prm')
r = trace(apps, 'worker-1', '--source', ed / 'worker.prm', save='trace-source-identical-copy-elsewhere')
record('byte-identical copy in another directory -> matched (identity is content, not path)', r['source'].get('status') == 'matched', r.get('source'))
r = trace(apps, 'worker-1', '--source', ed / 'absent.prm', save='trace-source-absent', expect=1)
record('absent --source -> diagnostic exit 1 (E_IMPORT per loader)', r.get('diagnostic', {}).get('code') == 'E_IMPORT', r)
r = trace(apps, 'worker-1', '--source', legacy, save='trace-source-binary-file', expect=1)
record('binary file as --source -> clean diagnostic, exit 1', 'diagnostic' in r, r)
r = trace(apps, 'worker-1', '--source', LANG / 'examples' / 'remembrance.prm', save='trace-source-legacy-program-on-general')
record('v0.1 workflow source against general run -> clean outcome (mismatch or diagnostic)', r.get('source', {}).get('status') == 'mismatch' or 'diagnostic' in r, r.get('source') or r.get('diagnostic'))
record('source mapping traces left stores unchanged', {p: sha(p) for p in before} == before)

# ------------------------------------------------------------------ 7. legacy fixture
lg = trace(legacy, 'remembrance', save='trace-legacy')
insp = json.loads((LANG / 'tests/fixtures/stores/seed-5e709ec-remembrance-paused.inspect.json').read_text())
record('legacy: schema 1 / primordial-core-1 / paused', (lg['store']['schema'], lg['store']['format'], lg['status']) == (1, 'primordial-core-1', 'paused'), (lg['store'], lg['status']))
steps_sql = rows(legacy, "select step, result from steps where run='remembrance' order by step")
record('legacy: call indexes equal steps table', [c['index'] for c in lg['calls']] == [s[0] for s in steps_sql], [c['index'] for c in lg['calls']])
record('legacy: result types from receipts', [c['result_type'] for c in lg['calls']] == [json.loads(s[1]).get('type') for s in steps_sql])
eff = dict(rows(legacy, "select step, state from effects where run='remembrance'"))
record('legacy: effect states shown where recorded', all(c.get('effect') == eff[c['index']] for c in lg['calls'] if c['index'] in eff) and eff, eff)
record('legacy default: remembrance text hidden, artifacts integrity ok', 'The Forge records' not in json.dumps(lg) and all(a['integrity'] == 'ok' and 'text' not in a for a in lg['artifacts']) and len(lg['artifacts']) == 2, lg['artifacts'])
lgs = trace(legacy, 'remembrance', '--show-bodies', save='trace-legacy-show-bodies')
record('legacy --show-bodies: artifact text visible', any('The Forge records' in a.get('text', '') for a in lgs['artifacts']))
lgm = trace(legacy, 'remembrance', '--source', LANG / 'examples' / 'remembrance.prm', save='trace-legacy-source')
rem = (LANG / 'examples' / 'remembrance.prm').read_text().split('\n')
exp_lines = [i + 1 for i, l in enumerate(rem) if l.strip().startswith(('let evidence', 'let report', 'let handle', 'checkpoint;'))][:4]
record('legacy --source matched, 8 steps, ops remember/derive/compact/checkpoint on lines computed from the source', lgm['source'].get('status') == 'matched' and lgm['source'].get('total_steps') == 8 and [c.get('op') for c in lgm['calls']] == ['remember', 'derive', 'compact', 'checkpoint'] and [c['source']['line'] for c in lgm['calls']] == exp_lines, (lgm['source'], [c.get('op') for c in lgm['calls']], [c.get('source') for c in lgm['calls']], exp_lines))
for name, p in (('legacy-5e709ec.prm', LANG / 'tests/fixtures/legacy-5e709ec.prm'), ('worker.prm (general)', APPS / 'worker.prm')):
    w = trace(legacy, 'remembrance', '--source', p, save=f'trace-legacy-wrong-{name.split()[0]}')
    record(f'legacy wrong source {name} -> mismatch, no mapping', w['source'].get('status') == 'mismatch' and all('source' not in c for c in w['calls']), w.get('source'))
ed2 = ed / 'remembrance.prm'; ed2.write_text('\n'.join(rem).replace('A summary keeps', 'A summary keeps '))
w = trace(legacy, 'remembrance', '--source', ed2, save='trace-legacy-edited-source')
record('legacy edited source (one space in the remembered string) -> mismatch', w['source'].get('status') == 'mismatch', w.get('source'))
record('legacy copy byte-identical to tracked fixture after all traces', sha(legacy) == sha(LANG / 'tests/fixtures/stores/seed-5e709ec-remembrance-paused.sqlite'))

# ------------------------------------------------------------------ 8. tampered copies
tp = STORES.parent / 'tampered'; shutil.rmtree(tp, ignore_errors=True); tp.mkdir()
def tampered(name, sql_list, store=apps):
    p = tp / f'{name}.sqlite'; shutil.copyfile(store, p); db = sqlite3.connect(str(p))
    for s in sql_list: db.execute(s)
    db.commit(); db.close(); return p
p = tampered('artifact-body', ["update artifacts set body='{\"sources\":[],\"text\":\"sum-1:8\"}' where id='sha256:a9e572433ddcff026eb963b3b87ca5501f9874f4d6c51922eda868bc262ec397'"])
h = sha(p); t = trace(p, 'worker-1', save='trace-tampered-artifact-body')
record('tampered artifact body -> integrity hash-mismatch, store untouched', any(a['integrity'] == 'hash-mismatch' for a in t['artifacts']) and sha(p) == h, [a['integrity'] for a in t.get('artifacts', [])])
p = tampered('artifact-missing', ["delete from artifacts where id='sha256:748b0a9ea56dd9119a8dc63794383d2488c5186142728f5b67f0c9c6a6dabc54'"])
t = trace(p, 'worker-1', save='trace-tampered-artifact-missing')
record('deleted artifact -> integrity missing', any(a['integrity'] == 'missing' for a in t['artifacts']), [a['integrity'] for a in t.get('artifacts', [])])
p = tampered('event-json', ["update g_events set result='{not json' where run='worker-1' and op='artifact_text'"])
t = trace(p, 'worker-1', save='trace-tampered-event-json', expect=1)
record('malformed event JSON -> E_JOURNAL', t.get('diagnostic', {}).get('code') == 'E_JOURNAL', t)
p = tampered('identity-json', ["update g_runs set identity='[' where id='worker-1'"])
t = trace(p, 'worker-1', save='trace-tampered-identity-json', expect=1)
record('malformed identity JSON -> E_JOURNAL', t.get('diagnostic', {}).get('code') == 'E_JOURNAL', t)
p = tampered('user-version-7', ['PRAGMA user_version=7'])
t = trace(p, 'worker-1', save='trace-tampered-user-version', expect=1)
record('user_version 7 -> E_STORE_SCHEMA', t.get('diagnostic', {}).get('code') == 'E_STORE_SCHEMA', t)
p = tampered('table-dropped', ['drop table g_outbox'])
r = cli('trace', '--store', p, '--run-id', 'worker-1', '--json', save='trace-tampered-table-dropped')
record('schema-2 store with a table dropped -> clean diagnostic exit 1, no traceback', r.returncode == 1 and 'Traceback' not in r.stderr and '"diagnostic"' in r.stdout, r.stdout[:200] + r.stderr[-200:])
empty = tp / 'empty.sqlite'; empty.write_bytes(b''); r = cli('trace', '--store', empty, '--run-id', 'x', '--json', save='trace-empty-file')
record('empty file -> clean diagnostic exit 1', r.returncode == 1 and 'Traceback' not in r.stderr and '"diagnostic"' in r.stdout and empty.stat().st_size == 0, r.stdout[:200] + r.stderr[-200:])
junk = tp / 'junk.sqlite'; junk.write_bytes(b'not a database at all' * 100); jh = sha(junk); r = cli('trace', '--store', junk, '--run-id', 'x', '--json', save='trace-junk-file')
record('non-sqlite file -> clean diagnostic exit 1, bytes unchanged', r.returncode == 1 and 'Traceback' not in r.stderr and '"diagnostic"' in r.stdout and sha(junk) == jh, r.stdout[:200] + r.stderr[-200:])
odd = tp / 'odd name #1 ?q=1.sqlite'; shutil.copyfile(apps, odd); oh = sha(odd); t = trace(odd, 'add-1', save='trace-odd-path')
record('store path with spaces, # and ? -> traced via URI without creating a stray file', t.get('status') == 'complete' and sha(odd) == oh and sorted(os.listdir(tp)).count('odd name #1 ?q=1.sqlite') == 1 and not any(n.startswith('odd name #1') and n != 'odd name #1 ?q=1.sqlite' for n in os.listdir(tp)), (t.get('diagnostic') or t.get('_raw') or t.get('status'), os.listdir(tp)))
p = tampered('intent-only-complete', ["insert into g_intents values ('add-1','entry:inventory::main/inventory:9999:0','{\"kind\":\"foreign\",\"operation\":\"http_get\",\"endpoint\":{\"url\":\"https://x.invalid/?k=ENDPOINT-SECRET\"},\"input_hash\":\"abc\",\"idempotency_key\":\"k\",\"source\":\"sha256:0000000000000000000000000000000000000000000000000000000000000000\"}')"])
t = trace(p, 'add-1', save='trace-tampered-complete-with-unreceipted-intent')
record('complete run with an unreceipted intent: status complete, intent listed UNCERTAIN', t.get('status') == 'complete' and t.get('uncertain') == ['entry:inventory::main/inventory:9999:0'], (t.get('status'), t.get('uncertain')))
record('unreceipted foreign intent: endpoint descriptor is printed by default (observation of what the default view exposes)', 'ENDPOINT-SECRET' not in json.dumps(t), 'endpoint descriptor content appears in default output' if 'ENDPOINT-SECRET' in json.dumps(t) else 'hidden')
# legacy tamper: pending effect without step -> uncertain
p = tampered('legacy-uncertain', ["insert into effects values ('remembrance', 4, 'pending')"], store=legacy)
t = trace(p, 'remembrance', save='trace-legacy-tampered-pending')
record('legacy pending effect without step -> uncertain with UNCERTAIN step 4', t.get('status') == 'uncertain' and t.get('uncertain') == [4], (t.get('status'), t.get('uncertain')))
p = tampered('legacy-version-3', ['PRAGMA user_version=3'], store=legacy)
t = trace(p, 'remembrance', save='trace-legacy-tampered-version', expect=1)
record('legacy store with user_version 3 -> E_STORE_SCHEMA', t.get('diagnostic', {}).get('code') == 'E_STORE_SCHEMA', t)

# ------------------------------------------------------------------ 9. cross-check against inspect (another reader)
ins = cli('inspect', '--store', apps, '--run-id', 'worker-1', '--json', save='inspect-apps-worker-1')
try:
    ij = json.loads(ins.stdout); ins_addrs = [e['address'] for e in ij.get('events', [])] if isinstance(ij.get('events'), list) else None
except ValueError: ij, ins_addrs = None, None
record('inspect and trace agree on worker-1 event addresses', ins_addrs == [c['address'] for c in traces[(apps, 'worker-1')]['calls']], (ins_addrs, list(ij)[:10] if ij else ins.stdout[:200]))
record('final: all store hashes unchanged', {p: sha(p) for p in before} == before)
record('final: stores dir listing unchanged', sorted(os.listdir(STORES)) == listing_before)

(OUT / 'probe-results.json').write_text(json.dumps({'checks': checks, 'store_hashes': {tilde(str(k)): v for k, v in before.items()}}, indent=1))
print(f"\n{sum(c['verdict']=='PASS' for c in checks)} PASS, {sum(c['verdict']=='FAIL' for c in checks)} FAIL of {len(checks)}")
