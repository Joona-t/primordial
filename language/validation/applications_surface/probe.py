import os,sys,json,subprocess,sqlite3,hashlib,pathlib,traceback,time
O=pathlib.Path(__file__).parent;R=O.parents[2];AP=R/'language/apps';ENV=dict(os.environ,PYTHONPATH=str(R/'language'));CAP=AP/'fixtures/capabilities.json'
commands=[];checks=[]
def save():
 (O/'commands.json').write_text(json.dumps(commands,indent=2));(O/'results.json').write_text(json.dumps(checks,indent=2))
def eq(label,actual,expected):
 checks.append({'label':label,'actual':actual,'expected':expected,'passed':actual==expected});save()
def cli(label,app,inputs,db=None,run=None,entry='main',code=None,cap=CAP):
 f=O/(label+'.json');f.write_text(json.dumps(inputs))
 path=AP/(app+'.prm') if isinstance(app,str) else app
 args=[sys.executable,'-m','primordial','run',str(path),'--input-file',str(f),'--entry',entry,'--fuel','5000000','--json']
 if db:args+=['--store',str(db),'--run-id',run,'--capabilities',str(cap)]
 p=subprocess.run(args,cwd=R,env=ENV,capture_output=True,text=True,timeout=35)
 try:b=json.loads(p.stdout)
 except Exception:b={}
 commands.append(dict(label=label,args=args,exit=p.returncode,stdout=p.stdout,stderr=p.stderr));save()
 eq(label+'_exit',p.returncode,1 if code else 0)
 if code:eq(label+'_diagnostic',b.get('diagnostic',{}).get('code'),code)
 return b
def val(b):return b.get('result',b.get('value'))
def finish(label,app,inp,db,run,entry='main',cap=CAP):
 statuses=[]
 for n in range(4):
  b=cli(label+'_'+str(n),app,inp,db,run,entry,cap=cap);statuses.append(b.get('status'))
  if b.get('status')!='paused':return val(b),statuses
 raise RuntimeError('More than documented checkpoints')
def rec(typ,**fields):return {'$type':typ,'fields':fields}
def union(typ,tag,*v):return {'$type':typ,'tag':tag,'values':list(v)}
def ok(typ,value):return union('Outcome<'+typ+'>','Ok',value)
def err(typ,message):return union('Outcome<'+typ+'>','Err',message)
def doc(id,text):return rec('indexer::Document',id=id,text=text)
def req(tag,n=None):return union('inventory::Request',tag,*([] if n is None else [n]))
def query(db,sql,args=()):
 with sqlite3.connect(db) as c:return [list(x) for x in c.execute(sql,args)]
def mutate(db,sql,args=()):
 with sqlite3.connect(db) as c:c.execute(sql,args)
def snap(db):return query(db,'select value,version from g_state')
def outbox(db):return query(db,'select text from g_outbox order by rowid')
def fresh(name):
 p=O/(name+'.sqlite')
 if p.exists():raise RuntimeError('Audit store already exists: '+str(p))
 return p

def index_expected(ds,posts,queries):
 return ok('indexer::Index',rec('indexer::Index',documents=ds,postings=[rec('indexer::Posting',term=t,documents=ids) for t,ids in posts],queries=[rec('indexer::QueryResult',term=t,documents=ids) for t,ids in queries]))
def indexer():
 docs=[doc('z','old'),doc('a','red red\t🜃'),doc('m','')]
 edits=[union('indexer::Edit','Upsert',doc('z','red Blue')),union('indexer::Edit','Delete','a'),union('indexer::Edit','Upsert',doc('a','red\u00a0blue 🜃')),union('indexer::Edit','Upsert',doc('z','Blue Blue\n🜃'))]
 ins={'documents':docs,'edits':edits,'queries':['Blue','red','🜃','red\u00a0blue','blue','']}
 expected=index_expected([doc('z','Blue Blue\n🜃'),doc('m',''),doc('a','red\u00a0blue 🜃')],[('Blue',['z']),('🜃',['z','a']),('red\u00a0blue',['a'])],[('Blue',['z']),('red',[]),('🜃',['z','a']),('red\u00a0blue',['a']),('blue',[]),('',[])])
 for n in range(2):eq('index_order_restart_'+str(n),val(cli('index_order_'+str(n),'indexer',ins)),expected)
 ins={'documents':[doc('one','a\ta\nb\rc\vd\fe A!')],'edits':[],'queries':['a','A!','A']}
 expected=index_expected(ins['documents'],[(x,['one']) for x in ['a','b','c','d','e','A!']],[('a',['one']),('A!',['one']),('A',[])])
 eq('index_ascii_unicode_punctuation',val(cli('index_whitespace','indexer',ins)),expected)
 eq('index_empty',val(cli('index_empty','indexer',{'documents':[],'edits':[],'queries':['x']})),index_expected([],[],[('x',[])]))
 for label,ds,es,message in [('duplicate',[doc('x','a'),doc('x','b')],[],'document ids must be nonempty and unique'),('empty_id',[doc('','a')],[],'document ids must be nonempty and unique'),('missing_delete',[doc('x','a')],[union('indexer::Edit','Upsert',doc('x','new')),union('indexer::Edit','Delete','absent')],'missing document id'),('empty_upsert',[],[union('indexer::Edit','Upsert',doc('','x'))],'empty document id')]:
  eq('index_failure_'+label,val(cli('index_bad_'+label,'indexer',{'documents':ds,'edits':es,'queries':[]})),err('indexer::Index',message))
 cli('index_schema','indexer',{'documents':[rec('indexer::Document',id='x',text=True)],'edits':[],'queries':[]},code='E_INPUT_TYPE')
 ds=[doc('d'+str(i),'shared shared') for i in range(256)];ids=['d'+str(i) for i in range(256)]
 eq('index_256',val(cli('index_large','indexer',{'documents':ds,'edits':[],'queries':['shared']})),index_expected(ds,[('shared',ids)],[('shared',ids)]))

