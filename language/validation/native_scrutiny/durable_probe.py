import os,sys,json,subprocess,pathlib,tempfile,sqlite3,hashlib,concurrent.futures
OUT=pathlib.Path(__file__).parent;ROOT=OUT.parents[2];sys.path.insert(0,str(ROOT/'language'))
os.environ['PYTHONPATH']=str(ROOT/'language');os.environ['PRIMORDIAL_CARGO_TARGET_DIR']='/private/tmp/primordial-native-readiness/target'
from primordial.general import load
from primordial.general_runtime import runtime_intrinsics
R=[];C=[]
def save():(OUT/'durable-results.json').write_text(json.dumps({'checks':C,'commands':R},indent=2))
def ck(n,g,w):C.append({'name':n,'got':g,'expected':w,'passed':g==w});save()
def command(args,native=False):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=180,env={**os.environ,**({'PATH':'/nonexistent'} if native else {})});r={'argv':list(map(str,args)),'rc':p.returncode,'stdout':p.stdout,'stderr':p.stderr};R.append(r);save()
 try:j=json.loads(p.stdout)
 except:j={'exit':p.returncode}
 return j
scratch=pathlib.Path(tempfile.mkdtemp(prefix='native-scrutiny-durable-',dir='/private/tmp'));(OUT/'durable-scratch.txt').write_text(str(scratch))
source='''module audit;
task flow(text:Text)->Text effects[store.read,store.write,model.call,outbox.write]{let a=remember(text);let p=checkpoint();let b=derive(a);let r=compact(b);let got=recover(r);let alias=artifact_text(b);let receipt=publish(b);let q=checkpoint();return match got{Ok(x)=>text_concat(alias,artifact_text(x)),Err(e)=>e};}
task cas(key:Text,text:Text,v:I64)->I64 effects[state.write]{return state_put(key,text,v);}
task read(key:Text)->Outcome<Text> effects[state.read]{let v=state_version(key);return state_get(key);}
task send(id:Text,text:Text,v:I64)->I64 effects[store.read,store.write,mailbox.send]{let a=remember(text);return mailbox_send("box",id,a,v);}
task receive(v:I64)->Outcome<Text> effects[store.read,mailbox.receive]{let got=mailbox_receive("box",v);let p=checkpoint();return match got{Ok(a)=>Ok<Text>(artifact_text(a)),Err(e)=>Err<Text>(e)};}
task version()->I64 effects[mailbox.read]{return mailbox_version("box");}
task child(text:Text)->Outcome<Artifact<Text>> effects[store.read,store.write,model.call,task.spawn,task.join]{let a=remember(text);let c=spawn_derive(a);let r=await_derive(c);let p=checkpoint();return r;}
task cancel(text:Text)->Unit effects[store.read,store.write,model.call,task.spawn,task.cancel]{let a=remember(text);let c=spawn_derive(a);return cancel_child(c);}
task file(name:Text)->Outcome<Text> effects[file.read]{return read_text(name);}
'''
p=scratch/'audit.prm';p.write_text(source);(OUT/'audit.prm').write_text(source);binary=scratch/'audit'
command([sys.executable,'-m','primordial','compile',p,'--output',binary,'--emit-rust',OUT/'audit.rs','--json'])
if not binary.exists():sys.exit(1)
effects=['store.read','store.write','model.call','outbox.write','state.read','state.write','mailbox.read','mailbox.send','mailbox.receive','task.spawn','task.join','task.cancel','file.read']
caps={'grants':{e:['*'] for e in effects},'mailboxes':{'box':1},'root':str(scratch),'files':{'good':'good.txt','escape':'../outside.txt','link':'link.txt'}}
(scratch/'good.txt').write_text('naïve🜂\n');(scratch/'link.txt').symlink_to('/etc/hosts');cp=scratch/'caps.json';cp.write_text(json.dumps(caps))
def run(engine,entry,inputs,db,runid='r',extra=()):
 args=([binary] if engine=='native' else [sys.executable,'-m','primordial','run',p])+['--entry',entry,'--inputs',json.dumps(inputs),'--store',db,'--run-id',runid,'--capabilities',cp,*extra,'--json'];return command(args,engine=='native')
def rows(db,sql):
 with sqlite3.connect(db) as c:return c.execute(sql).fetchall()
def code(r):return r.get('diagnostic',{}).get('code')
text='A🜂é'*110
for first,second in [('native','reference'),('reference','native')]:
 db=scratch/(first+'.sqlite');inp={'text':text}
 ck(first+'/firstpause',run(first,'flow',inp,db).get('status'),'paused')
 ck(first+'/secondpause',run(second,'flow',inp,db).get('status'),'paused')
 for en in [first,second]:ck(first+'/complete/'+en,run(en,'flow',inp,db).get('result'),text[:240]*2)
 ck(first+'/once',rows(db,'select (select count(*) from g_intents),(select count(*) from g_outbox),(select count(*) from artifacts)'),[(1,1,2)])
 before=rows(db,'select * from g_events');ck(first+'/identity',code(run(second,'flow',{'text':'changed'},db)),'E_RUN_MISMATCH');ck(first+'/unchanged',rows(db,'select * from g_events'),before)
 altered=json.loads(json.dumps(caps));altered['grants']['store.read']=[];cp.write_text(json.dumps(altered));ck(first+'/currentrevocation',code(run(second,'flow',inp,db)),'E_PERMISSION');cp.write_text(json.dumps(caps))
 with sqlite3.connect(db) as c:c.execute("update artifacts set body='{}' where id=(select source from g_outbox limit 1)") if False else None
 # Break the ancestor body while leaving its original content address.
 with sqlite3.connect(db) as c:
  aid,body=c.execute('select id,body from artifacts').fetchall()[0];oldbody=body;c.execute('update artifacts set body=? where id=?',('{"text":"bad","sources":[]}',aid))
 ck(first+'/corruptancestor',code(run(second,'flow',inp,db)),'E_INTEGRITY')
 with sqlite3.connect(db) as c:c.execute('update artifacts set body=? where id=?',(oldbody,aid))
