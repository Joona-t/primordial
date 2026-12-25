"""Targeted missing-boundary coverage; all changes are audit fixtures only."""
import json,pathlib,os,sys,subprocess,sqlite3,hashlib,shutil,time,traceback
OUT=pathlib.Path(__file__).resolve().parent;ROOT=OUT.parents[2]
TMP=pathlib.Path(json.loads((OUT/'results.json').read_text())['temp'])
ENV={'PATH':os.environ['PATH'],'PYTHONPATH':str(ROOT/'language')}
results=[];commands=[]
def invoke(args,env=ENV):
 p=subprocess.run([str(x) for x in args],env=env,cwd=TMP,text=True,capture_output=True,timeout=15)
 try:body=json.loads(p.stdout)
 except ValueError:body={'raw':p.stdout}
 commands.append({'args':list(map(str,args)),'rc':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
 return p.returncode,body
def cli(*a,env=ENV):return invoke([sys.executable,'-m','primordial',*a,'--json'],env)
def check(name,targets,fn):
 try:detail=fn();results.append({'name':name,'targets':targets,'passed':True,'detail':detail})
 except Exception as e:results.append({'name':name,'targets':targets,'passed':False,'error':str(e),'traceback':traceback.format_exc()})
 (OUT/'supplement-results.json').write_text(json.dumps(results,indent=2));(OUT/'supplement-commands.json').write_text(json.dumps(commands,indent=2))
def queries(db,sql):
 with sqlite3.connect(db) as c:return c.execute(sql).fetchall()
def drive(source,db,grants=None):
 effects=['store.read','store.write','model.call','task.spawn','task.join']
 cfg={'source':str(source),'db':str(db),'effects':effects}
 if grants is not None:cfg['child_grants']=grants
 path=TMP/('supp-'+str(len(commands))+'.json');path.write_text(json.dumps(cfg))
 env=dict(ENV,PATH=str(TMP/'bin-parallel')+os.pathsep+ENV['PATH'])
 return invoke([sys.executable,TMP/'crash_driver.py',path],env)
def narrowed_replay():
 source=TMP/'single-child.prm';source.write_text('module single; task main() -> Outcome<Artifact<Text>> effects [store.read,store.write,model.call,task.spawn,task.join] {let input=remember("child authority witness");let child=spawn_derive(input);return await_derive(child);}')
 db=TMP/'child-authority.db';narrow={'store.read':['default'],'store.write':['default']}
 full=drive(source,db);fresh_narrow=drive(source,TMP/'fresh-narrow.db',narrow);replayed=drive(source,db,narrow)
 observation={'full':full,'fresh_narrowed':fresh_narrow,'replay_narrowed':replayed,'expected':'Replay cannot expose previous Ok after child model.call authority is removed.'}
 (OUT/'child-replay-observation.json').write_text(json.dumps(observation,indent=2))
 assert full[0]==0 and full[1]['result']['tag']=='Ok'
 assert fresh_narrow[0]==0 and fresh_narrow[1]['result']['values']==['E_PERMISSION']
 assert replayed[0]!=0 or replayed[1]['result']['tag']=='Err',json.dumps(observation)
 return observation
check('revoked-child-model-authority-on-persisted-replay',['SCOPES','CONCURRENCY'],narrowed_replay)

def extra_budgets():
 env=dict(ENV,PATH=str(TMP/'bin-parallel')+os.pathsep+ENV['PATH'])
 src=TMP/'output-budget.prm';src.write_text((TMP/'parallel.prm').read_text().replace('"alpha"','"'+'a'*600+'"').replace('"beta"','"'+'b'*600+'"'))
 db=TMP/'output-budget.db';effects='store.read,store.write,model.call,task.spawn,task.join'
 args=['run',src,'--store',db,'--run-id','output','--allow',effects,'--provider','claude','--max-output-bytes','1000']
 first=cli(*args,env=env);assert first[0]==0,first
 events=queries(db,"select result from g_events where op='await_derive'");assert len(events)==2 and sum('E_EFFECT_UNCERTAIN' in e[0] for e in events)==1,events
 assert len(queries(db,'select * from g_intents'))==2 and len(queries(db,'select * from g_provider_receipts'))==1
 before=len((TMP/'parallel.provider.jsonl').read_text().splitlines());replay=cli(*args,env=env);after=len((TMP/'parallel.provider.jsonl').read_text().splitlines());assert before==after and replay[0]==0,replay
 # Parent deadline reaches a real child subprocess; terminal outcome may be a
 # deadline diagnostic at the next host boundary or a typed child uncertainty.
 env=dict(ENV,PATH=str(TMP/'bin-child-cancel')+os.pathsep+ENV['PATH']);d2=TMP/'deadline-child.db'
 src2=TMP/'single-child.prm';start=time.monotonic();deadline=cli('run',src2,'--store',d2,'--run-id','deadline','--allow',effects,'--provider','claude','--timeout','1',env=env);elapsed=time.monotonic()-start
 pids=[json.loads(x)['pid'] for x in (TMP/'child-cancel.provider.jsonl').read_text().splitlines()]
 assert len(pids)>=2 and elapsed<4,(pids,elapsed,deadline)
 for pid in pids:
  try:os.kill(pid,0)
  except ProcessLookupError:pass
  else:raise AssertionError('deadline child alive '+str(pid))
 assert len(queries(d2,'select * from g_intents'))==1 and len(queries(d2,'select * from g_provider_receipts'))==0
 return {'output_await_receipts':events,'replay_launches':after-before,'deadline_result':deadline,'elapsed':elapsed,'observed_child_pids_reaped':pids}
check('shared-output-budget-and-parent-deadline',['CONCURRENCY'],extra_budgets)

def semantic_mismatch():
 original=TMP/'identity.db';db=TMP/'semantic-drift.db';shutil.copy2(original,db)
 with sqlite3.connect(db) as c:
  identity=json.loads(c.execute('select identity from g_runs').fetchone()[0]);identity['semantics']='primordial-general-future';c.execute('update g_runs set identity=?',(json.dumps(identity,sort_keys=True,separators=(',',':')),))
 before=db.read_bytes();r=cli('run',TMP/'identity.prm','--store',db,'--run-id','audit','--inputs','{"x":"north"}','--allow','store.read,store.write')
 assert r[0]==1 and r[1]['diagnostic']['code']=='E_RUN_MISMATCH' and db.read_bytes()==before,r
 return r
check('persisted-semantic-version-drift',['COMPAT'],semantic_mismatch)

def launch_witness():
 db=TMP/'launch-witness.db';binpath=TMP/'witness-bin';binpath.mkdir();log=TMP/'launch-witness.json';exe=binpath/'claude'
 exe.write_text('#!'+sys.executable+'\n'+'''import sys,sqlite3,json,os
payload=sys.stdin.read()
with sqlite3.connect(DB) as c:
 intents=c.execute('select count(*) from g_intents').fetchone()[0]
 receipts=c.execute("select count(*) from g_events where op='derive'").fetchone()[0]
open(LOG,'w').write(json.dumps({'intents':intents,'derive_receipts':receipts,'stdin':payload}))
print(json.dumps({'result':'launch observed'}))
'''.replace('DB',repr(str(db))).replace('LOG',repr(str(log))))
 exe.chmod(0o700);env=dict(ENV,PATH=str(binpath)+os.pathsep+ENV['PATH'])
 r=cli('run',TMP/'model.prm','--store',db,'--run-id','witness','--inputs','{"text":"launch witness"}','--allow','store.read,store.write,model.call,outbox.write','--provider','claude',env=env)
 witness=json.loads(log.read_text());assert r[0]==0 and witness=={'intents':1,'derive_receipts':0,'stdin':'launch witness'},(r,witness)
 return witness
check('provider-itself-observes-committed-intent-before-response',['PROVIDER'],launch_witness)

def configuration():
 executable=shutil.which('claude');assert executable,'Installed Claude CLI absent'
 p=subprocess.run([executable,'--help'],env=ENV,cwd=TMP,capture_output=True,text=True,timeout=15)
 (OUT/'claude-help.txt').write_text(p.stdout+p.stderr)
 flags=['--safe-mode','--restricted','--tools','--strict-mcp-config','--mcp-config','--no-session-persistence','--output-format']
 assert p.returncode==0 and all(f in p.stdout for f in flags),{'returncode':p.returncode,'missing':[f for f in flags if f not in p.stdout]}
 return {'action':'help only, no model invocation or credential inspection','executable':executable,'flags':flags,'returncode':p.returncode}
check('installed-cli-command-control-audit',['PROVIDER'],configuration)
print(json.dumps(results,indent=2))
