"""Independent runtime surface audit; local provider fixtures, never live Claude."""
import os, sys, json, sqlite3, subprocess, tempfile, pathlib, hashlib, time, shutil, traceback
from concurrent.futures import ThreadPoolExecutor
ROOT=pathlib.Path(__file__).resolve().parents[3]
OUT=pathlib.Path(__file__).resolve().parent
TMP=pathlib.Path(tempfile.mkdtemp(prefix='primordial-runtime-audit-'))
ENV={'PATH':os.environ['PATH'],'PYTHONPATH':str(ROOT/'language')}
RESULTS=[]; COMMANDS=[]
def write(name,text):
 p=TMP/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text);return p
def command(argv,env=None):
 p=subprocess.run([str(x) for x in argv],cwd=TMP,env=env or ENV,text=True,capture_output=True,timeout=20)
 COMMANDS.append({'argv':[str(x) for x in argv],'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
 try:r=json.loads(p.stdout)
 except ValueError:r={'raw':p.stdout}
 return p.returncode,r
def cli(*args,env=None):return command([sys.executable,'-m','primordial',*args,'--json'],env)
def run(src,db,rid='audit',inputs=None,allow='store.read,store.write,model.call,outbox.write',extra=(),env=None):
 return cli('run',src,'--store',db,'--run-id',rid,*(('--inputs',json.dumps(inputs)) if inputs is not None else ()),*(('--allow',allow) if allow else ()),*extra,env=env)
def ok(pair):
 assert pair[0]==0,pair
 return pair[1]
def err(pair,code):
 assert pair[0]==1 and pair[1].get('diagnostic',{}).get('code')==code,(code,pair)
 return pair[1]
def rows(db,sql,args=()):
 with sqlite3.connect(db) as c:return c.execute(sql,args).fetchall()
def snap(db):
 with sqlite3.connect(db) as c:return '\n'.join(c.iterdump())
def probe(name,target,fn):
 try: detail=fn();RESULTS.append({'name':name,'target':target,'passed':True,'detail':detail})
 except Exception as e:RESULTS.append({'name':name,'target':target,'passed':False,'error':repr(e),'traceback':traceback.format_exc()})
 (OUT/'results.json').write_text(json.dumps({'temp':str(TMP),'results':RESULTS},indent=2))
 (OUT/'commands.json').write_text(json.dumps(COMMANDS,indent=2))
 print(name,RESULTS[-1]['passed'],flush=True)

MODEL=write('model.prm','''module audit;
task main(text: Text) -> Text effects [store.read,store.write,model.call,outbox.write] {
 let a=remember(text); let b=derive(a); let r=publish(b); return artifact_text(b);
}''')
def provider(name,mode='success'):
 log=TMP/(name+'.provider.jsonl');bindir=TMP/('bin-'+name);bindir.mkdir()
 code='''import os,sys,json,time,sqlite3,signal
payload=sys.stdin.read()
rec={'pid':os.getpid(),'time':time.monotonic(),'cwd':os.getcwd(),'files':os.listdir('.'),'argv':sys.argv[1:],'payload':payload,'synthetic_api': 'ANTHROPIC_API_KEY' in os.environ,'synthetic_helper': 'CLAUDE_CODE_API_KEY_HELPER' in os.environ}
with open(LOG,'a') as f:f.write(json.dumps(rec)+'\\n')
if MODE=='hang': time.sleep(9)
if MODE=='exit': sys.exit(7)
if MODE=='malformed': print('not a JSON document');sys.exit()
if MODE=='oversized': print('x'*10000);sys.exit()
if MODE=='truncated': print('{"result":');sys.exit()
if MODE=='death': os.kill(os.getpid(),signal.SIGKILL)
if MODE=='overlap': time.sleep(.3)
print(json.dumps({'result':'fixture:'+payload,'subtype':'success','session_id':'local-fixture-session'}))
'''
 executable=bindir/'claude';executable.write_text('#!'+sys.executable+'\nLOG='+repr(str(log))+'\nMODE='+repr(mode)+'\n'+code);executable.chmod(0o700)
 env=dict(ENV,PATH=str(bindir)+os.pathsep+ENV['PATH'],ANTHROPIC_API_KEY='synthetic-not-a-key',CLAUDE_CODE_API_KEY_HELPER='synthetic-not-a-helper')
 return env,log,executable
def logs(log):return [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []

def legacy():
 baseline=TMP/'baseline';baseline.mkdir()
 files=subprocess.check_output(['git','ls-tree','-r','--name-only','5e709ec','language/primordial'],cwd=ROOT,text=True).splitlines()
 for path in files:
  dest=baseline/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(subprocess.check_output(['git','show','5e709ec:'+path],cwd=ROOT))
 src=write('legacy.prm','task retained effects [store.write,store.read,outbox.write] { let a=remember("independent baseline Ω"); checkpoint; let r=publish(a); return r; }')
 db=TMP/'legacy.db';env=dict(ENV,PYTHONPATH=str(baseline/'language'))
 a=ok(run(src,db,'retained',allow='store.read,store.write,outbox.write',env=env));assert a['status']=='paused',a
 shutil.copy2(db,OUT/'baseline-prechange.sqlite')
 b=ok(run(src,db,'retained',allow='store.read,store.write,outbox.write'));assert b['status']=='complete',b
 ok(run(src,db,'retained',allow='store.read,store.write,outbox.write'))
 assert rows(db,'select count(*) from outbox')==[(1,)]
 assert rows(db,'select version from runs')==[('0.1.0',)]
 err(run(MODEL,db,inputs={'text':'x'}),'E_STORE_SCHEMA')
 (OUT/'baseline-source.prm').write_text(src.read_text())
 return {'baseline':'5e709ec','first':a,'resumed':b,'version':'0.1.0','publication_count':1}
probe('fresh-prechange-store-cli-resume','COMPAT',legacy)

def identity():
 src=write('identity.prm','module identity; import helper; task main(x: Text) -> Text effects [store.write,store.read] { let a=remember(helper::value(x));return artifact_text(a); }')
 helper=write('helper.prm','module helper; fn value(x: Text) -> Text { return x; }')
 db=TMP/'identity.db';a=ok(run(src,db,inputs={'x':'north'},allow='store.read,store.write'));assert a['result']=='north'
 before=snap(db)
 err(run(src,db,inputs={'x':'south'},allow='store.read,store.write'),'E_RUN_MISMATCH');assert snap(db)==before
 helper.write_text(helper.read_text()+'\n# changed closure\n')
 err(run(src,db,inputs={'x':'north'},allow='store.read,store.write'),'E_RUN_MISMATCH');assert snap(db)==before
 helper.write_text('module helper; fn value(x: Text) -> Text { return x; }')
 env,log,exe=provider('changed-adapter')
 err(run(src,db,inputs={'x':'north'},allow='store.read,store.write',extra=('--provider','claude'),env=env),'E_RUN_MISMATCH');assert snap(db)==before and not log.exists()
 assert json.loads(rows(db,'select identity from g_runs')[0][0])['semantics']=='primordial-general-1'
 return {'changed_input_module_adapter':'rejected without persisted mutation','provider_launches':0,'schema':rows(db,'pragma user_version')}
probe('identity-module-input-adapter','COMPAT',identity)

def provider_matrix():
 evidence=[]
 for mode in ['success','hang','exit','malformed','oversized','truncated','death']:
  env,log,exe=provider('matrix-'+mode,mode);db=TMP/('provider-'+mode+'.db')
  args=('--provider','claude','--timeout','1' if mode=='hang' else '3','--max-output-bytes','1024')
  first=run(MODEL,db,inputs={'text':'snow Ω'},extra=args,env=env)
  if mode=='success':assert ok(first)['result']=='fixture:snow Ω'
  else:err(first,'E_EFFECT_UNCERTAIN')
  state=ok(cli('runtime-inspect','--store',db,'--run-id','audit'))
  assert len(state['intents'])==1 and len(state['uncertain'])==(0 if mode=='success' else 1)
  retry=run(MODEL,db,inputs={'text':'snow Ω'},extra=args,env=env)
  if mode=='success':ok(retry)
  else:err(retry,'E_EFFECT_UNCERTAIN')
  observations=logs(log);assert len(observations)==1,observations
  rec=observations[0];assert rec['payload']=='snow Ω' and not rec['files'] and not rec['synthetic_api'] and not rec['synthetic_helper']
  assert rec['argv']==['--safe-mode','--restricted','--tools','','--strict-mcp-config','--mcp-config','{"mcpServers":{}}','--no-session-persistence','--output-format','json','-p']
  try:os.kill(rec['pid'],0)
  except ProcessLookupError:pass
  else:raise AssertionError('provider remains alive')
  evidence.append({'mode':mode,'launches':1,'uncertain':state['uncertain'],'first':first,'observed':rec})
 return evidence
probe('actual-cli-local-provider-fault-matrix','PROVIDER',provider_matrix)

# The public CLI has no crash switch. This separate process uses the documented
# host fault hook with real os._exit, then resumes with the actual CLI.
DRIVER=write('crash_driver.py','''import sys,json,os,time
from primordial.general import load
from primordial.general_runtime import execute_general,runtime_intrinsics
from primordial.capabilities import Capabilities
from primordial.providers import LocalCLIProvider
from primordial.concurrency import Budget
from primordial.frontend import Diagnostic
c=json.load(open(sys.argv[1]))
p=load(c['source'],intrinsics=runtime_intrinsics())
def fault(phase,address):
 if phase==c.get('phase') and (not c.get('offset') or ':'+str(c['offset'])+':' in address):os._exit(77)
 if phase=='after_spawn' and c.get('wait_log'):
  end=time.monotonic()+3
  while not os.path.exists(c['wait_log']) and time.monotonic()<end:time.sleep(.01)
try:
 r=execute_general(p,c.get('inputs',{}),c['db'],c.get('run_id','audit'),Capabilities.unrestricted_names(c['effects']),adapter=LocalCLIProvider.claude(timeout=c.get('timeout',3)),fault=fault,child_grants=c.get('child_grants'),budget=Budget(calls=c.get('calls',100),seconds=c.get('seconds',5)))
 print(json.dumps(r))
except Diagnostic as e:print(json.dumps({'status':'error','diagnostic':e.as_dict()}));sys.exit(1)
''')
def drive(config,env):
 path=write('driver-'+str(len(COMMANDS))+'.json',json.dumps(config));return command([sys.executable,DRIVER,path],env)
def crash_windows():
 evidence=[]
 for label,phase,target,launches,pending in [('before-intent','after_commit','remember',0,False),('after-intent','after_intent','derive',0,True),('after-response','after_response','derive',1,True),('before-model-commit','before_commit','derive',1,True),('after-model-commit','after_commit','derive',1,False),('before-publication-commit','before_commit','publish',1,False),('after-publication-commit','after_commit','publish',1,False)]:
  env,log,exe=provider('crash-'+label);db=TMP/('crash-'+label+'.db')
  cfg={'source':str(MODEL),'db':str(db),'inputs':{'text':'crash witness'},'effects':['store.read','store.write','model.call','outbox.write'],'phase':phase,'offset':MODEL.read_text().index(target+'(')}
  first=drive(cfg,env);assert first[0]==77,first
  assert len(logs(log))==launches
  state=ok(cli('runtime-inspect','--store',db,'--run-id','audit'));assert len(state['uncertain'])==int(pending),state
  resumed=run(MODEL,db,inputs=cfg['inputs'],extra=('--provider','claude'),env=env)
  if pending:err(resumed,'E_EFFECT_UNCERTAIN');assert len(logs(log))==launches
  else:assert ok(resumed)['result']=='fixture:crash witness';assert len(logs(log))==1;assert rows(db,'select count(*) from g_outbox')==[(1,)]
  evidence.append({'window':label,'first_exit':77,'initial_launches':launches,'pending':pending,'resumed':resumed})
 return evidence
probe('real-process-death-seven-durable-windows','REPLAY',crash_windows)

def branches():
 src=write('branches.prm','''module branches;
task emit(n: I64, label: Text) -> I64 effects [store.read,store.write,outbox.write] {
 return if n == 0 {return 0;} else {let a=remember(label);let r=publish(a);return 1+emit(n-1,label);};
}
task main(left: Bool) -> I64 effects [store.read,store.write,outbox.write] {
 let a=emit(3,"first");let b=if left {return emit(2,"left");} else {return emit(4,"right");};return a+b;
}''')
 records=[]
 for flag,n in [(True,5),(False,7)]:
  db=TMP/('branch-'+str(flag)+'.db');kwargs={'inputs':{'left':flag},'allow':'store.read,store.write,outbox.write'}
  assert ok(run(src,db,**kwargs))['result']==n
  before=snap(db);assert ok(run(src,db,**kwargs))['result']==n;assert snap(db)==before
  assert rows(db,'select count(*),count(distinct address) from g_outbox')==[(n,n)]
  err(run(src,db,inputs={'left':not flag},allow=kwargs['allow']),'E_RUN_MISMATCH');assert snap(db)==before
  records.append({'branch':flag,'receipts':n,'replay_unchanged':True})
 return records
probe('repeated-recursion-branches-cli-replay','REPLAY',branches)

def reconciliation():
 db=TMP/'crash-after-response.db';env=dict(ENV,PATH=str(TMP/'bin-crash-after-response')+os.pathsep+ENV['PATH'])
 state=ok(cli('runtime-inspect','--store',db,'--run-id','audit'));intent=json.loads(state['intents'][0]['identity']);address=intent['address'];text='independently attested output'
 receipt={'receipt_id':'audit-observation-01','intent':intent,'text':text,'evidence':{'kind':'operator-observation','authority':'independent local audit fixture','statement':'fixture recorded a response before process exit','observed_output_sha256':hashlib.sha256(text.encode()).hexdigest()}}
 rp=write('receipt.json',json.dumps(receipt));args=('reconcile','--store',db,'--run-id','audit','--address',address,'--receipt',rp)
 before=snap(db);err(cli(*args),'E_RECEIPT_UNVERIFIED');assert snap(db)==before
 bad=json.loads(json.dumps(receipt));bad['intent']['adapter']='wrong';rp.write_text(json.dumps(bad));err(cli(*args,'--attest'),'E_RECEIPT_IDENTITY');assert snap(db)==before
 bad=json.loads(json.dumps(receipt));bad['evidence']={'operator':'bare flag is insufficient'};rp.write_text(json.dumps(bad));err(cli(*args,'--attest'),'E_ATTESTATION');assert snap(db)==before
 rp.write_text(json.dumps(receipt));attested=ok(cli(*args,'--attest'));assert attested['status']=='attested' and attested['provider_verified'] is False
 err(cli(*args,'--attest'),'E_RECEIPT_REUSE')
 state=ok(cli('runtime-inspect','--store',db,'--run-id','audit'));assert not state['uncertain'] and state['provider_uncertain']==[address] and len(state['intents'])==1
 assert ok(run(MODEL,db,inputs={'text':'crash witness'},extra=('--provider','claude'),env=env))['result']==text
 assert len(logs(TMP/'crash-after-response.provider.jsonl'))==1
 # Authenticated local fixture evidence is checked by an independent verifier.
 db2=TMP/'crash-before-model-commit.db';s2=ok(cli('runtime-inspect','--store',db2,'--run-id','audit'));i2=json.loads(s2['intents'][0]['identity'])
 rec2={'receipt_id':'fixture-provider-02','intent':i2,'text':'fixture:crash witness','evidence':{'fixture_session':'local-fixture-session'}}
 p2=write('provider-receipt.json',json.dumps(rec2))
 verifier=write('receipt_verifier.py','''import json,sys
from primordial.general_runtime import reconcile,ReceiptAuthority
r=json.load(open(sys.argv[2]))
def verify(x):
 assert x['text']=='fixture:crash witness' and x['evidence']=={'fixture_session':'local-fixture-session'}
 return ReceiptAuthority('provider-receipt','local deterministic fixture, not live provider')
print(json.dumps(reconcile(sys.argv[1],'audit',r['intent']['address'],r,verify_receipt=verify)))
''')
 verified=ok(command([sys.executable,verifier,db2,p2]));assert verified['provider_verified']
 s2=ok(cli('runtime-inspect','--store',db2,'--run-id','audit'));assert not s2['provider_uncertain'] and len(s2['intents'])==1
 return {'operator':attested,'provider_local_fixture':verified,'pending_history_retained':True,'wrong_identity_bare_attestation_reuse':'rejected'}
probe('cli-attestation-versus-provider-fixture-receipt','RECONCILE',reconciliation)

def scopes():
 root=TMP/'scope';root.mkdir();(root/'allowed.txt').write_text('authorized document');outside=write('outside.txt','excluded document');(root/'escape').symlink_to(outside)
 src=write('scope.prm','module scoped; task main(name: Text) -> Outcome<Text> effects [file.read] {return read_text(name);}')
 cap=write('cap.json',json.dumps({'grants':{'file.read':['doc']},'root':str(root),'files':{'doc':'allowed.txt'}}));db=TMP/'scope.db'
 kwargs={'inputs':{'name':'doc'},'allow':'','extra':('--capabilities',cap)}
 assert ok(run(src,db,**kwargs))['result']['values']==['authorized document']
 before=snap(db);cap.write_text(json.dumps({'grants':{'file.read':['other']},'root':str(root),'files':{'doc':'allowed.txt'}}));err(run(src,db,**kwargs),'E_PERMISSION');assert snap(db)==before
 for filename in ['escape','../outside.txt']:
  cap.write_text(json.dumps({'grants':{'file.read':['doc']},'root':str(root),'files':{'doc':filename}}));err(run(src,TMP/('scope-'+filename.replace('/','_')+'.db'),**kwargs),'E_SCOPE')
 cap.write_text(json.dumps({'grants':{'file.read':['doc']},'root':str(root),'files':{'doc':'allowed.txt'}}))
 err(run(src,TMP/'scope-unknown.db',inputs={'name':'outside.txt'},allow='',extra=('--capabilities',cap)),'E_PERMISSION')
 native=cli('compile',src,'--output',TMP/'scope.native');err(native,'E_NATIVE_UNAVAILABLE')
 return {'named_read':'authorized document','revoked_grant_replay':'E_PERMISSION, no mutation','symlink_traversal_unknown':'rejected','native':native}
probe('resource-files-grant-revocation-native-observation','SCOPES',scopes)

def children():
 effects=['store.read','store.write','model.call','task.spawn','task.join','task.cancel']
 parallel=write('parallel.prm','''module parallel; task main() -> I64 effects [store.read,store.write,model.call,task.spawn,task.join] {
 let a=remember("alpha");let b=remember("beta");let x=spawn_derive(a);let y=spawn_derive(b);let xx=await_derive(x);let yy=await_derive(y);return 2;
}''')
 env,log,exe=provider('parallel','overlap');db=TMP/'parallel.db';start=time.monotonic();assert ok(run(parallel,db,allow=','.join(effects),extra=('--provider','claude'),env=env))['result']==2
 duration=time.monotonic()-start;assert len(logs(log))==2;assert abs(logs(log)[1]['time']-logs(log)[0]['time'])<.3
 ok(run(parallel,db,allow=','.join(effects),extra=('--provider','claude'),env=env));assert len(logs(log))==2
 outcomes=[]
 for label,tail,expected in [('cancel','return cancel_child(x);',None),('failure','return 7 / 0;','E_DIV_ZERO'),('unjoined','return 7;','E_CHILD_UNJOINED')]:
  typ='Unit' if label=='cancel' else 'I64'
  src=write(label+'.prm','module child; task main() -> '+typ+' effects ['+','.join(effects)+'] {let a=remember("sleeper");let x=spawn_derive(a);'+tail+'}')
  e,l,_=provider('child-'+label,'hang');d=TMP/('child-'+label+'.db');cfg={'source':str(src),'db':str(d),'effects':effects,'wait_log':str(l)}
  r=drive(cfg,e)
  if expected:err(r,expected)
  else:ok(r)
  observations=logs(l);assert len(observations)==1,observations
  try:os.kill(observations[0]['pid'],0)
  except ProcessLookupError:pass
  else:raise AssertionError('child provider orphaned')
  if label=='cancel':ok(run(src,d,allow=','.join(effects),extra=('--provider','claude'),env=e));assert len(logs(l))==1
  outcomes.append({'case':label,'pid':observations[0]['pid'],'reaped':True,'response':r})
 # Shared call budget must reject one child and persist that constraint on restart.
 e,l,_=provider('budget','success');d=TMP/'budget.db';r=ok(run(parallel,d,allow=','.join(effects),extra=('--provider','claude','--max-calls','1'),env=e));assert len(logs(l))==1
 events=rows(d,"select result from g_events where op='await_derive'");assert any('E_BUDGET' in x[0] for x in events),events
 ok(run(parallel,d,allow=','.join(effects),extra=('--provider','claude','--max-calls','1'),env=e));assert len(logs(l))==1
 # Child narrowing is the documented host API, evaluated through a source task.
 e,l,_=provider('narrow');d=TMP/'narrow.db';cfg={'source':str(parallel),'db':str(d),'effects':effects,'child_grants':{'store.read':['*'],'store.write':['*']}}
 ok(drive(cfg,e));assert not logs(l);assert all('E_PERMISSION' in x[0] for x in rows(d,"select result from g_events where op='await_derive'"))
 cfg['db']=str(TMP/'widen.db');cfg['child_grants']={'file.read':['*']};err(drive(cfg,e),'E_DELEGATION');assert not logs(l)
 return {'overlapping_local_processes':2,'duration':duration,'cleanup':outcomes,'shared_call_budget_launches':1,'narrowed_child_launches':0,'widening':'E_DELEGATION'}
probe('source-children-real-process-lifetime-and-budgets','CONCURRENCY',children)

def mailbox():
 send=write('send.prm','module sender; task main(text: Text, id: Text, version: I64) -> I64 effects [store.write,store.read,mailbox.send] {let a=remember(text);return mailbox_send("inbox",id,a,version);}')
 recv=write('recv.prm','module receiver; task main(version: I64) -> Outcome<Artifact<Text>> effects [store.read,mailbox.receive] {return mailbox_receive("inbox",version);}')
 caps=write('mail-cap.json',json.dumps({'grants':{x:['*'] for x in ['store.write','store.read','mailbox.send','mailbox.receive']},'mailboxes':{'inbox':2}}));db=TMP/'mailbox.db';extra=('--capabilities',caps)
 def snd(rid,text,mid,v):return run(send,db,rid,{'text':text,'id':mid,'version':v},allow='',extra=extra)
 def rcv(rid,v):return run(recv,db,rid,{'version':v},allow='',extra=extra)
 assert ok(snd('first','first body','id-z',0))['result']==0
 assert ok(snd('second','second body','id-a',1))['result']==1
 assert ok(snd('duplicate','first body','id-z',0))['result']==0
 err(snd('conflict','changed body','id-z',2),'E_MESSAGE_CONFLICT')
 err(snd('overflow','third body','id-three',2),'E_BACKPRESSURE')
 err(rcv('stale',1),'E_VERSION_CONFLICT')
 assert rows(db,'select version,next_sequence from g_mailboxes')==[(2,2)]
 one=ok(rcv('receiver-one',2))['result']['values'][0]['id'];assert json.loads(rows(db,'select body from artifacts where id=?',(one,))[0][0])['text']=='first body'
 assert ok(snd('consumed-duplicate','first body','id-z',0))['result']==0
 assert rows(db,'select version,next_sequence from g_mailboxes')==[(3,2)]
 # Two separate CLI processes race the same expected version; exactly one consumes.
 with ThreadPoolExecutor(2) as pool:race=list(pool.map(lambda rid:rcv(rid,3),['race-a','race-b']))
 assert sorted(p[0] for p in race)==[0,1],race
 err(next(p for p in race if p[0]),'E_VERSION_CONFLICT')
 assert rows(db,'select message_id,sequence,consumed from g_messages order by sequence')==[('id-z',0,1),('id-a',1,1)]
 empty=ok(rcv('empty',4))['result'];assert empty['tag']=='Err' and empty['values']==['E_MAILBOX_EMPTY']
 # Independent corrupt snapshot, never touching product/runtime-owned state.
 bad=TMP/'mailbox-corrupt.db';shutil.copy2(db,bad)
 with sqlite3.connect(bad) as c:c.execute("update artifacts set body='{}' where id=?",(one,))
 err(run(recv,bad,'receiver-one',{'version':2},allow='',extra=extra),'E_INTEGRITY')
 # Dangling source lineage with self-consistent outer digest.
 dangling=TMP/'mailbox-dangling.db';shutil.copy2(db,dangling)
 payload=json.dumps({'text':'derived','sources':['sha256:'+'0'*64]},sort_keys=True,separators=(',',':'));ref='sha256:'+hashlib.sha256(payload.encode()).hexdigest();fp=hashlib.sha256(json.dumps({'artifact':ref},sort_keys=True,separators=(',',':')).encode()).hexdigest()
 with sqlite3.connect(dangling) as c:
  c.execute('insert into artifacts values (?,?)',(ref,payload));c.execute('update g_messages set artifact=?,fingerprint=?,consumed=0 where message_id=?',(ref,fp,'id-z'))
 pair=run(recv,dangling,'dangling',{'version':4},allow='',extra=extra);assert pair[0]==1 and pair[1]['diagnostic']['code'] in ['E_SOURCE_MISSING','E_MISSING','E_INTEGRITY'],pair
 assert rows(dangling,'select consumed from g_messages where message_id=?',('id-z',))==[(0,)]
 return {'order':['id-z','id-a'],'dedup_including_consumed':True,'race':race,'empty':empty,'dangling':pair,'restart':'every operation is a fresh CLI process'}
probe('mailbox-cli-identity-order-version-capacity-race-lineage','MAILBOX',mailbox)

(OUT/'manifest.json').write_text(json.dumps({'temp_directory':str(TMP),'python':sys.version,'git_head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'product_hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/'language/primordial').rglob('*.py'))}},indent=2))
print(json.dumps(RESULTS,indent=2))
