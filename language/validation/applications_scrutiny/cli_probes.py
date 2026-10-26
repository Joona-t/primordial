import hashlib,json,os,pathlib,random,re,sqlite3,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[3];OUT=pathlib.Path(__file__).resolve().parent;APPS=ROOT/'language/apps';ENV=dict(os.environ,PYTHONPATH=str(ROOT/'language'));log=[]
def record(typ,**fields):return {'$type':typ,'fields':fields}
def variant(typ,tag,*values):return {'$type':typ,'tag':tag,'values':list(values)}
def doc(id,text):return record('indexer::Document',id=id,text=text)
def request(tag,*v):return variant('inventory::Request',tag,*v)
def observe(label,actual,want):
 ok=actual==want;log.append({'label':label,'actual':actual,'expected':want,'matched':ok});return ok
def query(db,sql,args=()):
 with sqlite3.connect(db) as c:return c.execute(sql,args).fetchall()
with tempfile.TemporaryDirectory(prefix='applications-cli-audit-') as td:
 td=pathlib.Path(td)
 def cli(label,app,inputs,db=None,run=None,entry='main',caps=None):
  inp=td/(label+'.json');inp.write_text(json.dumps(inputs));cmd=[sys.executable,'-m','primordial','run',str(APPS/(app+'.prm')),'--input-file',str(inp),'--entry',entry,'--json','--fuel','5000000']
  if db:cmd+=['--store',str(db),'--run-id',run,'--capabilities',str(caps or APPS/'fixtures/capabilities.json')]
  p=subprocess.run(cmd,cwd=td,env=ENV,capture_output=True,text=True,timeout=30)
  try:data=json.loads(p.stdout)
  except ValueError:data={}
  log.append({'label':label,'command':cmd,'inputs':inputs,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
  return p.returncode,data
 def finish(label,app,inputs,db,run,entry='main',caps=None):
  for i in range(4):
   code,r=cli(label+'_'+str(i),app,inputs,db,run,entry,caps)
   if code or r.get('status')=='complete':return code,r
  return -1,r
 def oracle(docs,edits,queries):
  rows={d['fields']['id']:d['fields']['text'] for d in docs}
  for e in edits:
   if e['tag']=='Delete':del rows[e['values'][0]]
   else:d=e['values'][0]['fields'];rows[d['id']]=d['text']
  posts={}
  for name,text in rows.items():
   for token in dict.fromkeys(x for x in re.split(r'[ \t\r\n\v\f]+',text) if x):posts.setdefault(token,[]).append(name)
  idx=record('indexer::Index',documents=[doc(k,v) for k,v in rows.items()],postings=[record('indexer::Posting',term=k,documents=v) for k,v in posts.items()],queries=[record('indexer::QueryResult',term=t,documents=posts.get(t,[])) for t in queries])
  return variant('Outcome<indexer::Index>','Ok',idx)
 index_cases=[([],[],['','absent']),([doc('z',''),doc('a',' A\tA\n🜂\rα\vβ\fA a! x\u00a0y é é ')],[],['A','a','🜂','x','x\u00a0y','é','é','']),([doc('z','old'),doc('a','keep'),doc('q','last')],[variant('indexer::Edit','Upsert',doc('a','new new')),variant('indexer::Edit','Delete','z'),variant('indexer::Edit','Upsert',doc('z','back')),variant('indexer::Edit','Delete','q')],['old','new','back'])]
 rng=random.Random(4927);vocab=['α','A','a!','🜂','one','two','x\u00a0y'];seps=[' ','\t','\r','\v','\f','\n']
 for n in [1,3,9,19]:
  docs=[doc('d'+str(i),''.join(rng.choice(vocab)+rng.choice(seps) for _ in range(5))) for i in range(n)]
  edits=[variant('indexer::Edit','Upsert',doc('d0','first α first')),variant('indexer::Edit','Upsert',doc('added','last α'))]
  index_cases.append((docs,edits,vocab+['missing']))
 index_cases.append(([doc('d'+str(i),'common') for i in range(257)],[],['common']))
 for i,(docs,edits,queries) in enumerate(index_cases):
  inputs={'documents':docs,'edits':edits,'queries':queries};code,r=cli('index_'+str(i),'indexer',inputs);observe('index_exact_'+str(i),(code,r.get('value')),(0,oracle(docs,edits,queries)))
  if i in [0,2]:code,again=cli('index_restart_'+str(i),'indexer',inputs);observe('index_deterministic_'+str(i),again,r)
 for i,(docs,edits,reason) in enumerate([([doc('','x')],[],'document ids must be nonempty and unique'),([doc('a','x'),doc('a','z')],[],'document ids must be nonempty and unique'),([],[variant('indexer::Edit','Delete','absent')],'missing document id'),([],[variant('indexer::Edit','Upsert',doc('','z'))],'empty document id'),([],[variant('indexer::Edit','Upsert',doc('x','ok')),variant('indexer::Edit','Delete','absent')],'missing document id')]):
  code,r=cli('index_invalid_'+str(i),'indexer',{'documents':docs,'edits':edits,'queries':[]});observe('index_rejection_'+str(i),(code,r.get('value')),(0,variant('Outcome<indexer::Index>','Err',reason)))
 for i,d in enumerate([record('wrong::Document',id='x',text='x'),record('indexer::Document',id='x',text=True),record('indexer::Document',id='x',text='x',extra='x')]):
  code,r=cli('schema_'+str(i),'indexer',{'documents':[d],'edits':[],'queries':[]});observe('schema_reject_'+str(i),(code,r.get('diagnostic',{}).get('code')),(1,'E_INPUT_TYPE'))
 # Stateful application exact domain behavior, response identity and no repeat writes.
 db=td/'inventory.sqlite';version=0;stock=0
 for i,(tag,amount) in enumerate([('Read',None),('Add',17),('Reserve',6),('Add',8),('Reserve',19),('Read',None)]):
  inputs={'key':'warehouse','expected':version,'request':request(tag,*([] if amount is None else [amount]))}
  code,r=finish('inventory_'+str(i),'inventory',inputs,db,'request-'+str(i))
  if tag!='Read':stock=stock+amount if tag=='Add' else stock-amount;version+=1
  expected=variant('Outcome<inventory::Snapshot>','Ok',record('inventory::Snapshot',key='warehouse',stock=stock,version=version,operation=tag.lower()))
  observe('inventory_exact_'+str(i),(code,r.get('result')),(0,expected));_,again=cli('inventory_replay_'+str(i),'inventory',inputs,db,'request-'+str(i));observe('inventory_replay_value_'+str(i),again,r)
 observe('inventory_one_write_each',query(db,'select value,version from g_state'),[('0',4)])
 observe('inventory_write_count',query(db,"select count(*) from g_events where op='state_put'"),[(4,)])
 for i,(expected,req,message) in enumerate([(3,request('Read'),'version conflict'),(4,request('Add',0),'quantity must be positive'),(4,request('Reserve',-3),'quantity must be positive'),(4,request('Reserve',1),'insufficient stock'),(-1,request('Read'),'invalid request identity or version')]):
  code,r=finish('inv_error_'+str(i),'inventory',{'key':'warehouse','expected':expected,'request':req},db,'error-'+str(i));observe('inventory_domain_'+str(i),(code,r.get('result')),(0,variant('Outcome<inventory::Snapshot>','Err',message)))
 code,r=cli('inventory_changed_input','inventory',{'key':'warehouse','expected':4,'request':request('Read')},db,'request-0');observe('changed_identity',(code,r.get('diagnostic',{}).get('code')),(1,'E_RUN_MISMATCH'))
 code,r=cli('inventory_bool','inventory',{'key':'warehouse','expected':4,'request':request('Add',True)},db,'bad-type');observe('inventory_bool_reject',(code,r.get('diagnostic',{}).get('code')),(1,'E_INPUT_TYPE'))
 code,r=cli('inventory_scope','inventory',{'key':'outside','expected':0,'request':request('Add',2)},db,'outside');observe('inventory_scope_reject',(code,r.get('diagnostic',{}).get('code')),(1,'E_PERMISSION'))
 with sqlite3.connect(db) as c:c.execute("update g_state set value='not-a-number',version=5");c.commit()
 code,r=finish('bad_stock','inventory',{'key':'warehouse','expected':5,'request':request('Read')},db,'bad-stock');observe('bad_stock_reject',r.get('result'),variant('Outcome<inventory::Snapshot>','Err','invalid stored stock'))
 # Worker CLI values; no production computation imported into oracle.
 jobs=[('sum','8,-12,9','complete','job:5'),('sum','','complete','job:0'),('sum','-0,0','complete','job:0'),('sum','9223372036854775807,1,-1','rejected','error:integer overflow'),('sum','-9223372036854775808,-1,1','rejected','error:integer overflow'),('sum','1,02','rejected','error:Invalid I64 text'),('sum','1, 2','rejected','error:Invalid I64 text'),('count','α\t🜂\r\va\f x\u00a0y  ','complete','job:4')]
 for i,(op,payload,status,text) in enumerate(jobs):
  db=td/('worker'+str(i)+'.sqlite');send={'queue':'jobs','id':'job','operation':op,'payload':payload,'expected':0};code,s=finish('enqueue_'+str(i),'worker',send,db,'send','enqueue');observe('enqueue_exact_'+str(i),(code,s.get('result')),(0,variant('Outcome<I64>','Ok',0)))
  inputs={'queue':'jobs','expected':1};code,r=finish('work_'+str(i),'worker',inputs,db,'work');receipt=r.get('result',{}).get('values',[{}])[0].get('fields',{})
  observe('worker_status_'+str(i),(code,receipt.get('job'),receipt.get('status')),(0,'job',status));observe('worker_output_'+str(i),query(db,'select text from g_outbox'),[(text,)])
  observe('worker_pair_'+str(i),(receipt.get('source',{}).get('id'),receipt.get('output',{}).get('id')),(query(db,'select artifact from g_messages')[0][0],query(db,'select artifact from g_outbox')[0][0]))
  _,again=cli('work_replay_'+str(i),'worker',inputs,db,'work');observe('work_same_receipt_'+str(i),again,r);observe('work_once_'+str(i),(query(db,"select count(*) from g_events where op='mailbox_receive'"),query(db,'select count(*) from g_outbox')),([(1,)],[(1,)]))
  _,empty=finish('empty_'+str(i),'worker',{'queue':'jobs','expected':2},db,'empty');observe('worker_empty_'+str(i),empty.get('result'),variant('Outcome<worker::WorkReceipt>','Err','E_MAILBOX_EMPTY'))
  if i==0:
   _,duplicate=finish('duplicate_consumed','worker',send,db,'duplicate','enqueue');observe('dedup_after_consume',duplicate.get('result'),variant('Outcome<I64>','Ok',0));observe('dedup_version',query(db,'select version from g_mailboxes'),[(2,)])
   code,changed=cli('worker_changed_input','worker',{'queue':'jobs','expected':2},db,'work');observe('worker_identity_reject',(code,changed.get('diagnostic',{}).get('code')),(1,'E_RUN_MISMATCH'))
   code,conflict=cli('conflicting_job','worker',dict(send,payload='9'),'send' if False else db,'conflict','enqueue');observe('conflicting_evidence',(code,conflict.get('diagnostic',{}).get('code')),(1,'E_MESSAGE_CONFLICT'))
 db=td/'invalid-enqueue.sqlite'
 for i,changes in enumerate([{'id':''},{'id':'x\rname'},{'id':'x'*129},{'operation':'shell'},{'payload':'1\n2'},{'expected':-1}]):
  send=dict({'queue':'jobs','id':'job','operation':'sum','payload':'1','expected':0},**changes);code,r=finish('invalid_send_'+str(i),'worker',send,db,'invalid-'+str(i),'enqueue');observe('invalid_enqueue_'+str(i),(code,r.get('result',{}).get('tag')),(0,'Err'))
 observe('invalid_enqueue_no_artifacts',query(db,'select count(*) from artifacts'),[(0,)]);observe('invalid_enqueue_no_messages',query(db,'select count(*) from g_messages'),[(0,)])
(OUT/'cli-results.json').write_text(json.dumps(log,indent=2));checks=[r for r in log if 'matched' in r];print(json.dumps({'checks':len(checks),'passed':sum(r['matched'] for r in checks),'failed':[r for r in checks if not r['matched']]},indent=2))
