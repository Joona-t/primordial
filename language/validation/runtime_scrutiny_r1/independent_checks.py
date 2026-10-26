"""Bounded independent reference-runtime checks. All stores and processes are local fixtures."""
import sys,os,json,tempfile,subprocess,sqlite3,hashlib,tarfile,io,copy
from pathlib import Path
BASE=Path(__file__).resolve().parents[3]
LANG=BASE/'language'
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(LANG))
from primordial.general import check_source,load
from primordial.frontend import Diagnostic
from primordial.capabilities import Capabilities
from primordial.concurrency import Budget
from primordial.providers import OfflineProvider,LocalCLIProvider
import primordial.general_runtime as gr
from primordial.runtime import digest
ROOT=Path(tempfile.mkdtemp(prefix='runtime-scrutiny-independent-'))
ENV=dict(os.environ,PYTHONPATH=str(LANG))
log={}
def checked(src):return check_source(src,intrinsics=gr.runtime_intrinsics())
def code(fn,expected):
 try:fn()
 except Diagnostic as e:
  assert e.code==expected,(e.code,expected)
  return e.code
 raise AssertionError('Expected '+expected)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def cli(argv,env=ENV,cwd=ROOT):
 p=subprocess.run([sys.executable,'-m','primordial',*map(str,argv)],env=env,cwd=cwd,capture_output=True,text=True,timeout=15)
 assert not p.stderr,(p.returncode,p.stderr)
 return p.returncode,json.loads(p.stdout)

# A new store actually produced by detached baseline source, not the implementation's SQL fixture.
archive=subprocess.check_output(['git','archive','5e709ec','language'],cwd=BASE)
baseline=ROOT/'baseline';baseline.mkdir()
with tarfile.open(fileobj=io.BytesIO(archive)) as tf:tf.extractall(baseline,filter='data')
legacy='task legacy effects [store.write, store.read, outbox.write] { let a=remember("independent baseline"); checkpoint; let r=publish(a); return r; }'
source=ROOT/'legacy.prm';source.write_text(legacy);db=ROOT/'legacy.sqlite'
args=['run',source,'--store',db,'--run-id','legacy','--allow','store.write,store.read,outbox.write','--json']
a=cli(args,env=dict(os.environ,PYTHONPATH=str(baseline/'language')),cwd=baseline)
assert a[0]==0 and a[1]['status']=='paused',a
c=sqlite3.connect(db);before_identity=c.execute('select * from runs').fetchall();(OUT/'independent-baseline.sql').write_text('\n'.join(c.iterdump()));c.close()
b=cli(args);c=sqlite3.connect(db);after_identity=c.execute('select * from runs').fetchall();outbox=c.execute('select count(*) from outbox').fetchone()[0];c.close()
assert b[0]==0 and b[1]['status']=='complete' and outbox==1 and before_identity==after_identity
log['legacy']={'baseline':subprocess.check_output(['git','rev-parse','5e709ec'],cwd=BASE,text=True).strip(),'created':a,'resumed':b,'unchanged_identity':before_identity,'outbox':outbox}

# Imported module, input, adapter, and semantic identity reject without byte mutation.
package=ROOT/'package';package.mkdir()
main=package/'main.prm';module=package/'lib.prm'
main.write_text('module main; import lib; task main(n:I64)->I64 effects[]{return lib::f(n);}')
module.write_text('module lib; fn f(n:I64)->I64{return n+1;}')
p=load(main,intrinsics=gr.runtime_intrinsics());db=ROOT/'identity.sqlite';caps=Capabilities()
assert gr.execute_general(p,{'n':4},db,'identity',caps)['result']==5
before=sha(db);errors={}
errors['input']=code(lambda:gr.execute_general(p,{'n':5},db,'identity',caps),'E_RUN_MISMATCH')
other=OfflineProvider();other.identity='changed-adapter'
errors['adapter']=code(lambda:gr.execute_general(p,{'n':4},db,'identity',caps,adapter=other),'E_RUN_MISMATCH')
module.write_text('module lib; fn f(n:I64)->I64{return n+2;}')
errors['module']=code(lambda:gr.execute_general(load(main,intrinsics=gr.runtime_intrinsics()),{'n':4},db,'identity',caps),'E_RUN_MISMATCH')
old=gr.SEMANTICS;gr.SEMANTICS='audit-future-semantics'
try:errors['semantics']=code(lambda:gr.execute_general(p,{'n':4},db,'identity',caps),'E_RUN_MISMATCH')
finally:gr.SEMANTICS=old
assert sha(db)==before
log['identity']={'errors':errors,'db_sha256_unchanged':before}

