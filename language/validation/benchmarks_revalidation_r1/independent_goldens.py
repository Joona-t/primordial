"""Validator's independent golden recomputation (bench_scrutiny_r1).

Reads run-1's input files (fixed bytes, whose SHA-256 is compared with the
report) and recomputes expected results with a deliberately different
implementation from benchmarks/goldens.py: ctypes-free explicit i64 range
checks via Python ints, a regex tokenizer, and artifact ids through json.dumps
directly. Compares with reports/benchmarks_r1/run-1/goldens.json.
"""
import hashlib, json, re, sys
from pathlib import Path
LANG = Path(__file__).resolve().parents[2]
RUN1 = LANG / 'reports' / 'benchmarks_r1' / 'run-1'
MIN, MAX = -(1 << 63), (1 << 63) - 1
TOK = re.compile(r'[^ \t\n\r\x0b\x0c]+')

def i64(v):
    if v < MIN or v > MAX:
        raise OverflowError
    return v

def ints(d):
    acc = 0
    try:
        for v in d['values']:
            acc = i64(acc + v)
    except OverflowError:
        return {'status': 'error', 'code': 'E_OVERFLOW'}
    return {'status': 'complete', 'value': acc}

def trunc_rem(a, b):
    q = abs(a) // abs(b)
    r = abs(a) - q * abs(b)
    return -r if a < 0 else r

def lists(d):
    try:
        kept = [i64(i64(v * 2) - 1) for v in d['values'] if trunc_rem(v, 3) != 0]
        acc = 0
        for v in kept:
            acc = i64(acc + v)
    except OverflowError:
        return {'status': 'error', 'code': 'E_OVERFLOW'}
    return {'status': 'complete', 'value': {'kept': len(kept), 'total': acc}}

def text(d):
    s = dict(records=0, tokens=0, scalars=0, matches=0, first_match='', longest=0)
    for rid, t in zip(d['ids'], d['texts']):
        toks = TOK.findall(t)
        s['records'] += 1; s['tokens'] += len(toks); s['scalars'] += len(t)
        if d['query'] in toks:
            s['matches'] += 1
            if not s['first_match']:
                s['first_match'] = rid
        s['longest'] = max(s['longest'], len(toks))
    return {'status': 'complete', 'value': s}

def aid(txt, sources):
    body = json.dumps({'sources': sources, 'text': txt}, sort_keys=True, separators=(',', ':'), ensure_ascii=True)
    return 'sha256:' + hashlib.sha256(body.encode()).hexdigest()

def durable(d):
    out, outbox, arts = [], [], set()
    for e in d['events']:
        src = aid(e, []); pre = e[:240]; ch = aid(pre, [src])
        arts |= {src, ch}; out.append(ch); outbox.append(pre)
    return {'status': 'complete', 'value': out,
            'store': {'artifacts': len(arts), 'events': 5 * len(d['events']), 'intents': len(d['events']), 'outbox_texts': outbox}}

FN = {'ints': ints, 'lists': lists, 'text': text, 'durable': durable}
goldens = json.load(open(RUN1 / 'goldens.json'))
report = json.load(open(RUN1 / 'report.json'))
by_id = {c['id']: c for c in report['cases']}
ok = True
for g in goldens:
    raw = (RUN1 / 'inputs' / (g['id'] + '.json')).read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    mine = FN[g['family']](json.loads(raw))
    same = (mine == g['golden'])
    sha_ok = (sha == g['input_sha256'] == by_id[g['id']]['input_sha256'])
    ok &= same and sha_ok
    print('%-22s golden %s  input-sha %s' % (g['id'], 'EQUAL' if same else 'DIFFERS', 'ok' if sha_ok else 'MISMATCH'))
    if not same:
        print('   mine:', json.dumps(mine)[:300]); print('   theirs:', json.dumps(g['golden'])[:300])
print('ALL EQUAL' if ok else 'DIFFERENCES FOUND')
sys.exit(0 if ok else 1)
