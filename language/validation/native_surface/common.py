import os,sys,json,subprocess,hashlib,time,sqlite3
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; OUT=Path(__file__).resolve().parent
TMP=Path('/private/tmp/primordial-native-surface'); TMP.mkdir(exist_ok=True)
ENV=dict(os.environ,PYTHONPATH=str(ROOT/'language'),PRIMORDIAL_CARGO_TARGET_DIR='/private/tmp/primordial-native-readiness/target')
PY=sys.executable
checks=[]
def check(name,got,want):
 checks.append({'name':name,'actual':got,'expected':want,'pass':got==want}); print(('PASS ' if got==want else 'FAIL ')+name,flush=True)
def command(args,*,native=False,payload=None):
 args=list(map(str,args)); start=time.monotonic()
 p=subprocess.run(args,input=payload,capture_output=True,text=True,timeout=240,env=dict(ENV,PATH='/nonexistent') if native else ENV,cwd=ROOT)
 row={'argv':args,'native_python_absent':native,'rc':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'seconds':time.monotonic()-start}
 with (OUT/'commands.jsonl').open('a') as f:f.write(json.dumps(row,ensure_ascii=True)+'\n')
 try:return json.loads(p.stdout)
 except ValueError:return {'raw':p.stdout,'rc':p.returncode}
def save(name): (OUT/(name+'.json')).write_text(json.dumps(checks,indent=2,ensure_ascii=True))
def build(src,name,registry=None):
 binary=TMP/name
 args=[PY,'-m','primordial','compile',src,'--root',src.parent,'--output',binary,'--emit-ir',OUT/(name+'.ir.json'),'--emit-rust',OUT/(name+'.rs'),'--json']
 if registry:args+=['--foreign-registry',registry]
 r=command(args);check(name+'_build',r.get('status'),'compiled'); return binary

def run(src,binary,entry,inputs,engine='native',extra=()):
 args=([binary] if engine=='native' else [PY,'-m','primordial','run',src,'--root',src.parent])+['--entry',entry,'--inputs',json.dumps(inputs),'--json']+list(extra)
 return command(args,native=engine=='native')
def val(r):return r.get('result',r.get('value',r.get('diagnostic',{}).get('code')))
def union(t,tag,*v):return {'$type':t,'tag':tag,'values':list(v)}
def rec(t,**f):return {'$type':t,'fields':f}
def rows(db,sql):
 with sqlite3.connect(db) as c:return c.execute(sql).fetchall()
