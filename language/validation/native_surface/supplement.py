from common import *
import shutil,copy
s=OUT/'durable.prm';b=TMP/'durable';caps=OUT/'durable-caps.json'
def call(db,entry='main',inp=None,engine='native',rid='same',extra=()):return run(s,b,entry,{'text':'ab🜂'*100} if inp is None else inp,engine,['--store',db,'--run-id',rid,'--capabilities',caps]+list(extra))
# Explicit corrections preserve original test files/results unchanged.
for engine in ['native','reference']:
 check('unicode_scalar_order_corrected_'+engine,val(run(OUT/'main.prm',TMP/'pure','ordertext',{'a':'🜂','b':'𐀀'},engine)),False)
check('file_scope_corrected',val(call(TMP/'filedeny-confirm.db','file',{'path':'not-registered'},rid='file')),'E_SCOPE')
check('cancel_consumes_corrected',val(call(TMP/'cancel-confirm.db','cancel',{'text':'cancel'})),'E_CHILD_CONSUMED')
check('unjoined_fails_corrected',val(call(TMP/'unjoined-confirm.db','unjoined',{'text':'unused'})),'E_CHILD_UNJOINED')
check('unjoined_no_checkpoint',rows(TMP/'unjoined-confirm.db',"select count(*) from g_events where op='checkpoint'"),[(0,)])
# Full ancestor validation, direct corruption and missing source with no additional publication.
for mode in ['corrupt','missing']:
 db=TMP/('ancestor-'+mode+'.db');shutil.copy2(TMP/'durable-reference.db',db)
 with sqlite3.connect(db) as c:
  records=c.execute('select id,body from artifacts').fetchall();parent=next((id,body) for id,body in records if json.loads(body)['sources']==[])
  if mode=='corrupt':c.execute('update artifacts set body=? where id=?',('garbage',parent[0]))
  else:c.execute('delete from artifacts where id=?',(parent[0],))
 for engine in ['native','reference']:check('ancestor_'+mode+engine,val(call(db,engine=engine)),'E_INTEGRITY' if mode=='corrupt' else 'E_SOURCE_MISSING')
 check('ancestor_'+mode+'_no_new_publish',rows(db,'select count(*) from g_outbox'),[(1,)])
# Public operator receipt: lack of attestation, forged original identity, then explicit uncertainty retained.
db=TMP/'uncertain-after_intent.db';insp=json.loads((OUT/'after_intent-inspection.json').read_text());address=insp['intents'][0]['address'];intent=json.loads(insp['intents'][0]['identity'])
receipt={'receipt_id':'surface-observation-17','intent':intent,'text':'observed local text','evidence':{'kind':'operator-observation','authority':'independent-local-fixture','statement':'synthetic bounded attestation, no provider lookup','observed_output_sha256':hashlib.sha256(b'observed local text').hexdigest()}}
f=OUT/'operator-receipt.json';f.write_text(json.dumps(receipt));args=[b,'reconcile','--store',db,'--run-id','same','--address',address,'--receipt',f]
check('no_attestation_rejected',val(command(args,native=True)),'E_RECEIPT_UNVERIFIED')
bad=copy.deepcopy(receipt);bad['intent']['run_id']='other';badf=OUT/'bad-operator-receipt.json';badf.write_text(json.dumps(bad));check('wrong_receipt_identity',val(command(args[:-1]+[badf,'--attest'],native=True)),'E_RECEIPT_MISMATCH')
r=command(args+['--attest'],native=True);check('operator_not_provider_verified',r.get('provider_verified'),False);check('operator_resume_pause',call(db,engine='reference').get('status'),'paused');check('operator_result',val(call(db)),'observed local text');r=command([b,'inspect','--store',db,'--run-id','same'],native=True);check('operator_uncertainty_retained',r.get('provider_uncertain'),[address]);check('operator_no_pending',r.get('uncertain'),[]);check('receipt_reuse',val(command(args+['--attest'],native=True)),'E_RECEIPT_REUSE')
# File authority checks current configured alias; symlink escape is denied on replay as well.
config=json.loads(caps.read_text());filecaps=OUT/'symlink-caps.json';d=TMP/'files';d.mkdir(exist_ok=True);outside=TMP/'outside.txt';outside.write_text('outside');(d/'link').symlink_to(outside);config['root']=str(d);config['files']={'local':'link'};filecaps.write_text(json.dumps(config));check('symlink_escape',val(call(TMP/'symlink.db','file',{'path':'local'},extra=['--capabilities',filecaps])),'E_ARGUMENT')
# Above deliberately duplicate CLI option checks rejection; actual capability map uses one flag.
for engine in ['native','reference']:
 r=run(s,b,'file',{'path':'local'},engine,['--store',TMP/('symlink-'+engine+'.db'),'--run-id','x','--capabilities',filecaps]);check('actual_symlink_escape_'+engine,val(r),'E_PATH_ESCAPE')
# Exact worker computed output persisted as artifact, not just completion status.
for first in ['native','reference']:
 r=json.loads((OUT/(first+'-work-receipt.json')).read_text());handle=r['result']['values'][0]['fields']['output']['id'];db=TMP/(first+'-worker.db')
 with sqlite3.connect(db) as c:body=json.loads(c.execute('select body from artifacts where id=?',(handle,)).fetchone()[0])
 check('worker_output_'+first,body,{'text':'trial:-5','sources':[]});raw=json.dumps(body,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode();check('worker_output_hash_'+first,handle,'sha256:'+hashlib.sha256(raw).hexdigest())
# Changed imported source rejects resume; native executable remains pinned to its old source closure.
mod=OUT/'boxes.prm';original=mod.read_text();db=TMP/'module-change.db';r=run(OUT/'main.prm',TMP/'pure','main',{'xs':[4,5]},extra=['--store',db,'--run-id','same']);check('closure_initial',val(r),9)
try:
 mod.write_text(original+'\n# changed dependency bytes\n');check('dependency_changed_resume',val(run(OUT/'main.prm',TMP/'pure','main',{'xs':[4,5]},'reference',['--store',db,'--run-id','same'])),'E_RUN_MISMATCH')
finally:mod.write_text(original)
check('native_still_pinned',val(run(OUT/'main.prm',TMP/'pure','main',{'xs':[4,5]},extra=['--store',db,'--run-id','same'])),9)
save('supplement-checks')
