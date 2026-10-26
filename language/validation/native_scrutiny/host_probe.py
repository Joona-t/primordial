import os,sys,json,pathlib,subprocess,tempfile,sqlite3,hashlib,shutil,copy
OUT=pathlib.Path(__file__).parent;ROOT=OUT.parents[2];sys.path.insert(0,str(ROOT/'language'));os.environ['PRIMORDIAL_CARGO_TARGET_DIR']='/private/tmp/primordial-native-readiness/target';os.environ['PYTHONPATH']=str(ROOT/'language')
from primordial.native_backend import build_lock
from primordial.general import load
from primordial.general_runtime import execute_general,runtime_intrinsics
from primordial.capabilities import Capabilities
from primordial.frontend import Diagnostic
scratch=pathlib.Path(tempfile.mkdtemp(prefix='native-scrutiny-host-',dir='/private/tmp'));C=[];R=[]
def save():(OUT/'host-results.json').write_text(json.dumps({'checks':C,'commands':R},indent=2))
def ck(n,g,w):C.append({'name':n,'passed':g==w,'got':g,'expected':w});save()
with build_lock() as target:
 driver=scratch/'driver';shutil.copy2(target/'debug/primordial-native-durable-harness',driver)
(OUT/'host-driver-binding.json').write_text(json.dumps({'binary_sha256':hashlib.sha256(driver.read_bytes()).hexdigest(),'source':'language/tests/native_durable/harness.rs','source_sha256':hashlib.sha256((ROOT/'language/tests/native_durable/harness.rs').read_bytes()).hexdigest(),'provenance':'Freshly built by this audit full regression; copied under existing build lock. Test-only ABI driver, not language backend.'},indent=2))
def call(req):
 p=subprocess.run([str(driver)],input=json.dumps(req),text=True,capture_output=True,timeout=30,env={**os.environ,'PATH':'/nonexistent'});R.append({'request':req,'rc':p.returncode,'stdout':p.stdout,'stderr':p.stderr});save()
 try:return json.loads(p.stdout)
 except:return {'exit':p.returncode}
effects=['store.read','store.write','model.call','task.spawn','task.join','task.cancel','outbox.write','state.read','state.write','mailbox.read','mailbox.send','mailbox.receive']
identity={'semantics':'primordial-general-1','closure_hash':'audit-host-api','inputs':{},'entry':'main','adapter':'extractive-stub-v1'}
opts={'store':str(scratch/'host.sqlite'),'run_id':'run','capabilities':{'grants':{e:['*'] for e in effects}},'provider':{'kind':'stub'},'budget':{'calls':4,'output_bytes':1000,'seconds':20}}
def event(op,args,addr=None):return {'op':op,'args':args,'address':addr or op,'declared':effects}
def req(events,options=None,**kw):return {'identity':identity,'options':copy.deepcopy(options or opts),'events':events,**kw}
def rows(db,sql):
 with sqlite3.connect(db) as c:return c.execute(sql).fetchall()
for key,val in [('calls',2**64),('output_bytes',2**100),('calls',-1),('seconds',1e300)]:
 o=copy.deepcopy(opts);o['store']=str(scratch/f'bad-{key}-{val}.sqlite');o['budget'][key]=val;ck('direct-bound-'+key+str(val),call(req([],o)).get('code'),'E_BUDGET');ck('no-store-'+key+str(val),pathlib.Path(o['store']).exists(),False)
