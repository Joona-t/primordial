"""Validator: durable-family adversarial probes for both candidates (bench_scrutiny_r1).
 (a) capability file missing model.call -> refusal before store mutation?   (a2) --max-calls budget
 (b) SIGKILL mid-run -> store integrity, pending intents, then resume on the same store -> final facts vs golden
 (c) tampered artifact body -> closure validation must refuse on replay and on a fresh run id
 (d) store composition comparison (bytes per table) for fresh n100 stores
Usage: probe_durable_adversarial.py [a] [b] [c] [d]
"""
import json, os, signal, sqlite3, subprocess, time, hashlib, sys
from pathlib import Path
P = '/private/tmp/benchmarks_revalidation_r1/scratch/bin/checkout/durable'; R = '/private/tmp/benchmarks_revalidation_r1/scratch/baseline-target/release/bench-durable'
RUN1 = Path('~/Documents/primordial/language/reports/benchmarks_r1/run-1')
CAPS = '~/Documents/primordial/language/benchmarks/workloads/capabilities.json'
D = Path('/private/tmp/benchmarks_revalidation_r1/probes/durable'); D.mkdir(parents=True, exist_ok=True)
goldens = {c['id']: c for c in json.load(open(RUN1 / 'goldens.json'))}
SECTIONS = set(sys.argv[1:]) or {'a', 'b', 'c', 'd'}


def cmd(who, inp, store, caps=CAPS, max_calls=None, size=None, run_id='bench'):
    c = [P if who == 'primordial' else R, '--json', '--timing', '--input-file', str(inp)]
    if who == 'primordial':
        c += ['--fuel', '1000000000000']
    c += ['--store', str(store), '--run-id', run_id, '--capabilities', caps, '--max-calls', str(max_calls if max_calls is not None else size + 1)]
    return c


def run(c, timeout=90):
    d = subprocess.run(c, capture_output=True, text=True, timeout=timeout)
    try:
        o = json.loads(d.stdout.strip().splitlines()[-1])
    except Exception:
        o = {'status': 'unparseable', 'raw': (d.stdout + d.stderr)[:200]}
    o['_stderr_lines'] = len(d.stderr.splitlines()); o['_timing'] = d.stderr.strip()[:90]
    return o, d.returncode


def facts(store):
    if not os.path.exists(store):
        return 'no store file'
    hot = os.path.exists(store + '-journal')
    try:
        db = sqlite3.connect('file:%s?mode=ro' % store, uri=True)
        tables = [r[0] for r in db.execute("select name from sqlite_master where type='table' order by name")]
    except sqlite3.OperationalError:
        db = sqlite3.connect(store)  # a hot rollback journal is rolled back by the first writer-capable opener
        tables = [r[0] for r in db.execute("select name from sqlite_master where type='table' order by name")]
    try:
        f = {'hot_journal_on_open': hot, 'integrity': db.execute('pragma integrity_check').fetchone()[0], 'tables': len(tables)}
        for t in ('artifacts', 'g_events', 'g_intents', 'g_outbox', 'g_provider_receipts', 'g_runs'):
            if t in tables:
                f[t] = db.execute('select count(*) from %s' % t).fetchone()[0]
        if 'g_intents' in tables and 'g_events' in tables:
            f['intents_without_receipt'] = db.execute("select count(*) from g_intents i where not exists (select 1 from g_events e where e.run=i.run and e.address=i.address)").fetchone()[0]
        if 'artifacts' in tables:
            f['artifact_hash_mismatches'] = sum(1 for aid, body in db.execute('select id, body from artifacts') if 'sha256:' + hashlib.sha256(body.encode()).hexdigest() != aid)
        f['bytes'] = os.path.getsize(store)
    finally:
        db.close()
    return f


def golden_facts(store, cid):
    g = goldens[cid]['golden']
    db = sqlite3.connect('file:%s?mode=ro' % store, uri=True)
    obs = {'artifacts': db.execute('select count(*) from artifacts').fetchone()[0], 'events': db.execute('select count(*) from g_events').fetchone()[0],
           'intents': db.execute('select count(*) from g_intents').fetchone()[0], 'outbox_texts': [r[0] for r in db.execute('select text from g_outbox order by rowid')]}
    arts = [r[0] for r in db.execute('select artifact from g_outbox order by rowid')]
    db.close()
    return {'facts_equal_golden': obs == g['store'], 'outbox_artifacts_equal_golden_ids': arts == g['value']}


def fresh(path):
    for ext in ('', '-journal', '-wal', '-shm'):
        Path(str(path) + ext).unlink(missing_ok=True)