# Actual deaths during repeated/branched publication; expected final exactly 4 receipts/actions.
source='''module main;
task emit(n:I64)->I64 effects [store.write,store.read,outbox.write] {
 return if n==0 {return 0;} else {let a=remember("branch");let r=publish(a);return emit(n-1)+1;};
}
task main(n:I64)->I64 effects [store.write,store.read,outbox.write] {return emit(n);}
'''
p=checked(source);caps=Capabilities.unrestricted_names(['store.write','store.read','outbox.write']);rows=[]
for phase in ['before_commit','after_commit']:
 db=ROOT/(phase+'.sqlite')
 script=f'''import os\nfrom primordial.general import check_source\nfrom primordial.general_runtime import *\nsource={source!r}\ncounter=0\ndef fault(phase,address):\n global counter\n if phase=={phase!r} and 'main:{source.index('publish(')}:' in address:\n  counter+=1\n  if counter==2:os._exit(71)\nexecute_general(check_source(source,intrinsics=runtime_intrinsics()),{{'n':4}},{str(db)!r},'repeat',Capabilities.unrestricted_names(['store.write','store.read','outbox.write']),fault=fault)\n'''
 crash=subprocess.run([sys.executable,'-c',script],env=ENV,cwd=ROOT,capture_output=True,text=True,timeout=10)
 assert crash.returncode==71,crash.stderr
 previous=len(gr.inspect_general(db,'repeat')['outbox']);assert previous==(1 if phase=='before_commit' else 2)
 result=gr.execute_general(p,{'n':4},db,'repeat',caps)
 state=gr.inspect_general(db,'repeat')
 assert result['result']==4 and len(state['outbox'])==4 and len({r['address'] for r in state['outbox']})==4
 code(lambda:gr.execute_general(p,{'n':3},db,'repeat',caps),'E_RUN_MISMATCH')
 assert len(gr.inspect_general(db,'repeat')['outbox'])==4
 rows.append({'phase':phase,'child_exit':71,'before_resume_outbox':previous,'after_resume_outbox':4,'unique_addresses':4,'changed_input':'E_RUN_MISMATCH'})
log['replay']=rows

# Real fixture subprocess launch observes committed intent and sanitized environment/stdin/cwd.
source='module main; task main()->Artifact<Text> effects [store.write,store.read,model.call]{let a=remember("stdin sentinel");return derive(a);}'
p=checked(source);caps=Capabilities.unrestricted_names(['store.write','store.read','model.call'])
db=ROOT/'provider.sqlite';observation=ROOT/'launch.json'
script='''import os,sys,json,sqlite3
c=sqlite3.connect(sys.argv[1]);count=c.execute('select count(*) from g_intents').fetchone()[0];c.close()
report={'intent_count':count,'stdin':sys.stdin.read(),'cwd_empty':not os.listdir('.'),'forbidden_env':[k for k in os.environ if k in ['ANTHROPIC_API_KEY','OPENAI_API_KEY','CLAUDE_CODE_OAUTH_TOKEN','PYTHONPATH','NODE_OPTIONS']]}
open(sys.argv[2],'w').write(json.dumps(report));print(json.dumps({'result':'local fixture answer'}))
'''
provider=LocalCLIProvider([sys.executable,'-c',script,str(db),str(observation)],identity='independent-local-fixture')
prior={k:os.environ.get(k) for k in ['ANTHROPIC_API_KEY','OPENAI_API_KEY','CLAUDE_CODE_OAUTH_TOKEN','NODE_OPTIONS']}
for k in prior:os.environ[k]='synthetic-test-only'
try:gr.execute_general(p,{},db,'provider',caps,adapter=provider)
finally:
 for k,v in prior.items():
  if v is None:os.environ.pop(k,None)
  else:os.environ[k]=v
