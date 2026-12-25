"""Measure (a) max expression nesting the reference frontend accepts, (b) Python frames per language frame,
(c) whether a raised recursion limit lets 256-deep recursion with deep bodies complete without a host crash."""
import sys, json, resource
sys.path.insert(0, '~/Documents/primordial/language')
from primordial.general import check_source, evaluate
from primordial.frontend import Diagnostic
out={'python':sys.version.split()[0],'recursionlimit':sys.getrecursionlimit()}
def src(body,prefix=''):return f'module main; {prefix} task main(n: I64) -> I64 effects [] {{ return {body}; }}'
# (a) nesting accepted by parse+check at default limit
def accepts(d,shape):
    e = '('*d+'n'+')'*d if shape=='paren' else '1+('*d+'n'+')'*d
    try: check_source(src(e)); return True
    except Diagnostic as x: return x.code=='X'
lo,hi=1,20000
for shape in ('paren','plus'):
    lo,hi=1,20000
    assert accepts(lo,shape) and not accepts(hi,shape)
    while hi-lo>1:
        mid=(lo+hi)//2
        if accepts(mid,shape):lo=mid
        else:hi=mid
    out[f'max_nesting_{shape}']=lo
# (b) frames per language frame: depth reached under default limit for a plain recursion, then slope with raised limit
rec=src('count(n)',prefix='fn count(n: I64) -> I64 { return if n == 0 { return 0; } else { return 1 + count(n - 1); }; }')
prog=check_source(rec)
def ok(n,limit):
    old=sys.getrecursionlimit();sys.setrecursionlimit(limit)
    try:
        try: evaluate(prog,inputs={'n':n},budget=10**8); return 'ok'
        except Diagnostic as x: return x.message
        except RecursionError: return 'RecursionError-escaped'
    finally: sys.setrecursionlimit(old)
def maxn(limit):
    lo,hi=0,100000
    while hi-lo>1:
        mid=(lo+hi)//2
        if ok(mid,limit)=='ok':lo=mid
        else:hi=mid
    return lo,ok(hi,limit)
out['plain_default']=maxn(1000)
out['plain_2000']=maxn(2000)
out['plain_3000']=maxn(3000)
# (c) deep body: nested 1+(...) of depth D inside the recursive function, 256-deep recursion, raised limit
for D in (50,200,400):
    body='fn count(n: I64) -> I64 { return if n == 0 { return 0; } else { return '+'1+('*D+'count(n - 1)'+')'*D+' - '+str(D-1)+'; }; }'
    p=check_source(src('count(n)',prefix=body))
    old=sys.getrecursionlimit()
    needed=10**6
    sys.setrecursionlimit(needed)
    try:
        r={}
        for n in (255,256):
            try: r[n]=evaluate(p,inputs={'n':n},budget=10**9)
            except Diagnostic as x: r[n]=x.code+': '+x.message
        out[f'deep_body_{D}']=r
    finally: sys.setrecursionlimit(old)
out['maxrss_mb']=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**20,1)
print(json.dumps(out,indent=1))