if 'a' in SECTIONS:
    print('### (a) capabilities without model.call (n10)')
    caps2 = D / 'caps-no-model.json'
    caps2.write_text(json.dumps({'grants': {'store.read': ['default'], 'store.write': ['default'], 'outbox.write': ['default']}}))
    for who in ('primordial', 'rust'):
        st = D / ('a-%s.sqlite' % who); fresh(st)
        o, rc = run(cmd(who, RUN1 / 'inputs' / 'durable-n10.json', st, caps=str(caps2), size=10))
        print(who, o.get('status'), (o.get('diagnostic') or {}).get('code'), 'exit', rc, 'stderr lines', o.get('_stderr_lines'), 'store:', facts(str(st)))
    print('### (a2) --max-calls 5 for 10 events')
    for who in ('primordial', 'rust'):
        st = D / ('a2-%s.sqlite' % who); fresh(st)
        o, rc = run(cmd(who, RUN1 / 'inputs' / 'durable-n10.json', st, max_calls=5, size=10))
        print(who, o.get('status'), (o.get('diagnostic') or {}).get('code'), 'exit', rc, 'stderr lines', o.get('_stderr_lines'), 'store:', facts(str(st)))

if 'b' in SECTIONS:
    print('### (b) SIGKILL mid-run on n1000, then integrity + resume on the same store')
    for who, delay in (('rust', 0.6), ('primordial', 3.0)):
        st = D / ('b-%s.sqlite' % who); fresh(st)
        c = cmd(who, RUN1 / 'inputs' / 'durable-n1000.json', st, size=1000)
        p = subprocess.Popen(c, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(delay); p.send_signal(signal.SIGKILL); p.wait()
        print(who, 'killed after %.1fs; exit' % delay, p.returncode, 'journal files:', [e for e in ('-journal', '-wal', '-shm') if os.path.exists(str(st) + e)])
        f1 = facts(str(st)); print('   after kill:', f1)
        t0 = time.time(); o, rc = run(c, timeout=120); dt = time.time() - t0
        f2 = facts(str(st))
        print('   resume: status=%s code=%s exit=%d %.1fs stderr=%r; after resume:' % (o.get('status'), (o.get('diagnostic') or {}).get('code'), rc, dt, o.get('_timing')), f2)
        if o.get('status') == 'complete':
            print('   final:', golden_facts(str(st), 'durable-n1000'))

if 'c' in SECTIONS:
    print('### (c) tamper one artifact body, then rerun (replay must validate the closure)')
    for who in ('primordial', 'rust'):
        st = D / ('c-%s.sqlite' % who); fresh(st)
        o, rc = run(cmd(who, RUN1 / 'inputs' / 'durable-n10.json', st, size=10)); assert o.get('status') == 'complete', o
        db = sqlite3.connect(str(st)); row = db.execute("select id, body from artifacts order by rowid limit 1").fetchone()
        db.execute("update artifacts set body=? where id=?", (row[1].replace('"text":"', '"text":"X', 1), row[0])); db.commit(); db.close()
        o2, rc2 = run(cmd(who, RUN1 / 'inputs' / 'durable-n10.json', st, size=10))
        print(who, 'same run-id on tampered store:', o2.get('status'), (o2.get('diagnostic') or {}).get('code'), 'exit', rc2)
        o3, rc3 = run(cmd(who, RUN1 / 'inputs' / 'durable-n10.json', st, size=10, run_id='bench2'))
        print(who, 'fresh run-id on tampered store:', o3.get('status'), (o3.get('diagnostic') or {}).get('code'), 'exit', rc3)

if 'd' in SECTIONS:
    print('### (d) store composition of fresh n100 runs (dbstat bytes per table)')
    for who in ('primordial', 'rust'):
        st = D / ('d-%s.sqlite' % who); fresh(st)
        o, rc = run(cmd(who, RUN1 / 'inputs' / 'durable-n100.json', st, size=100))
        db = sqlite3.connect('file:%s?mode=ro' % st, uri=True)
        try:
            comp = {r[0]: r[1] for r in db.execute("select name, sum(pgsize) from dbstat group by name order by name")}
        except sqlite3.Error as e:
            comp = 'dbstat unavailable: %s' % e
        tables = [r[0] for r in db.execute("select name from sqlite_master where type='table' order by name")]
        cols = {t: [r[1] for r in db.execute('pragma table_info(%s)' % t)] for t in ('artifacts', 'g_events', 'g_intents', 'g_outbox', 'g_runs')}
        uv = db.execute('pragma user_version').fetchone()[0]
        ident_len = db.execute('select length(identity) from g_runs').fetchone()[0]
        intent_len = db.execute('select min(length(identity)), max(length(identity)) from g_intents').fetchone()
        db.close()
        print(who, 'status', o.get('status'), 'bytes', os.path.getsize(st), 'user_version', uv, 'g_runs.identity len', ident_len, 'g_intents.identity len min/max', intent_len)
        print('   tables:', tables)
        print('   per-table bytes:', comp)
        print('   columns:', cols)
        print('   ', golden_facts(str(st), 'durable-n100'))
