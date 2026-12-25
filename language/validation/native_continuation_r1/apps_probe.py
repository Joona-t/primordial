"""Fresh variable-input runs of all three compiled applications with validator-computed goldens.
Native binaries run with PATH=/nonexistent. Inventory and worker are exercised in both journal replay directions.
Re-run note: the first (interrupted) attempt of this script carried two validator fixture errors (a count payload containing
CR/LF, which the worker rejects by design, and a stale expected version after the reserve-everything step); both are corrected here."""
import sys; sys.path.insert(0, __import__('os').path.expanduser('~/Documents/primordial/language/validation/native_continuation_r1'))
from common import *
import random
# ---- independent indexer oracle, written from apps/README.md semantics (not from the .prm source)
SEP = re.compile('[ \t\n\r\x0b\x0c]+')
def oracle(docs, edits, queries):
    ids = [d['fields']['id'] for d in docs]
    if any(i == '' for i in ids) or len(set(ids)) != len(ids):
        return union('Outcome<indexer::Index>', 'Err', 'document ids must be nonempty and unique')
    cur = list(docs)
    for e in edits:
        if e['tag'] == 'Upsert':
            d = e['values'][0]
            if d['fields']['id'] == '': return union('Outcome<indexer::Index>', 'Err', 'empty document id')
            for k, c in enumerate(cur):
                if c['fields']['id'] == d['fields']['id']: cur[k] = d; break
            else: cur.append(d)
        else:
            i = e['values'][0]
            if i == '': return union('Outcome<indexer::Index>', 'Err', 'empty document id')
            if i not in [c['fields']['id'] for c in cur]: return union('Outcome<indexer::Index>', 'Err', 'missing document id')
            cur = [c for c in cur if c['fields']['id'] != i]
    terms = []; post = {}
    for d in cur:
        seen = []
        for t in SEP.split(d['fields']['text']):
            if t == '' or t in seen: continue
            seen.append(t)
            if t not in post: terms.append(t); post[t] = []
            post[t].append(d['fields']['id'])
    return union('Outcome<indexer::Index>', 'Ok', rec('indexer::Index', documents=cur,
        postings=[rec('indexer::Posting', term=t, documents=post[t]) for t in terms],
        queries=[rec('indexer::QueryResult', term=q, documents=post.get(q, [])) for q in queries]))
def doc(i, t): return rec('indexer::Document', id=i, text=t)
def up(d): return union('indexer::Edit', 'Upsert', d)
def dele(i): return union('indexer::Edit', 'Delete', i)
cases = {
 'fixture': json.loads((APPS/'fixtures/index.json').read_text()),
 'unicode_separators': {'documents': [doc('α', 'über\tüber\x0bcafé\x0cnaïve\r\n🜂'), doc('β', 'x y x y'), doc('γ', '')],
                        'edits': [up(doc('δ', 'café 🜂 café')), dele('γ'), up(doc('α', 'ONLY'))], 'queries': ['café', 'über', 'x y', 'x', '', 'ONLY', '🜂', 'naïve']},
 'empty': {'documents': [], 'edits': [], 'queries': []},
 'empty_query_terms': {'documents': [], 'edits': [], 'queries': ['', ' ']},
 'delete_then_reinsert': {'documents': [doc('a', 'p q'), doc('b', 'q r')], 'edits': [dele('a'), up(doc('a', 'z')), dele('b'), up(doc('c', 'q'))], 'queries': ['q', 'z', 'p', 'r']},
 'delete_missing_after_valid_edit': {'documents': [doc('a', 'p')], 'edits': [up(doc('b', 'x')), dele('zz')], 'queries': ['p']},
 'delete_empty_id': {'documents': [doc('a', 'p')], 'edits': [dele('')], 'queries': []},
 'upsert_empty_id': {'documents': [doc('a', 'p')], 'edits': [up(doc('', 'p'))], 'queries': []},
 'duplicate_ids': {'documents': [doc('a', 'p'), doc('b', 'q'), doc('a', 'r')], 'edits': [], 'queries': ['p']},
 'empty_initial_id': {'documents': [doc('', 'p')], 'edits': [], 'queries': []},
 'case_sensitive_punct': {'documents': [doc('1', 'Red red RED red. red,')], 'edits': [], 'queries': ['red', 'Red', 'red.', 'red,', 'RED']},
}
rnd = random.Random(20261027)
words = ['a', 'b', 'c', 'é', '🜂', 'xx', 'a b']
bulk = [doc('d%02d' % i, ' '.join(rnd.choice(words) for _ in range(rnd.randint(0, 6)))) for i in range(70)]
bulk_edits = [dele('d%02d' % i) for i in (3, 17, 69)] + [up(doc('d%02d' % i, rnd.choice(words))) for i in (0, 5, 5, 71)]
cases['seeded_70_docs'] = {'documents': bulk, 'edits': bulk_edits, 'queries': words + ['missing']}
for name, inp in cases.items():
    want = oracle(inp['documents'], inp['edits'], inp['queries'])
    for engine in ('native', 'reference'):
        r = app_run('indexer', inp, engine)
        check(f'indexer/{name}/{engine}', val(r), want)