# Actual process termination with rollback/commit and uncertain external intent.
for phase,op,exitcode in [('before_commit','publish',71),('after_commit','publish',72),('after_intent','derive',73),('after_response','derive',74)]:
 db=scratch/(phase+'.sqlite');inp={'text':'fault🜂'};run('native','flow',inp,db)
 offset=source.index(op+'(',source.index('task flow'));address=f'entry:audit::flow/audit:{offset}:0'
 fault=scratch/(phase+'.json');fault.write_text(json.dumps({'phase':phase,'address':address,'exit_code':exitcode}))
 ck('fault/'+phase,run('native','flow',inp,db,extra=['--fault-config',fault]),{'exit':exitcode})
 ck('outbox/'+phase,rows(db,'select count(*) from g_outbox'),[(1 if phase=='after_commit' else 0,)])
 if op=='derive':
  for en in ['reference','native']:ck('uncertain/'+phase+'/'+en,code(run(en,'flow',inp,db)),'E_EFFECT_UNCERTAIN')
  ck('oneintent/'+phase,rows(db,'select count(*) from g_intents'),[(1,)])
 else:
  ck('resume/'+phase,run('reference','flow',inp,db).get('status'),'paused');ck('finish/'+phase,run('native','flow',inp,db).get('result'),'fault🜂'*2);ck('onepublication/'+phase,rows(db,'select count(*) from g_outbox'),[(1,)])
# Separate real processes competing on CAS, then exact durable outcome.
db=scratch/'cas.sqlite'
with concurrent.futures.ThreadPoolExecutor(2) as ex:
 futures=[ex.submit(run,en,'cas',{'key':'k','text':en,'v':0},db,en) for en in ['native','reference']];rr=[f.result() for f in futures]
ck('competing-cas',sorted('ok' if r.get('result')==1 else code(r) for r in rr),['E_VERSION_CONFLICT','ok']);ck('cas-version',rows(db,'select version from g_state'),[(1,)])
for en in ['native','reference']:
 ck('missingstate/'+en,run(en,'read',{'key':'missing'},db,'missing-'+en).get('result'),{'$type':'Outcome<Text>','tag':'Err','values':['E_STATE_MISSING']})
# Mailbox ordered history, dedup, conflict, capacity, recovery across engines.
db=scratch/'mail.sqlite';ck('send',run('native','send',{'id':'a','text':'first🜂','v':0},db,'send').get('result'),0)
ck('dedup',run('reference','send',{'id':'a','text':'first🜂','v':999},db,'dup').get('result'),0)
ck('conflict',code(run('native','send',{'id':'a','text':'other','v':1},db,'conflict')),'E_MESSAGE_CONFLICT')
ck('full',code(run('native','send',{'id':'b','text':'next','v':1},db,'full')),'E_BACKPRESSURE')
ck('stalereceive',code(run('reference','receive',{'v':0},db,'stale')),'E_VERSION_CONFLICT')
ck('receivepause',run('native','receive',{'v':1},db,'receive').get('status'),'paused');ck('receivereplay',run('reference','receive',{'v':1},db,'receive').get('result'),{'$type':'Outcome<Text>','tag':'Ok','values':['first🜂']})
ck('mailversion',run('native','version',{},db,'version').get('result'),2);ck('consumedonce',rows(db,'select consumed from g_messages'),[(1,)])
run('reference','receive',{'v':2},db,'empty');ck('emptyreplay',run('native','receive',{'v':2},db,'empty').get('result'),{'$type':'Outcome<Text>','tag':'Err','values':['E_MAILBOX_EMPTY']})
# Child denial remains terminal after authority expands; successful cached child re-admits current child grants.
for denied in [False,True]:
 db=scratch/f'child-{denied}.sqlite';child=scratch/'child.json';cg={e:['*'] for e in effects};cg['model.call']=[] if denied else ['*'];child.write_text(json.dumps(cg))
 ck('childpause'+str(denied),run('native','child',{'text':'child'},db,extra=['--child-grants',child]).get('status'),'paused')
 cg['model.call']=['*'] if denied else [];child.write_text(json.dumps(cg))
 r=run('reference','child',{'text':'child'},db,extra=['--child-grants',child]);ck('childterminal'+str(denied),r.get('result') if denied else code(r),{'$type':'Outcome<Artifact<Text>>','tag':'Err','values':['E_PERMISSION']} if denied else 'E_PERMISSION')
for en in ['native','reference']:
 for name,want in [('good',{'$type':'Outcome<Text>','tag':'Ok','values':['naïve🜂\n']}),('escape','E_SCOPE'),('link','E_SCOPE')]:
  r=run(en,'file',{'name':name},scratch/f'file-{en}-{name}.sqlite');ck('file/'+en+'/'+name,r.get('result') if name=='good' else code(r),want)
# Explicit finite host ceilings and invalid Unicode/nonfinite input boundaries.
for en in ['native','reference']:
 r=run(en,'cas',{'key':'large','text':'x','v':0},scratch/'large.sqlite','large',extra=['--fuel',str(2**100),'--max-calls',str(2**100),'--max-output-bytes',str(2**100)]);ck('large-ceiling/'+en,r.get('result'),1)
print(json.dumps({'checks':len(C),'failed':[x for x in C if not x['passed']],'scratch':str(scratch)}))
