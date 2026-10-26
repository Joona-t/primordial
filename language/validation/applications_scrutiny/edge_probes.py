import hashlib,json,os,pathlib,sqlite3,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[3];OUT=pathlib.Path(__file__).resolve().parent;APPS=ROOT/'language/apps';ENV=dict(os.environ,PYTHONPATH=str(ROOT/'language'));logs=[]
def check(label,actual,want):logs.append({'label':label,'actual':actual,'expected':want,'matched':actual==want})
def union(name,tag,*v):return {'$type':name,'tag':tag,'values':list(v)}
with tempfile.TemporaryDirectory(prefix='app-edges-') as td:
 td=pathlib.Path(td)
 def call(label,app,inputs,db=None,run=None,entry='main',fuel=5000000):
  cmd=[sys.executable,'-m','primordial','run',str(APPS/(app+'.prm')),'--inputs',json.dumps(inputs),'--entry',entry,'--fuel',str(fuel),'--json']
  if db:cmd+=['--store',str(db),'--run-id',run,'--capabilities',str(APPS/'fixtures/capabilities.json')]
  p=subprocess.run(cmd,cwd=td,env=ENV,capture_output=True,text=True,timeout=20);r=json.loads(p.stdout);logs.append({'label':label,'command':cmd,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr});return p.returncode,r
 def finish(label,*args,**kw):
  for i in range(4):
   c,r=call(label+'_'+str(i),*args,**kw)
   if c or r['status']=='complete':return c,r
  raise RuntimeError('too many checkpoints')
 fixture=json.loads((APPS/'fixtures/index.json').read_text())
 c,r=call('index_fuel_failure','indexer',fixture,fuel=5);check('index_fuel_error',(c,r.get('diagnostic',{}).get('code')),(1,'E_BUDGET'))
 c,r=call('index_retry_after_failure','indexer',fixture);check('index_retry_status',(c,r['value']['tag']),(0,'Ok'));index=r['value']['values'][0]['fields'];check('fixture_exact_queries',[q['fields']['documents'] for q in index['queries']],[['doc-a','doc-c'],[],['doc-a'],['doc-c']])
 db=td/'overflow.sqlite';initial={'key':'warehouse','expected':0,'request':union('inventory::Request','Add',2**63-1)}
 c,added=finish('maxstock','inventory',initial,db,'max');check('maxstock_exact',added['result']['values'][0]['fields']['stock'],2**63-1)
 c,r=finish('overflow','inventory',{'key':'warehouse','expected':1,'request':union('inventory::Request','Add',1)},db,'overflow');check('stock_overflow',r['result'],union('Outcome<inventory::Snapshot>','Err','integer overflow'))
 c,r=finish('reserve_all','inventory',{'key':'warehouse','expected':1,'request':union('inventory::Request','Reserve',2**63-1)},db,'reserve');check('reserve_exact',r['result']['values'][0]['fields']['stock'],0)
 c,old=call('old_request_after_new_write','inventory',initial,db,'max');check('old_response_frozen',old,added)
 with sqlite3.connect(db) as con:state=con.execute('select value,version from g_state').fetchall();count=con.execute("select count(*) from g_events where op='state_put'").fetchone()[0]
 check('replay_no_stale_overwrite',state,[('0',2)]);check('replay_no_extra_write',count,2)
 db=td/'worker.sqlite';send={'queue':'jobs','id':'edge','operation':'sum','payload':'4,7','expected':0};finish('send','worker',send,db,'send',entry='enqueue')
 c,r=call('worker_bool_expected','worker',{'queue':'jobs','expected':True},db,'invalid');check('typed_worker_rejection',(c,r.get('diagnostic',{}).get('code')),(1,'E_INPUT_TYPE'))
 with sqlite3.connect(db) as con:check('invalid_worker_did_not_consume',con.execute('select consumed from g_messages').fetchall(),[(0,)])
 c,r=finish('worker','worker',{'queue':'jobs','expected':1},db,'work');receipt=r['result']['values'][0]['fields']
 with sqlite3.connect(db) as con:
  row=con.execute('select run,address,artifact,text from g_outbox').fetchone();bodies=[json.loads(con.execute('select body from artifacts where id=?',(receipt[k]['id'],)).fetchone()[0]) for k in ['source','output']]
 check('source_output_root_limit',[b['sources'] for b in bodies],[[],[]]);check('source_output_content',[b['text'] for b in bodies],['edge\nsum\n4,7','edge:11'])
 expected=hashlib.sha256(json.dumps(list(row[:3]),ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest();check('receipt_binds_publication',receipt['publication'],{'$opaque':'Receipt','id':expected})
(OUT/'edge-results.json').write_text(json.dumps(logs,indent=2));checks=[x for x in logs if 'matched' in x];print(json.dumps({'checks':len(checks),'passed':sum(x['matched'] for x in checks),'failed':[x for x in checks if not x['matched']]},indent=2))
