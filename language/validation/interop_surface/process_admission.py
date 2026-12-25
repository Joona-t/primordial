"""Foreign call reservation with an independently initialized stale host process."""
import json,pathlib,sqlite3,os,sys,subprocess,time
OUT=pathlib.Path(__file__).resolve().parent;ROOT=OUT.parents[2];TMP=pathlib.Path(json.loads((OUT/'manifest.json').read_text())['tmp']);ENV={'PATH':os.environ['PATH'],'PYTHONPATH':str(ROOT/'language')}
src=TMP/'two-foreign.prm';src.write_text('module race; task main(x: I64) -> I64 effects [store.write,foreign.call] {let anchor=remember("race anchor");let a=foreign_apply(x);let b=foreign_apply(x-1);return a+b;}')
registry=TMP/'python-success.registry.json';db=TMP/'foreign-process-admission.db';ready=TMP/'foreign-A-ready';go=TMP/'foreign-A-go';log=TMP/'python-success.jsonl';caps=TMP/'crash-caps.json'
host=TMP/'foreign-race-host.py';host.write_text('''import sys,json,pathlib,time
from primordial.interop import Registry
from primordial.general import load
from primordial.general_runtime import execute_general,runtime_intrinsics
from primordial.capabilities import Capabilities
from primordial.concurrency import Budget
from primordial.frontend import Diagnostic
source,registry,db,ready,go=sys.argv[1:];r=Registry(json.load(open(registry))['entries']);p=load(source,intrinsics=runtime_intrinsics(r));seen=False
def fault(phase,address):
 global seen
 if phase=='after_commit' and not seen:
  seen=True;pathlib.Path(ready).write_text('host initialized with zero intents');end=time.monotonic()+8
  while not pathlib.Path(go).exists():
   if time.monotonic()>end:raise RuntimeError('gate expired')
   time.sleep(.01)
try:print(json.dumps(execute_general(p,{'x':21},db,'same',Capabilities({'store.write':['*'],'foreign.call':['foreign_apply']}),foreign_registry=r,budget=Budget(calls=1),fault=fault)))
except Diagnostic as e:print(json.dumps({'diagnostic':e.as_dict()}));sys.exit(1)
''')
before=len(log.read_text().splitlines());a=subprocess.Popen([sys.executable,str(host),str(src),str(registry),str(db),str(ready),str(go)],cwd=TMP,env=ENV,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
try:
 end=time.monotonic()+8
 while not ready.exists():
  if a.poll() is not None or time.monotonic()>end:raise AssertionError('stale host did not initialize')
  time.sleep(.01)
 args=[sys.executable,'-m','primordial','run',str(src),'--store',str(db),'--run-id','same','--foreign-registry',str(registry),'--capabilities',str(caps),'--inputs','{"x":21}','--max-calls','1','--json']
 b=subprocess.run(args,cwd=TMP,env=ENV,text=True,capture_output=True,timeout=10);go.write_text('resume after B reserved and completed its first call');ao,ae=a.communicate(timeout=10)
 replay=subprocess.run(args,cwd=TMP,env=ENV,text=True,capture_output=True,timeout=10)
 responses={'A':{'pid':a.pid,'rc':a.returncode,'body':json.loads(ao),'stderr':ae},'B':{'rc':b.returncode,'body':json.loads(b.stdout),'stderr':b.stderr},'replay':{'rc':replay.returncode,'body':json.loads(replay.stdout),'stderr':replay.stderr}}
 assert all(r['rc']==1 and r['body']['diagnostic']['code']=='E_BUDGET' for r in responses.values()),responses
 with sqlite3.connect(db) as c:intents=c.execute('select count(*) from g_intents').fetchone()[0];receipts=c.execute("select count(*) from g_events where op='foreign_apply'").fetchone()[0]
 launches=len(log.read_text().splitlines())-before;assert intents==receipts==launches==1,(intents,receipts,launches)
 result={'passed':True,'configured_calls':1,'independent_host_then_actual_cli':True,'intents':intents,'receipts':receipts,'fixture_launches_including_replay':launches,'responses':responses}
 (OUT/'process-admission-results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
finally:
 if a.poll() is None:a.kill();a.wait()