observed=json.loads(observation.read_text());assert observed=={'intent_count':1,'stdin':'stdin sentinel','cwd_empty':True,'forbidden_env':[]},observed
log['provider_launch']=observed
configured=LocalCLIProvider.claude();argv=list(configured.argv)
assert '--safe-mode' in argv and '--restricted' in argv and argv[argv.index('--tools')+1]=='' and '--dangerously-skip-permissions' not in argv
log['provider_configuration']={'argv':argv,'identity':configured.identity,'supports_idempotency':configured.supports_idempotency,'supports_reconciliation':configured.supports_reconciliation,'help_evidence':'claude-help.txt','live_invoked':False}

# Preserve response-loss uncertainty, reject every mismatched intent field and receipt reuse, then explicitly attest.
db=ROOT/'receipt.sqlite'
def lost(phase,address):
 if phase=='after_response':raise RuntimeError('local observed response lost')
provider=OfflineProvider()
code(lambda:gr.execute_general(p,{},db,'receipt',caps,adapter=provider,fault=lost),'E_EFFECT_UNCERTAIN')
state=gr.inspect_general(db,'receipt');intent=json.loads(state['intents'][0]['identity']);address=intent['address']
receipt={'receipt_id':'independent-attestation','intent':intent,'text':'stdin sentinel','evidence':{'kind':'operator-observation','authority':'independent local fixture observer','statement':'Observed exact offline fixture output','observed_output_sha256':digest('stdin sentinel')}}
code(lambda:gr.execute_general(p,{},db,'receipt',caps,adapter=provider),'E_EFFECT_UNCERTAIN')
negative={}
for field in intent:
 bad=copy.deepcopy(receipt);bad['intent'][field]='wrong'
 negative[field]=code(lambda:gr.reconcile(db,'receipt',address,bad,verify_receipt=gr.verify_operator_attestation),'E_RECEIPT_IDENTITY')
code(lambda:gr.reconcile(db,'receipt',address,receipt),'E_RECONCILE_UNSUPPORTED')
result=gr.reconcile(db,'receipt',address,receipt,verify_receipt=gr.verify_operator_attestation)
code(lambda:gr.reconcile(db,'receipt',address,receipt,verify_receipt=gr.verify_operator_attestation),'E_RECEIPT_REUSE')
state=gr.inspect_general(db,'receipt');assert len(state['intents'])==1 and state['uncertain']==[] and state['provider_uncertain']==[address]
assert gr.execute_general(p,{},db,'receipt',caps,adapter=provider)['status']=='complete'
log['reconcile']={'negative_fields':negative,'status':result['status'],'immutable_intents':len(state['intents']),'provider_uncertain':state['provider_uncertain'],'new_launch_required':False}

# Full ancestor closure failure on mailbox receive with correctly hashed but dangling child artifact.
send='module main; task main()->I64 effects[store.write,store.read,model.call,mailbox.send]{let a=remember("ancestor");let b=derive(a);return mailbox_send("audit","id",b,0);}'
recv='module main; task main()->Outcome<Artifact<Text>> effects[store.read,mailbox.receive]{return mailbox_receive("audit",1);}'
caps=Capabilities({e:['default'] for e in ['store.write','store.read','model.call']}|{'mailbox.send':['audit'],'mailbox.receive':['audit']},mailboxes={'audit':1})
db=ROOT/'lineage.sqlite';gr.execute_general(checked(send),{},db,'send',caps)
c=sqlite3.connect(db);row=c.execute('select artifact from g_messages').fetchone()[0];body=json.loads(c.execute('select body from artifacts where id=?',(row,)).fetchone()[0]);assert body['sources'];c.execute('delete from artifacts where id=?',(body['sources'][0],));c.commit();c.close()
error=code(lambda:gr.execute_general(checked(recv),{},db,'receive',caps),'E_SOURCE_MISSING')
c=sqlite3.connect(db);consumed=c.execute('select consumed from g_messages').fetchone()[0];c.close();assert consumed==0
log['mailbox_lineage']={'error':error,'consumed':consumed,'artifact_id':row,'deleted_ancestor':body['sources'][0]}
(OUT/'independent_checks.json').write_text(json.dumps(log,indent=2))
print(json.dumps({'status':'all bounded independent checks passed','sections':list(log),'root':str(ROOT)},indent=2))