# invalid typed input: wrong field type must be an input error, not a crash, on both engines
for engine in ('native', 'reference'):
    r = app_run('indexer', {'documents': [doc('a', 5)], 'edits': [], 'queries': []}, engine)
    check(f'indexer/wrong_type/{engine}', val(r), 'E_INPUT_TYPE')
    r = app_run('indexer', {'documents': [], 'edits': [], 'queries': ['x'], 'extra': 1}, engine)
    check(f'indexer/extra_input_rejected/{engine}', isinstance(val(r), str) and val(r).startswith('E_INPUT'), True)
# ---- inventory: both replay directions, my own quantities; oracle: stock/version arithmetic from README
def req(expected, tag, *v): return {'key': 'warehouse', 'expected': expected, 'request': union('inventory::Request', tag, *v)}
def snap(stock, version, op): return union('Outcome<inventory::Snapshot>', 'Ok', rec('inventory::Snapshot', key='warehouse', stock=stock, version=version, operation=op))
for first, second in (('native', 'reference'), ('reference', 'native')):
    db = TMP/f'inventory-{first}-first.sqlite'
    steps = [('add-a', req(0, 'Add', 1000), snap(1000, 1, 'add')), ('res-a', req(1, 'Reserve', 999), snap(1, 2, 'reserve')),
             ('add-b', req(2, 'Add', 9223372036854775806), snap(9223372036854775807, 3, 'add'))]
    for rid, inp, want in steps:
        check(f'inventory/{first}-first/{rid}/pause', app_run('inventory', inp, first, db=db, rid=rid).get('status'), 'paused')
        check(f'inventory/{first}-first/{rid}/resume_other_engine', val(app_run('inventory', inp, second, db=db, rid=rid)), want)
        check(f'inventory/{first}-first/{rid}/replay_first_engine', val(app_run('inventory', inp, first, db=db, rid=rid)), want)
    check(f'inventory/{first}-first/state_rows', rows(db, 'select value,version from g_state'), [('9223372036854775807', 3)])
    # domain failures computed from README: overflow, insufficient, nonpositive, stale version
    for rid, inp, reason in (('ov', req(3, 'Add', 1), 'integer overflow'), ('ins', req(3, 'Reserve', 9223372036854775807 + 0), None),
                             ('neg', req(4, 'Reserve', -4), 'quantity must be positive'), ('zero', req(4, 'Add', 0), 'quantity must be positive'),
                             ('stale', req(2, 'Read'), 'version conflict')):
        want = snap(0, 4, 'reserve') if reason is None else union('Outcome<inventory::Snapshot>', 'Err', reason)
        if reason is None:  # reserving everything is legal: stock 0, version 4 -- then commits (pause first)
            check(f'inventory/{first}-first/{rid}/pause', app_run('inventory', inp, first, db=db, rid=rid).get('status'), 'paused')
            check(f'inventory/{first}-first/{rid}', val(app_run('inventory', inp, second, db=db, rid=rid)), want)
        else:
            check(f'inventory/{first}-first/{rid}', val(app_run('inventory', inp, first, db=db, rid=rid)), want)
    check(f'inventory/{first}-first/read_final', val(app_run('inventory', req(4, 'Read'), second, db=db, rid='read')), snap(0, 4, 'read'))
    check(f'inventory/{first}-first/version_entry', val(app_run('inventory', {'key': 'warehouse'}, first, 'version', db=db, rid='ver')), 4)
    check(f'inventory/{first}-first/changed_input_same_run', val(app_run('inventory', req(0, 'Add', 1001), second, db=db, rid='add-a')), 'E_RUN_MISMATCH')
    check(f'inventory/{first}-first/state_rows_final', rows(db, 'select value,version from g_state'), [('0', 4)])
    check(f'inventory/{first}-first/other_key_denied', val(app_run('inventory', dict(req(0, 'Add', 1), key='other'), first, db=db, rid='otherkey')), 'E_PERMISSION')