o=copy.deepcopy(opts);o['child_grants']={'model.call':['foreign-resource']};o['capabilities']['grants']['model.call']=['default'];o['store']=str(scratch/'widen.sqlite');ck('child-widen',call(req([],o)).get('code'),'E_DELEGATION');ck('widen-no-store',pathlib.Path(o['store']).exists(),False)
# Competing independent processes against one store and run: durable budgets cannot be multiplied.
for calls,limit,error in [(1,1000,'E_BUDGET'),(2,8,'E_EFFECT_UNCERTAIN')]:
 o=copy.deepcopy(opts);o['store']=str(scratch/f'race-{calls}.sqlite');o['budget'].update(calls=calls,output_bytes=limit)
 requests=[req([event('remember',['12345678']),event('derive',[{'event':0}],f'derive{i}')],o,finish=False) for i in range(2)]
 ps=[subprocess.Popen([str(driver)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in requests]
 for p,r in zip(ps,requests):p.stdin.write(json.dumps(r));p.stdin.close();p.stdin=None
 rr=[]
 for p,r in zip(ps,requests):
  out,err=p.communicate(timeout=30);R.append({'request':r,'pid':p.pid,'rc':p.returncode,'stdout':out,'stderr':err});rr.append(json.loads(out))
 ck('budgetrace/'+str(calls),sorted('complete' if r['status']=='complete' else r['code'] for r in rr),sorted(['complete',error]));ck('budget-intents/'+str(calls),rows(o['store'],'select count(*) from g_intents'),[(calls,)]);ck('budget-commits/'+str(calls),rows(o['store'],"select count(*) from g_events where op='derive'"),[(1,)])
# Canceled children stay canceled; child handle cannot be consumed twice; unjoined checkpoint fails.
base=[event('remember',['child-evidence']),event('spawn_derive',[{'event':0}]),event('cancel_child',[{'event':1}])]
r=call(req(base));ck('cancel-first',r.get('status'),'complete');before=rows(opts['store'],'select count(*) from g_intents');ck('cancel-replay',call(req(base)).get('status'),'complete');ck('cancel-no-new-intent',rows(opts['store'],'select count(*) from g_intents'),before);ck('cancel-persisted',rows(opts['store'],'select state from g_children'),[('cancelled',)]);ck('double-consume',call(req(base+[event('await_derive',[{'event':1}],'second')])).get('code'),'E_CHILD_CONSUMED')
o=copy.deepcopy(opts);o['store']=str(scratch/'unjoined.sqlite');ck('unjoined',call(req(base[:2]+[event('checkpoint',[])],o)).get('code'),'E_CHILD_UNJOINED');ck('no-checkpoint',rows(o['store'],"select count(*) from g_events where op='checkpoint'"),[(0,)])
# Actual paused compiled child probes corrected to the reference host API: CLI has no child-grants flag.
droot=pathlib.Path((OUT/'durable-scratch.txt').read_text());program=load(droot/'audit.prm',intrinsics=runtime_intrinsics());caps=Capabilities(**json.loads((droot/'caps.json').read_text()))
for denied in [False,True]:
 cg={e:['*'] for e in effects};cg['model.call']=['*'] if denied else []
 try:r=execute_general(program,{'text':'child'},droot/f'child-{denied}.sqlite','r',caps,entry='child',child_grants=cg)
 except Diagnostic as e:r={'code':e.code}
 ck('corrected-child-terminal/'+str(denied),r.get('result') if denied else r.get('code'),{'$type':'Outcome<Artifact<Text>>','tag':'Err','values':['E_PERMISSION']} if denied else 'E_PERMISSION')
# Receipt truth boundary: after-intent native process death, operator confirmation preserves provider uncertainty.
db=droot/'after_intent.sqlite';info=call({'action':'inspect','store':str(db),'run_id':'r'});address=info['uncertain'][0];intent=json.loads(info['intents'][0]['identity']);text='operator-observed';receipt={'receipt_id':'scrutiny-receipt','intent':intent,'text':text,'evidence':{'kind':'operator-observation','authority':'independent-validation-fixture','statement':'Synthetic local observation; not provider verification','observed_output_sha256':hashlib.sha256(text.encode()).hexdigest()}}
baseq={'store':str(db),'run_id':'r','address':address,'receipt':receipt};ck('no-verifier',call(dict(baseq,action='reconcile-without-verifier')).get('code'),'E_RECEIPT_UNVERIFIED');r=call(dict(baseq,action='reconcile'));ck('operator-not-provider',r.get('provider_verified'),False);ck('operator-uncertainty',call({'action':'inspect','store':str(db),'run_id':'r'})['provider_uncertain'],[address]);ck('receipt-reuse',call(dict(baseq,action='reconcile')).get('code'),'E_RECEIPT_REUSE')
# Missing artifact recovery produces explicit Outcome and forged receipt rejects.
o=copy.deepcopy(opts);o['store']=str(scratch/'recover.sqlite');q=req([event('recover',[{'$opaque':'Recovery<Text>','id':'sha256:'+'0'*64}])],o,finish=False);ck('missing-recovery',call(q).get('result'),{'$type':'Outcome<Artifact<Text>>','tag':'Err','values':['E_SOURCE_MISSING']})
with sqlite3.connect(o['store']) as db:db.execute("update g_events set result='false' where op='recover'")
ck('forged-recovery-receipt',call(q).get('code'),'E_JOURNAL')
print(json.dumps({'checks':len(C),'failed':[c for c in C if not c['passed']]}))
