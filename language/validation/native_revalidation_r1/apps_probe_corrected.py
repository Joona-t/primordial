"""Second pass after two validator fixture errors in apps_probe.py (retained): the count job payload carried
a CR/LF which the worker rejects by design, and the inventory 'neg'/'zero' requests used a stale expected version
after the reserve-everything step. Fresh stores; same validator goldens otherwise."""
import sys; sys.path.insert(0, __import__('os').path.expanduser('~/Documents/primordial/language/validation/native_revalidation_r1'))
from common import *
def req(expected, tag, *v): return {'key': 'warehouse', 'expected': expected, 'request': union('inventory::Request', tag, *v)}
def snap(stock, version, op): return union('Outcome<inventory::Snapshot>', 'Ok', rec('inventory::Snapshot', key='warehouse', stock=stock, version=version, operation=op))
for first, second in (('native', 'reference'), ('reference', 'native')):
    db = TMP/f'inventory2-{first}-first.sqlite'
    check(f'inventory2/{first}-first/add/pause', app_run('inventory', req(0, 'Add', 7), first, db=db, rid='add').get('status'), 'paused')
    check(f'inventory2/{first}-first/add/resume', val(app_run('inventory', req(0, 'Add', 7), second, db=db, rid='add')), snap(7, 1, 'add'))
    for rid, inp, reason in (('neg', req(1, 'Reserve', -4), 'quantity must be positive'), ('zero', req(1, 'Add', 0), 'quantity must be positive'),
                             ('negadd', req(1, 'Add', -1), 'quantity must be positive'), ('toomuch', req(1, 'Reserve', 8), 'insufficient stock'),
                             ('badid', dict(req(1, 'Read'), key=''), 'invalid request identity or version'), ('negver', req(-1, 'Read'), 'invalid request identity or version')):
        check(f'inventory2/{first}-first/{rid}', val(app_run('inventory', inp, first if rid in ('neg', 'negadd', 'badid') else second, db=db, rid=rid)), union('Outcome<inventory::Snapshot>', 'Err', reason))
    check(f'inventory2/{first}-first/state_unchanged', rows(db, 'select value,version from g_state'), [('7', 1)])
    check(f'inventory2/{first}-first/read', val(app_run('inventory', req(1, 'Read'), first, db=db, rid='read')), snap(7, 1, 'read'))
def job(id, op, payload, expected): return {'queue': 'jobs', 'id': id, 'operation': op, 'payload': payload, 'expected': expected}
for first, second in (('native', 'reference'), ('reference', 'native')):
    db = TMP/f'worker2-{first}-first.sqlite'
    jobs = [job('s🜂', 'sum', '-0,5,-12,9223372036854775807,-9223372036854775807', 0), job('c', 'count', ' über\tx\x0b🜂 \x0c y ', 1), job('bad', 'sum', '1,2 ,3', 2), job('ovf', 'sum', '9223372036854775807,1', 3)]
    wants = [('s🜂', 'complete', 's🜂:-7'), ('c', 'complete', 'c:4'), ('bad', 'rejected', 'error:Invalid I64 text'), ('ovf', 'rejected', 'error:integer overflow')]
    for k, j in enumerate(jobs):
        check(f'worker2/{first}-first/enqueue{k}', val(app_run('worker', j, first if k % 2 == 0 else second, 'enqueue', db=db, rid=f'enq{k}')), union('Outcome<I64>', 'Ok', k))
    check(f'worker2/{first}-first/version_after_enqueue', val(app_run('worker', {'queue': 'jobs'}, second, 'version', db=db, rid='v1')), 4)
    check(f'worker2/{first}-first/over_capacity', val(app_run('worker', job('fifth', 'sum', '1', 4), first, 'enqueue', db=db, rid='full')), 'E_BACKPRESSURE')
    check(f'worker2/{first}-first/duplicate_same_evidence', val(app_run('worker', dict(jobs[0], expected=4), second, 'enqueue', db=db, rid='dup')), union('Outcome<I64>', 'Ok', 0))
    check(f'worker2/{first}-first/conflicting_evidence', val(app_run('worker', dict(jobs[0], payload='1', expected=4), first, 'enqueue', db=db, rid='conflict')), 'E_MESSAGE_CONFLICT')
    check(f'worker2/{first}-first/stale_enqueue_version', val(app_run('worker', job('late', 'sum', '1', 0), second, 'enqueue', db=db, rid='stale')), 'E_VERSION_CONFLICT')
    outbox = []
    for k, (jid, status, text) in enumerate(wants):
        work = {'queue': 'jobs', 'expected': 4 + k}; rid = f'work{k}'
        a, b = (first, second) if k % 2 == 0 else (second, first)
        check(f'worker2/{first}-first/{rid}/receive_pause', app_run('worker', work, a, db=db, rid=rid).get('status'), 'paused')
        check(f'worker2/{first}-first/{rid}/publish_pause', app_run('worker', work, b, db=db, rid=rid).get('status'), 'paused')
        r = val(app_run('worker', work, a, db=db, rid=rid))
        got = (r.get('tag'), r['values'][0]['fields']['job'], r['values'][0]['fields']['status']) if isinstance(r, dict) and r.get('tag') == 'Ok' else r
        check(f'worker2/{first}-first/{rid}/receipt', got, ('Ok', jid, status))
        check(f'worker2/{first}-first/{rid}/replay_other_engine', val(app_run('worker', work, b, db=db, rid=rid)), r)
        check(f'worker2/{first}-first/{rid}/replay_same_engine', val(app_run('worker', work, a, db=db, rid=rid)), r)
        outbox.append((text,))
        check(f'worker2/{first}-first/{rid}/outbox_exact', rows(db, 'select text from g_outbox order by rowid'), outbox)
    check(f'worker2/{first}-first/consumed_flags', rows(db, 'select consumed from g_messages order by rowid'), [(1,), (1,), (1,), (1,)])
    check(f'worker2/{first}-first/receive_events_once_each', rows(db, "select count(*) from g_events where op='mailbox_receive'"), [(4,)])
    check(f'worker2/{first}-first/outbox_count', rows(db, 'select count(*) from g_outbox'), [(4,)])
    check(f'worker2/{first}-first/empty_after_drain', val(app_run('worker', {'queue': 'jobs', 'expected': 8}, first, db=db, rid='drain')), union('Outcome<worker::WorkReceipt>', 'Err', 'E_MAILBOX_EMPTY'))
    check(f'worker2/{first}-first/stale_receive_version', val(app_run('worker', {'queue': 'jobs', 'expected': 1}, second, db=db, rid='stale2')), 'E_VERSION_CONFLICT')
    check(f'worker2/{first}-first/final_version', val(app_run('worker', {'queue': 'jobs'}, first, 'version', db=db, rid='v2')), 8)
save('apps-checks-corrected')
