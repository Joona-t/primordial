import sys, time, resource, json
sys.path.insert(0,'~/Documents/primordial/language')
from primordial.general import check_source, evaluate
from primordial.general.evaluator import expression_nesting, host_recursion_frames
from primordial.frontend import Diagnostic
def prog(D): return check_source('module main; fn count(n: I64) -> I64 { return if n == 0 { return 0; } else { return '+'1+('*D+'count(n - 1)'+')'*D+' - '+str(D-1)+'; }; } task main(n: I64) -> I64 effects [] { return count(n); }')
def accepts(D):
    try: prog(D); return True
    except Diagnostic as x:
        assert x.code=='E_LIMIT', x.code; return False
lo,hi=1,2000
assert accepts(lo) and not accepts(hi)
while hi-lo>1:
    mid=(lo+hi)//2
    if accepts(mid): lo=mid
    else: hi=mid
D=lo; p=prog(D)
out={'python':sys.version.split()[0],'largest_accepted_D':D,'expression_nesting':expression_nesting(p),'host_frames_for_256':host_recursion_frames(p,256),'default_limit':sys.getrecursionlimit()}
for n in (255,256):
    t=time.monotonic()
    try: r=evaluate(p,inputs={'n':n},budget=10**9)
    except Diagnostic as x: r=x.code+': '+x.message
    out[f'n{n}']={'result':r,'seconds':round(time.monotonic()-t,3)}
out['limit_after']=sys.getrecursionlimit();out['maxrss_mb']=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**20,1)
print(json.dumps(out))