def inventory():
 db=fresh('inventory')
 def inp(version,tag,n=None,key='warehouse'):return {'key':key,'expected':version,'request':req(tag,n)}
 x,s=finish('inventory_initial','inventory',inp(0,'Read'),db,'initial');eq('inventory_initial',x,ok('inventory::Snapshot',rec('inventory::Snapshot',key='warehouse',stock=0,version=0,operation='read')))
 x,s=finish('inventory_add','inventory',inp(0,'Add',19),db,'add');eq('inventory_add_checkpoints',s,['paused','complete']);eq('inventory_add_state',snap(db),[['19',1]])
 x2,s=finish('inventory_add_replay','inventory',inp(0,'Add',19),db,'add');eq('inventory_replay_result',x2,x);eq('inventory_replay_count',query(db,"select count(*) from g_events where op='state_put'"),[[1]])
 x,s=finish('inventory_reserve','inventory',inp(1,'Reserve',7),db,'reserve');eq('inventory_reserve',x,ok('inventory::Snapshot',rec('inventory::Snapshot',key='warehouse',stock=12,version=2,operation='reserve')))
 for name,i,msg in [('stale',inp(1,'Add',3),'version conflict'),('zero',inp(2,'Add',0),'quantity must be positive'),('negative',inp(2,'Reserve',-2),'quantity must be positive'),('too_many',inp(2,'Reserve',13),'insufficient stock'),('overflow',inp(2,'Add',2**63-1),'integer overflow'),('invalid_version',inp(-1,'Read'),'invalid request identity or version')]:
  x,s=finish('inventory_'+name,'inventory',i,db,name);eq('inventory_domain_'+name,x,err('inventory::Snapshot',msg))
 eq('inventory_failures_no_write',snap(db),[['12',2]])
 cli('inventory_changed_input','inventory',inp(2,'Add',19),db,'add',code='E_RUN_MISMATCH')
 cli('inventory_type','inventory',inp(2,'Add',True),db,'wrongtype',code='E_INPUT_TYPE')
 cli('inventory_scope','inventory',inp(0,'Add',1,'outside'),db,'scope',code='E_PERMISSION')
 mutate(db,"update g_state set value='bad stock' where key='warehouse'")
 x,s=finish('inventory_corrupt','inventory',inp(2,'Read'),db,'corrupt');eq('inventory_corrupt',x,err('inventory::Snapshot','invalid stored stock'))

def enqueue(label,db,id,payload,operation='sum',expected=0,run=None,cap=CAP):
 inp={'queue':'jobs','id':id,'operation':operation,'payload':payload,'expected':expected}
 return cli(label,'worker',inp,db,run or label,'enqueue',cap=cap)
