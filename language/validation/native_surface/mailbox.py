from common import *
app=ROOT/'language/apps/worker.prm';b=TMP/'worker';caps=ROOT/'language/apps/fixtures/capabilities.json';db=TMP/'mailbox-boundaries.db'
def call(entry,inp,rid,e='native'):return run(app,b,entry,inp,e,['--store',db,'--run-id',rid,'--capabilities',caps])
def enq(id,payload,expected,operation='sum'):return {'queue':'jobs','id':id,'operation':operation,'payload':payload,'expected':expected}
for i,(id,payload,op) in enumerate([('bad','01','sum'),('words','a  é\tb\u00a0c','count'),('third','9','sum'),('fourth','7','sum')]):check('enqueue_'+str(i),val(call('enqueue',enq(id,payload,i,op),'enq'+str(i))),union('Outcome<I64>','Ok',i))
check('backpressure',val(call('enqueue',enq('fifth','1',4),'overflow')),'E_MAILBOX_FULL');check('full_queue_unchanged',rows(db,'select count(*) from g_messages'),[(4,)])
check('stale_receive',val(call('main',{'queue':'jobs','expected':0},'stale')),'E_VERSION_CONFLICT')
for index,(wantstatus,wanttext) in enumerate([('rejected','error:invalid integer'),('complete','words:3')]):
 inp={'queue':'jobs','expected':4+index};rid='work'+str(index)
 check('receive_pause'+str(index),call('main',inp,rid).get('status'),'paused');check('emit_pause'+str(index),call('main',inp,rid,'reference').get('status'),'paused');r=call('main',inp,rid);f=val(r)['values'][0]['fields'];check('job_status'+str(index),f['status'],wantstatus)
 with sqlite3.connect(db) as c:body=json.loads(c.execute('select body from artifacts where id=?',(f['output']['id'],)).fetchone()[0])
 check('job_output'+str(index),body['text'],wanttext)
check('fifo_consumed',rows(db,'select sequence,consumed from g_messages order by sequence'),[(0,1),(1,1),(2,0),(3,0)])
check('queue_final_version',rows(db,'select version from g_mailboxes'),[(6,)])
check('queued_corrupt_replay_precondition',val(call('enqueue',enq('bad','01',999),'duplicate-after',e='reference')),union('Outcome<I64>','Ok',0))
# Corrupt queued evidence, then current receive fails before marking it consumed or publication.
with sqlite3.connect(db) as c:
 record=c.execute('select * from g_messages where sequence=2').fetchone();columns=[x[1] for x in c.execute('pragma table_info(g_messages)')];(OUT/'message-schema-record.json').write_text(json.dumps({'columns':columns,'row':record}));id=next(v for v in record if isinstance(v,str) and v.startswith('sha256:'));c.execute('update artifacts set body=? where id=?',('invalid-json',id))
check('queue_corrupt_receive',val(call('main',{'queue':'jobs','expected':6},'corrupt')),'E_INTEGRITY');check('corrupt_no_consumption',rows(db,'select consumed from g_messages where sequence=2'),[(0,)]);check('corrupt_no_publication',rows(db,'select count(*) from g_outbox'),[(2,)])
save('mailbox-checks')
