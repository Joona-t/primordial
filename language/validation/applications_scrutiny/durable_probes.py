import json,os,pathlib,sqlite3,subprocess,sys,tempfile,time
ROOT=pathlib.Path(__file__).resolve().parents[3];OUT=pathlib.Path(__file__).resolve().parent;APPS=ROOT/'language/apps';ENV=dict(os.environ,PYTHONPATH=str(ROOT/'language'));sys.path.insert(0,str(ROOT/'language'))
from primordial.general import load,check_source
from primordial.general_runtime import execute_general,runtime_intrinsics
from primordial.capabilities import Capabilities
from primordial.frontend import Diagnostic
log=[]
def req(tag,*values):return {'$type':'inventory::Request','tag':tag,'values':list(values)}
def observe(label,actual,want):log.append({'label':label,'actual':actual,'expected':want,'matched':actual==want})
def query(db,sql,args=()):
 with sqlite3.connect(db) as c:return c.execute(sql,args).fetchall()
def caps(model=False):
 grants={'state.read':['warehouse'],'state.write':['warehouse'],'store.read':['default'],'store.write':['default'],'outbox.write':['default'],'mailbox.read':['jobs'],'mailbox.send':['jobs'],'mailbox.receive':['jobs']}
 if model:grants['model.call']=['default']
 return Capabilities(grants,mailboxes={'jobs':2})
programs={n:load(APPS/(n+'.prm'),intrinsics=runtime_intrinsics()) for n in ['inventory','worker']}
def execute(app,db,run,inputs,entry='main',**kw):return execute_general(programs[app],inputs,db,run,caps(),entry=entry,fuel=5000000,**kw)
def cli_once(app,db,run,inputs,entry='main'):
 capfile=OUT/'capabilities-two.json';cmd=[sys.executable,'-m','primordial','run',str(APPS/(app+'.prm')),'--store',str(db),'--run-id',run,'--entry',entry,'--inputs',json.dumps(inputs),'--capabilities',str(capfile),'--fuel','5000000','--json']
 p=subprocess.run(cmd,cwd=db.parent,env=ENV,capture_output=True,text=True,timeout=20);log.append({'label':'cli_resume','command':cmd,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr});return p.returncode,json.loads(p.stdout)
def finish(app,db,run,inputs,entry='main'):
 for _ in range(4):
  code,r=cli_once(app,db,run,inputs,entry)
  if code or r.get('status')=='complete':return code,r
 return -1,r