def worker():
 for label,payload,op,status,text in [('signed','14,-9,0,-0,3','sum','complete','signed:8'),('count','\tα\r🜃\vα\fX Y','count','complete','count:5'),('empty','','sum','complete','empty:0'),('badnum','2,+3','sum','rejected','error:Invalid I64 text'),('leading','01','sum','rejected','error:Invalid I64 text'),('overflow','9223372036854775807,1,-1','sum','rejected','error:integer overflow')]:
  db=fresh('worker_'+label);eq(label+'_enqueued',val(enqueue('enqueue_'+label,db,label,payload,op)),ok('I64',0))
  result,st=finish('worker_'+label,'worker',{'queue':'jobs','expected':1},db,'work');eq(label+'_checkpoints',st,['paused','paused','complete'])
  f=result['values'][0]['fields'];eq(label+'_receipt',[f['job'],f['status']],[label,status]);eq(label+'_outbox',outbox(db),[[text]])
  eq(label+'_source_pair',f['source']['id'],query(db,'select artifact from g_messages')[0][0]);eq(label+'_output_pair',f['output']['id'],query(db,'select artifact from g_outbox')[0][0])
  for field in ['source','output']:eq(label+'_'+field+'_root',json.loads(query(db,'select body from artifacts where id=?',(f[field]['id'],))[0][0])['sources'],[])
  replay,_=finish('worker_replay_'+label,'worker',{'queue':'jobs','expected':1},db,'work');eq(label+'_replay',replay,result);eq(label+'_once',query(db,"select op,count(*) from g_events where op in ('mailbox_receive','publish') group by op"),[['mailbox_receive',1],['publish',1]])
  empty,_=finish('worker_empty_'+label,'worker',{'queue':'jobs','expected':2},db,'empty');eq(label+'_empty',empty,err('worker::WorkReceipt','E_MAILBOX_EMPTY'))
 db=fresh('worker_duplicates');cap=O/'capacity1.json';c=json.loads(CAP.read_text());c['mailboxes']['jobs']=1;cap.write_text(json.dumps(c))
 enqueue('dup_first',db,'z-id','8',cap=cap);eq('dup_same',val(enqueue('dup_second',db,'z-id','8',cap=cap)),ok('I64',0))
 ins={'queue':'jobs','id':'z-id','operation':'sum','payload':'9','expected':0};cli('dup_conflict','worker',ins,db,'conflict','enqueue',code='E_MESSAGE_CONFLICT',cap=cap)
 ins={'queue':'jobs','id':'a-id','operation':'sum','payload':'4','expected':1};cli('dup_capacity','worker',ins,db,'capacity','enqueue',code='E_BACKPRESSURE',cap=cap)
 cli('dup_stale','worker',{'queue':'jobs','expected':0},db,'stale',code='E_VERSION_CONFLICT',cap=cap)
 finish('dup_work','worker',{'queue':'jobs','expected':1},db,'work',cap=cap)
 eq('dup_after_consumed',val(enqueue('dup_after',db,'z-id','8',cap=cap)),ok('I64',0));eq('dup_version',query(db,'select version from g_mailboxes'),[[2]])
 cli('worker_changed_input','worker',{'queue':'jobs','expected':2},db,'work',code='E_RUN_MISMATCH',cap=cap)
 db=fresh('worker_invalid')
 for i,(id,op,payload,msg) in enumerate([('','sum','1','invalid job input'),('x\ny','sum','1','invalid job input'),('x','unknown','1','unsupported operation'),('x','sum','1\n2','invalid job input')]):eq('invalid_enqueue_'+str(i),val(enqueue('invalid_'+str(i),db,id,payload,op)),err('I64',msg))
 eq('invalid_no_messages',query(db,'select count(*) from g_messages'),[[0]]);eq('invalid_no_artifacts',query(db,'select count(*) from artifacts'),[[0]])
 db=fresh('worker_corrupt');enqueue('corrupt_enqueue',db,'c','3,4');cli('corrupt_receive','worker',{'queue':'jobs','expected':1},db,'work')
 ref=query(db,'select artifact from g_messages')[0][0];mutate(db,'update artifacts set body=? where id=?',(json.dumps({'text':'tampered','sources':[]}),ref))
 cli('corrupt_replay','worker',{'queue':'jobs','expected':1},db,'work',code='E_INTEGRITY');eq('corrupt_no_publication',outbox(db),[])
 # A distinct trusted producer creates a well-typed but malformed envelope through the real CLI.
 p=O/'malformed_producer.prm';p.write_text('module producer; task main()->I64 effects[store.write,store.read,mailbox.send]{let a=remember("broken envelope");return mailbox_send("jobs","raw",a,0);}')
 db=fresh('worker_malformed');cli('malformed_produce',p,{},db,'produce');x,_=finish('malformed_work','worker',{'queue':'jobs','expected':1},db,'work');eq('malformed_receipt',[x['values'][0]['fields']['job'],x['values'][0]['fields']['status']],['unparsed','rejected']);eq('malformed_publication',outbox(db),[['error:invalid job envelope']])
 # Insertion order, not lexical order, controls the next job.
 db=fresh('worker_order');enqueue('order_z',db,'z','2',expected=0);enqueue('order_a',db,'a','5',expected=1)
 for run,version,job in [('first',2,'z'),('second',3,'a')]:
  x,_=finish('order_'+run,'worker',{'queue':'jobs','expected':version},db,run);eq('order_'+run,x['values'][0]['fields']['job'],job)
 eq('order_outputs',outbox(db),[['z:2'],['a:5']])

if __name__=='__main__':
 for name,fn in [('indexer',indexer),('inventory',inventory),('worker',worker)]:
  try:fn()
  except Exception as e:checks.append(dict(label=name+'_harness_exception',passed=False,error=repr(e),trace=traceback.format_exc()));save()
 print(json.dumps({'checks':len(checks),'passed':sum(x['passed'] for x in checks),'failures':[x for x in checks if not x['passed']]},indent=2))
