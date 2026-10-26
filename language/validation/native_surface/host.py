from common import *
from primordial.native_backend import build_lock
import shutil,copy
crate=TMP/'host-crate';(crate/'src').mkdir(parents=True,exist_ok=True);shutil.copy2(OUT/'host_driver.rs',crate/'src/main.rs');(crate/'Cargo.toml').write_text('[package]\nname="native-surface-host"\nversion="0.0.1"\nedition="2021"\n[dependencies]\nprimordial-native={path='+json.dumps(str(ROOT/'language/primordial/native_src'))+'}\nserde_json="=1.0.150"\n[profile.dev]\ndebug=0\nincremental=false\n')
with build_lock():
 r=command(['cargo','build','--offline','--manifest-path',crate/'Cargo.toml','--target-dir',ENV['PRIMORDIAL_CARGO_TARGET_DIR']]);check('host_driver_build',r.get('rc'),0);b=TMP/'host';shutil.copy2(Path(ENV['PRIMORDIAL_CARGO_TARGET_DIR'])/'debug/native-surface-host',b)
effects=['store.read','store.write','model.call','state.write','task.spawn','task.join'];identity={'semantics':'primordial-general-1','closure_hash':'independent-host-boundary','inputs':{},'entry':'main','adapter':'extractive-stub-v1'}
def event(op,args,address):return {'op':op,'args':args,'address':address,'effects':effects}
def request(db,events,calls=9,output=9000,rid='same'):
 return {'identity':identity,'options':{'store':str(db),'run_id':rid,'capabilities':{'grants':{e:['*'] for e in effects}},'provider':{'kind':'stub'},'budget':{'calls':calls,'output_bytes':output,'seconds':20}},'events':events}
def host(r):return command([b],native=True,payload=json.dumps(r))
def race(reqs):
 ps=[subprocess.Popen([str(b)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=dict(ENV,PATH='/nonexistent')) for _ in reqs]
 for p,r in zip(ps,reqs):p.stdin.write(json.dumps(r));p.stdin.close();p.stdin=None
 results=[]
 for p,r in zip(ps,reqs):
  out,err=p.communicate(timeout=30);results.append(json.loads(out));record={'argv':[str(b)],'pid':p.pid,'request':r,'rc':p.returncode,'stdout':out,'stderr':err}
  with (OUT/'races.jsonl').open('a') as f:f.write(json.dumps(record)+'\n')
 return results
for calls,output,err in [(1,10000,'E_BUDGET'),(2,240,'E_EFFECT_UNCERTAIN')]:
 db=TMP/('race-'+str(calls)+'.db');reqs=[request(db,[event('remember',['q'*300],'source'),event('derive',['$last'],'derive-'+str(i))],calls,output) for i in range(2)]
 rs=race(reqs);check('race_success_'+str(calls),sum(r['status']=='complete' for r in rs),1);check('race_error_'+str(calls),[val(r) for r in rs if r['status']=='error'],[err]);check('race_commits_'+str(calls),rows(db,"select count(*) from g_events where op='derive'"),[(1,)]);check('race_intents_'+str(calls),rows(db,'select count(*) from g_intents'),[(calls,)])
db=TMP/'cas.db';rs=race([request(db,[event('state_put',['inventory',str(x),0],'cas')],rid='writer'+str(x)) for x in [37,81]]);check('cas_one_success',sum(r['status']=='complete' for r in rs),1);check('cas_one_conflict',[val(r) for r in rs if r['status']=='error'],['E_VERSION_CONFLICT']);check('cas_version',rows(db,'select version from g_state'),[(1,)])
for key,n in [('calls',2**64),('output_bytes',2**100)]:
 db=TMP/('direct-'+key+'.db');r=request(db,[]);r['options']['budget'][key]=n;check('direct_bound_'+key,val(host(r)),'E_BUDGET');check('direct_bound_no_store_'+key,db.exists(),False)
# No child numeric widening API: children share parent reservations; two source-level children under one call.
# Direct child_grants widening is rejected before effects.
db=TMP/'host-widen.db';r=request(db,[]);r['options']['capabilities']['grants']['model.call']=['only'];r['options']['child_grants']={'model.call':['*']};check('child_authority_widen',val(host(r)),'E_CAPABILITY_WIDEN')
# Trusted verifier extension against an actual compiled-program uncertain intent; no real provider confirmation claim.
db=TMP/'uncertain-after_response.db';insp=json.loads((OUT/'after_response-inspection.json').read_text());address=insp['intents'][0]['address'];receipt={'receipt_id':'surface-provider-fixture','intent':json.loads(insp['intents'][0]['identity']),'text':'trusted-fixture-only','evidence':{'fixture':'surface-trusted-verifier'}}
r={'action':'reconcile','store':str(db),'run_id':'same','address':address,'receipt':receipt,'verify':False};check('no_verifier',val(host(r)),'E_RECONCILE_UNSUPPORTED');r['verify']=True;bad=copy.deepcopy(r);bad['receipt']['evidence']={'unverified':True};check('verifier_bad_evidence',val(host(bad)),'E_RECEIPT_UNVERIFIED');check('synthetic_verifier',host(r).get('provider_verified'),True)
src=OUT/'durable.prm';bin=TMP/'durable';args=['--store',db,'--run-id','same','--capabilities',OUT/'durable-caps.json'];check('synthetic_reference_resume',run(src,bin,'main',{'text':'ab🜂'*100},'reference',args).get('status'),'paused');check('synthetic_native_result',val(run(src,bin,'main',{'text':'ab🜂'*100},extra=args)),'trusted-fixture-only');inspect=command([bin,'inspect','--store',db,'--run-id','same'],native=True);check('synthetic_no_provider_uncertain',inspect.get('provider_uncertain'),[])
save('host-checks')