def send(db,run,id='job',payload='6,-2,11',expected=0):return finish('worker',db,run,{'queue':'jobs','id':id,'operation':'sum','payload':payload,'expected':expected},'enqueue')
capjson=json.loads((APPS/'fixtures/capabilities.json').read_text());capjson['mailboxes']['jobs']=2;(OUT/'capabilities-two.json').write_text(json.dumps(capjson,indent=2))
with tempfile.TemporaryDirectory(prefix='application-durable-audit-') as td:
 td=pathlib.Path(td)
 def launch(label,app,db,run,inputs,**modes):
  cfg={'source':str(APPS/(app+'.prm')),'db':str(db),'run':run,'inputs':inputs,**modes};file=td/(label+'.json');file.write_text(json.dumps(cfg));p=subprocess.Popen([sys.executable,str(OUT/'process_runner.py'),str(file)],cwd=td,env=ENV,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE);return p,cfg
 def collect(label,p,cfg):
  try:out,err=p.communicate(timeout=22)
  except subprocess.TimeoutExpired:p.kill();out,err=p.communicate();raise
  log.append({'label':label,'configuration':cfg,'exit':p.returncode,'stdout':out,'stderr':err});return p.returncode,[json.loads(x) for x in out.splitlines() if x.startswith('{')]
 try:
  # Actual process death on both sides of a local state transaction.
  for phase in ['before_commit','after_commit']:
   db=td/('stock-'+phase+'.sqlite');inputs={'key':'warehouse','expected':0,'request':req('Add',23)}
   child,cfg=launch('stock-'+phase,'inventory',db,'crash',inputs,crash_phase=phase,operation='state_put');code,events=collect('state_crash_'+phase,child,cfg)
   observe('state_crash_exit_'+phase,code,81 if phase=='before_commit' else 82);observe('state_at_death_'+phase,query(db,'select value,version from g_state'),[] if phase=='before_commit' else [('23',1)])
   code,r=finish('inventory',db,'crash',inputs);observe('state_recovered_'+phase,(code,r['result']['values'][0]['fields']['stock'],r['result']['values'][0]['fields']['version']),(0,23,1));observe('state_exactly_one_commit_'+phase,query(db,"select count(*) from g_events where op='state_put'"),[(1,)])
  # Both processes complete their prewrite version/data/version read at v0 before release.
  db=td/'competing.sqlite';gate=td/'gate';gate.mkdir();children=[]
  for n in [29,41]:children.append(launch('writer-'+str(n),'inventory',db,'writer-'+str(n),{'key':'warehouse','expected':0,'request':req('Add',n)},gate=str(gate)))
  deadline=time.monotonic()+15
  while len(list(gate.glob('*.ready')))<2:
   if time.monotonic()>deadline:raise RuntimeError('not both CAS writers reached prewrite gate')
   time.sleep(.01)
  ready=[json.loads(p.read_text()) for p in gate.glob('*.ready')];observe('cas_distinct_processes',len({x['pid'] for x in ready}),2);observe('cas_same_version',[x['version'] for x in ready],[0,0]);observe('cas_before_release',query(db,'select count(*) from g_state'),[(0,)])
  (gate/'release').write_text('go');results=[collect('competing_'+str(i),p,cfg) for i,(p,cfg) in enumerate(children)]
  observe('cas_terminal_codes',sorted(c for c,r in results),[0,7]);errors=[r[-1].get('code') for c,r in results if c];observe('cas_error',errors,['E_VERSION_CONFLICT']);observe('cas_single_write',query(db,"select count(*) from g_events where op='state_put'"),[(1,)])
  state=query(db,'select value,version from g_state');observe('cas_exact_winner',state in [[('29',1)],[('41',1)]],True)
  for (child,cfg),(code,events) in zip(children,results):
   if code==0:
    _,done=finish('inventory',db,cfg['run'],cfg['inputs']);observe('cas_winner_receipt_matches_state',(str(done['result']['values'][0]['fields']['stock']),done['result']['values'][0]['fields']['version']),state[0])
  # Controlled data change between the reader's version and data operations.
  db=td/'read-interleave.sqlite';injected=False
  def interleave(phase,address):
   global injected
   if phase=='after_commit' and not injected:
    row=query(db,'select op from g_events where run=? and address=?',('reader',address))
    if row==[('state_version',)]:injected=True;execute('inventory',db,'writer',{'key':'warehouse','expected':0,'request':req('Add',31)})
  r=execute('inventory',db,'reader',{'key':'warehouse','expected':0,'request':req('Read')},fault=interleave);observe('mixed_version_data_rejected',r['result']['values'],['state changed while reading']);observe('interleave_writer_state',query(db,'select value,version from g_state'),[('31',1)])
  # Receive and publication transaction boundaries, killed in real OS processes.
  for operation in ['mailbox_receive','publish']:
   for phase in ['before_commit','after_commit']:
    label=operation+'-'+phase;db=td/(label+'.sqlite');send(db,'send',id='job-'+label);inputs={'queue':'jobs','expected':1}
    if operation=='publish':observe('publish_prepared_receive',cli_once('worker',db,'worker',inputs)[1]['status'],'paused')
    child,cfg=launch(label,'worker',db,'worker',inputs,crash_phase=phase,operation=operation);code,events=collect('worker_death_'+label,child,cfg);observe('worker_death_exit_'+label,code,81 if phase=='before_commit' else 82)
    expected_consumed=0 if operation=='mailbox_receive' and phase=='before_commit' else 1;expected_outbox=1 if operation=='publish' and phase=='after_commit' else 0
    observe('consumption_at_death_'+label,query(db,'select consumed from g_messages'),[(expected_consumed,)]);observe('outbox_at_death_'+label,query(db,'select count(*) from g_outbox'),[(expected_outbox,)])
    code,r=finish('worker',db,'worker',inputs);observe('worker_recovered_'+label,(code,r['result']['values'][0]['fields']['status']),(0,'complete'));observe('worker_output_after_death_'+label,query(db,'select text from g_outbox'),[('job-'+label+':15',)])
    observe('worker_actions_once_'+label,(query(db,"select count(*) from g_events where op='mailbox_receive'"),query(db,"select count(*) from g_events where op='publish'")),([(1,)],[(1,)]))
    _,again=finish('worker',db,'worker',inputs);observe('worker_replay_after_death_'+label,again,r)
  # Durable evidence closure: corrupt source after committed receive.
  db=td/'corrupt-source.sqlite';send(db,'send');cli_once('worker',db,'worker',{'queue':'jobs','expected':1});ref=query(db,'select artifact from g_messages')[0][0]
  with sqlite3.connect(db) as c:c.execute('update artifacts set body=? where id=?',(json.dumps({'text':'altered','sources':[]}),ref));c.commit()
  code,r=cli_once('worker',db,'worker',{'queue':'jobs','expected':1});observe('corrupt_replay_reject',(code,r.get('diagnostic',{}).get('code')),(1,'E_INTEGRITY'));observe('corrupt_no_publication',query(db,'select count(*) from g_outbox'),[(0,)])
  # Alternate producer makes real two-level evidence through explicitly offline derive.
  db=td/'missing-ancestor.sqlite';producer=check_source('module producer; task main()->I64 effects[store.write,store.read,model.call,mailbox.send]{let root=remember("ancestry\\nsum\\n5,6");let child=derive(root);return mailbox_send("jobs","ancestry",child,0);}',intrinsics=runtime_intrinsics())
  execute_general(producer,{},db,'producer',caps(True));ref=query(db,'select artifact from g_messages')[0][0];body=json.loads(query(db,'select body from artifacts where id=?',(ref,))[0][0]);observe('fixture_has_real_ancestor',len(body['sources']),1)
  with sqlite3.connect(db) as c:c.execute('delete from artifacts where id=?',(body['sources'][0],));c.commit()
  code,r=cli_once('worker',db,'worker',{'queue':'jobs','expected':1});observe('missing_ancestor_reject',(code,r.get('diagnostic',{}).get('code')),(1,'E_SOURCE_MISSING'));observe('missing_ancestor_unconsumed',query(db,'select consumed from g_messages'),[(0,)]);observe('missing_ancestor_no_publication',query(db,'select count(*) from g_outbox'),[(0,)])
  # Wrong envelope from another producer is an explicit rejected job, not a parser crash.
  db=td/'malformed-envelope.sqlite';producer=check_source('module producer; task main()->I64 effects[store.write,store.read,mailbox.send]{let a=remember("missing separators");return mailbox_send("jobs","bad",a,0);}',intrinsics=runtime_intrinsics());execute_general(producer,{},db,'producer',caps())
  code,r=finish('worker',db,'worker',{'queue':'jobs','expected':1});observe('malformed_job_rejected',(code,r['result']['values'][0]['fields']['job'],r['result']['values'][0]['fields']['status']),(0,'unparsed','rejected'));observe('malformed_job_text',query(db,'select text from g_outbox'),[('error:invalid job envelope',)])
  # Capacity and dedup do not enqueue a second copy; failed new send leaves no message.
  db=td/'capacity.sqlite';send(db,'one',id='a');send(db,'two',id='b',expected=1)
  code,r=send(db,'full',id='c',expected=2);observe('backpressure',(code,r.get('diagnostic',{}).get('code')),(1,'E_BACKPRESSURE'));observe('backpressure_count',query(db,'select count(*) from g_messages'),[(2,)])
  code,r=send(db,'dedup',id='a',expected=0);observe('dedup_full_queue',(code,r.get('result',{}).get('values')),(0,[0]));observe('dedup_capacity_version',query(db,'select version from g_mailboxes'),[(2,)])
 finally:
  (OUT/'durable-results.json').write_text(json.dumps(log,indent=2))
checks=[r for r in log if 'matched' in r];print(json.dumps({'checks':len(checks),'matched':sum(r['matched'] for r in checks),'mismatches':[r for r in checks if not r['matched']]},indent=2))
