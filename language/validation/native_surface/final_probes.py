from common import *
from concurrent.futures import ThreadPoolExecutor
import shutil,copy
# Independent concurrent public builds use distinct output paths and the one shared target.
def concurrent(i):
 p=OUT/('concurrent'+str(i)+'.prm');p.write_text('module concurrent;task main(x:I64)->I64 effects[]{return x+'+str(i)+';}');return p,build(p,'concurrent'+str(i))
with ThreadPoolExecutor(max_workers=2) as pool:pairs=list(pool.map(concurrent,[17,29]))
for i,(p,b) in zip([17,29],pairs):check('concurrent_binary_identity'+str(i),val(run(p,b,'main',{'x':83})),83+i)
# Fresh correct-code oracle confirmations; original mismatches remain immutable.
src=OUT/'durable.prm';b=TMP/'durable';insp=json.loads((OUT/'after_response-inspection.json').read_text());check('wrong_intent_exact_code',val(command([b,'reconcile','--store',TMP/'uncertain-after_response.db','--run-id','same','--address',insp['intents'][0]['address'],'--receipt',OUT/'bad-operator-receipt.json','--attest'],native=True)),'E_RECEIPT_IDENTITY')
# Mailbox final state is non-full after two consumes. Fill the two slots before a fresh full send.
app=ROOT/'language/apps/worker.prm';wb=TMP/'worker';db=TMP/'mailbox-boundaries.db';caps=ROOT/'language/apps/fixtures/capabilities.json'
def worker(entry,inputs,rid):return run(app,wb,entry,inputs,extra=['--store',db,'--run-id',rid,'--capabilities',caps])
for version,id in [(6,'six'),(7,'seven')]:check('refill'+id,val(worker('enqueue',{'queue':'jobs','id':id,'operation':'sum','payload':'1','expected':version},id)),union('Outcome<I64>','Ok',version-2))
check('full_exact_code',val(worker('enqueue',{'queue':'jobs','id':'blocked','operation':'sum','payload':'1','expected':8},'blocked')),'E_BACKPRESSURE')
with sqlite3.connect(db) as c:
 events=c.execute("select result from g_events where run='work0' and op='publish'").fetchall();artifacts=[json.loads(v[0]) for v in c.execute('select body from artifacts') if v[0]!='invalid-json']
check('invalid_integer_exact_published_text',any(a['text']=='error:Invalid I64 text' for a in artifacts),True)
# Foreign executable/script byte binding is retained by registry2 on replay, with no new call.
endpoint=OUT/'byte-bound-endpoint.py';endpoint.write_text('import json,sys\nr=json.load(sys.stdin)\nprint(json.dumps({"value":"echo:"+r["arguments"][0]}))\n');reg=OUT/'byte-registry.json';reg.write_text(json.dumps({'abi':'primordial-foreign-1','registry':'primordial-registry-2','entries':[{'name':'foreign_transform','params':['Text'],'result':'Text','revision':'1','transport':'python','argv':[PY,str(endpoint)]}]}));db=TMP/'byte-binding.db';args=['--store',db,'--run-id','same','--capabilities',OUT/'foreign-caps.json','--foreign-registry',reg];src=OUT/'foreign.prm';bin=TMP/'foreign';inp={'text':'bytes'};check('byte_binding_initial',run(src,bin,'main',inp,extra=args).get('status'),'paused');before=rows(db,'select * from g_intents');endpoint.write_text(endpoint.read_text()+'# byte-change\n')
for e in ['native','reference']:check('byte_binding_replay'+e,val(run(src,bin,'main',inp,e,args)),'E_RUN_MISMATCH')
check('byte_binding_no_rewrite',rows(db,'select * from g_intents'),before)
# Explicit scoped grant wrong-resource case rejects despite the effect name being present.
wrong=OUT/'wrong-foreign-scope.json';wrong.write_text(json.dumps({'grants':{'foreign.call':['unrelated']}}));r=run(src,bin,'main',inp,extra=['--store',TMP/'wrong-scope.db','--run-id','x','--capabilities',wrong,'--foreign-registry',reg]);check('foreign_wrong_resource',val(r),'E_PERMISSION');check('wrong_scope_no_intent',rows(TMP/'wrong-scope.db','select count(*) from g_intents'),[(0,)])
# Legacy source compiles to its separate representation and continues its public reference lifecycle.
legacy=ROOT/'language/examples/remembrance.prm';ir=OUT/'legacy.pir';r=command([PY,'-m','primordial','compile',legacy,'--output',ir,'--json']);check('legacy_compile',r.get('status'),'compiled');r=command([PY,'-m','primordial','verify',ir,'--json']);check('legacy_verify',r.get('status'),'verified')
args=[PY,'-m','primordial','run',legacy,'--store',TMP/'legacy.db','--run-id','legacy','--allow','store.read,store.write,model.call,outbox.write','--json'];r=[command(args) for _ in range(4)];check('legacy_lifecycle',[x.get('status') for x in r],['paused','paused','complete','complete'])
save('final-checks')