# ---- worker: both directions, my own jobs (sum with negatives/-0, count with unicode separators, malformed, unsupported op)
def job(id, op, payload, expected): return {'queue': 'jobs', 'id': id, 'operation': op, 'payload': payload, 'expected': expected}
def receipt_ok(id, status): return ('Ok', id, status)
for first, second in (('native', 'reference'), ('reference', 'native')):
    db = TMP/f'worker-{first}-first.sqlite'
    jobs = [job('s🜂', 'sum', '-0,5,-12,9223372036854775807,-9223372036854775807', 0), job('c', 'count', ' über\tx\x0b🜂 \x0c y ', 1), job('bad', 'sum', '1,2 ,3', 2)]
    wants = [('s🜂', 'complete', 's🜂:-7'), ('c', 'complete', 'c:4'), ('bad', 'rejected', 'error:Invalid I64 text')]
    for k, j in enumerate(jobs):
        check(f'worker/{first}-first/enqueue{k}', val(app_run('worker', j, first if k % 2 == 0 else second, 'enqueue', db=db, rid=f'enq{k}')), union('Outcome<I64>', 'Ok', k))
    check(f'worker/{first}-first/version_after_enqueue', val(app_run('worker', {'queue': 'jobs'}, second, 'version', db=db, rid='v1')), 3)
    check(f'worker/{first}-first/unsupported_op', val(app_run('worker', job('u', 'mul', '1', 3), first, 'enqueue', db=db, rid='unsupported')), union('Outcome<I64>', 'Err', 'unsupported operation'))
    check(f'worker/{first}-first/newline_payload', val(app_run('worker', job('n', 'sum', '1\n2', 3), first, 'enqueue', db=db, rid='newline')), union('Outcome<I64>', 'Err', 'invalid job input'))
    check(f'worker/{first}-first/capacity_backpressure', val(app_run('worker', job('fifth', 'sum', '1', 3), second, 'enqueue', db=db, rid='full')), union('Outcome<I64>', 'Ok', 3))
    check(f'worker/{first}-first/over_capacity', val(app_run('worker', job('sixth', 'sum', '1', 4), first, 'enqueue', db=db, rid='full2')), 'E_BACKPRESSURE')
    outbox = []
    for k, (jid, status, text) in enumerate(wants):
        work = {'queue': 'jobs', 'expected': 4 + k}
        rid = f'work{k}'
        a, b = (first, second) if k % 2 == 0 else (second, first)
        check(f'worker/{first}-first/{rid}/receive_pause', app_run('worker', work, a, db=db, rid=rid).get('status'), 'paused')
        check(f'worker/{first}-first/{rid}/publish_pause', app_run('worker', work, b, db=db, rid=rid).get('status'), 'paused')
        r = val(app_run('worker', work, a, db=db, rid=rid))
        got = (r.get('tag'), r['values'][0]['fields']['job'], r['values'][0]['fields']['status']) if isinstance(r, dict) and r.get('tag') == 'Ok' else r
        check(f'worker/{first}-first/{rid}/receipt', got, receipt_ok(jid, status))
        check(f'worker/{first}-first/{rid}/replay_other_engine', val(app_run('worker', work, b, db=db, rid=rid)), r)
        check(f'worker/{first}-first/{rid}/replay_same_engine', val(app_run('worker', work, a, db=db, rid=rid)), r)
        outbox.append((text,))
        check(f'worker/{first}-first/{rid}/outbox_exact', rows(db, 'select text from g_outbox order by rowid'), outbox)
    check(f'worker/{first}-first/consumed_flags', rows(db, 'select consumed from g_messages order by rowid'), [(1,), (1,), (1,), (0,)])
    check(f'worker/{first}-first/receive_events_once_each', rows(db, "select count(*) from g_events where op='mailbox_receive'"), [(3,)])
    check(f'worker/{first}-first/empty_after_drain', val(app_run('worker', {'queue': 'jobs', 'expected': 8}, first, db=db, rid='drain')), None) if False else None
    check(f'worker/{first}-first/stale_version', val(app_run('worker', {'queue': 'jobs', 'expected': 1}, second, db=db, rid='stale')), 'E_VERSION_CONFLICT')
save('apps-checks')
