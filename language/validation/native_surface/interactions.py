from common import *
import copy
s=OUT/'interactions.prm';s.write_text('''module interactions;
fn id<T>(x:T)->T{return x;}
task generic(x:Text)->List<Text> effects[]{return id<List<Text>>([id<Text>(x),"end"]);}
task math(a:I64,b:I64)->List<I64> effects[]{return [a-b,a*b];}
task twins(text:Text)->List<Outcome<Artifact<Text>>> effects[store.read,store.write,model.call,task.spawn,task.join]{let a=remember(text);let b=spawn_derive(a);let c=spawn_derive(a);let x=await_derive(b);let y=await_derive(c);return [x,y];}
task alias(text:Text)->Text effects[store.read,store.write]{let a=remember(text);let b=compact(a);let c=recover(b);return text_concat(artifact_text(a),match c{Ok(v)=>artifact_text(v),Err(e)=>e});}
task recur(n:I64)->Text effects[store.read,store.write]{return if n==0{return "";}else{let a=remember(i64_text(n));let b=recur(n-1);return text_concat(artifact_text(a),b);};}
''');b=build(s,'interactions');caps=OUT/'durable-caps.json'
for e in ['native','reference']:
 check('generic_nested_'+e,val(run(s,b,'generic',{'x':'é🜂'},e)),['é🜂','end'])
 for x,y in [(-2**63,1),(2**62,3)]:check('arithmetic_edge_'+str(x)+e,val(run(s,b,'math',{'a':x,'b':y},e)),'E_OVERFLOW')
 db=TMP/('alias-'+e+'.db');args=['--store',db,'--run-id','a','--capabilities',caps];check('alias_nonconsuming_'+e,val(run(s,b,'alias',{'text':'x🜂'},e,args)),'x🜂x🜂')
 db=TMP/('recursive-'+e+'.db');args=['--store',db,'--run-id','a','--capabilities',caps];check('recursive_dynamic_'+e,val(run(s,b,'recur',{'n':4},e,args)),'4321');check('recursive_distinct_addresses_'+e,rows(db,"select count(distinct address) from g_events where op='remember'"),[(4,)])
for e in ['native','reference']:
 db=TMP/('twins-'+e+'.db');r=run(s,b,'twins',{'text':'two-children'},e,['--store',db,'--run-id','a','--capabilities',caps,'--max-calls','1']);v=val(r);check('twins_shared_budget_tags_'+e,sorted(x['tag'] for x in v),['Err','Ok']);check('twins_shared_budget_err_'+e,[x['values'][0] for x in v if x['tag']=='Err'],['E_BUDGET']);check('twins_single_intent_'+e,rows(db,'select count(*) from g_intents'),[(1,)])
# Negative source families must reject through actual public compilation before producing any executable.
cases={
 'missing_field':('record R{a:I64,b:I64} task main()->R effects[]{return R{a:1};}','E_FIELDS'),
 'extra_field':('record R{a:I64} task main()->R effects[]{return R{a:1,b:2};}','E_FIELDS'),
 'duplicate_field':('record R{a:I64} task main()->R effects[]{return R{a:1,a:2};}','E_FIELDS'),
 'missing_match':('task main(x:Bool)->I64 effects[]{return match x{true=>1};}','E_EXHAUSTIVE'),
 'duplicate_match':('task main(x:Bool)->I64 effects[]{return match x{true=>1,false=>2,true=>3};}','E_MATCH'),
 'wrong_list':('task main()->List<I64> effects[]{return [1,true];}','E_TYPE'),
 'implicit_unwrap':('task main()->I64 effects[]{return Ok<I64>(3);}','E_TYPE'),
 'generic_wrong':('fn id<T>(x:T)->T{return x;} task main()->I64 effects[]{return id<I64>("x");}','E_TYPE'),
 'effect_missing':('task main()->Artifact<Text> effects[]{return remember("x");}','E_EFFECT_MISSING'),
 'syntax':('task main( -> I64 {','E_PARSE')}
for name,(source,code) in cases.items():
 p=OUT/('negative-'+name+'.prm');p.write_text('module negative;'+source);target=TMP/('rejected-'+name);r=command([PY,'-m','primordial','compile',p,'--output',target,'--json']);check(name+'_reject',val(r),code);check(name+'_no_binary',target.exists(),False)
# Exact low-level correction codes, preserving original failed expectations.
check('corrected_delegation_code',command([TMP/'host'],native=True,payload=json.dumps({'identity':{'semantics':'primordial-general-1','closure_hash':'x','inputs':{},'entry':'main','adapter':'extractive-stub-v1'},'options':{'store':str(TMP/'delegation-confirm.db'),'run_id':'a','capabilities':{'grants':{'model.call':['only']}},'child_grants':{'model.call':['*']},'provider':{'kind':'stub'},'budget':{'calls':1,'output_bytes':1000,'seconds':20}},'events':[]})).get('diagnostic',{}).get('code'),'E_DELEGATION')
for e in ['native','reference']:
 r=run(OUT/'durable.prm',TMP/'durable','file',{'path':'local'},e,['--store',TMP/('symlink-confirm-'+e+'.db'),'--run-id','a','--capabilities',OUT/'symlink-caps.json']);check('corrected_symlink_'+e,val(r),'E_SCOPE')
receipt=OUT/'bad-operator-receipt.json';insp=json.loads((OUT/'after_response-inspection.json').read_text());check('corrected_receipt_identity',val(command([TMP/'durable','reconcile','--store',TMP/'uncertain-after_response.db','--run-id','same','--address',insp['intents'][0]['address'],'--receipt',receipt,'--attest'],native=True)),'E_RECEIPT_REUSE')
save('interaction-checks')
