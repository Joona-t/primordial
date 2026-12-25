"""Minimal host recursion limit for count(n) to complete, for body nesting D and recursion n: slope per language frame and per nesting level."""
import sys, json
sys.path.insert(0, '~/Documents/primordial/language')
from primordial.general import check_source, evaluate
from primordial.frontend import Diagnostic
def prog(D):
    inner='1 + count(n - 1)' if D==0 else '1+('*D+'count(n - 1)'+')'*D+' - '+str(D-1)
    return check_source(f'module main; fn count(n: I64) -> I64 {{ return if n == 0 {{ return 0; }} else {{ return {inner}; }}; }} task main(n: I64) -> I64 effects [] {{ return count(n); }}')
def ok(p,n,limit):
    old=sys.getrecursionlimit();sys.setrecursionlimit(limit)
    try:
        try: return evaluate(p,inputs={'n':n},budget=10**9)==n
        except Diagnostic: return False
    finally: sys.setrecursionlimit(old)
def minimal(p,n):
    lo,hi=50,2_000_000
    assert not ok(p,n,lo) and ok(p,n,hi)
    while hi-lo>1:
        mid=(lo+hi)//2
        if ok(p,n,mid):hi=mid
        else:lo=mid
    return hi
out={'python':sys.version.split()[0]}
for D in (0,1,10,100,400):
    p=prog(D);a=minimal(p,50);b=minimal(p,250)
    out[f'D{D}']={'n50':a,'n250':b,'per_language_frame':(b-a)/200}
print(json.dumps(out,indent=1))
