import pathlib,subprocess,json,sys,os,hashlib,sqlite3
O=pathlib.Path(__file__).parent; R=O.parents[2]; F=O/'fixtures';env=dict(os.environ,PYTHONPATH=str(R/'language'));rows=[]
def run(label,p,inputs=None,extras=(),want=None,code=None,status='complete'):
 args=[sys.executable,'-m','primordial','run',str(p),'--inputs',json.dumps(inputs or {}),'--json']+list(map(str,extras))
 x=subprocess.run(args,cwd=R,env=env,capture_output=True,text=True,timeout=20)
 try:b=json.loads(x.stdout)
 except Exception:b={}
 ok=(x.returncode==1 and b.get('diagnostic',{}).get('code')==code) if code else x.returncode==0 and b.get('status')==status and b.get('result',b.get('value'))==want
 rows.append(dict(label=label,args=args,exit=x.returncode,stdout=x.stdout,stderr=x.stderr,expected_error=code,expected_status=status,expected_value=want,passed=ok));return b
pkg=F/'resume';pkg.mkdir(exist_ok=True);m=pkg/'main.prm';d=pkg/'words.prm';db=O/'paused.sqlite'
if db.exists():db.unlink()
original='module words; fn phrase()->Text{return "v1 evidence";}'
d.write_text(original)
m.write_text('module main; import words; task main()->Text effects[store.write,store.read]{let a=remember(words::phrase());let c=checkpoint();return artifact_text(a);}')
ex=['--store',db,'--run-id','paused-module','--allow','store.write,store.read']
run('pause_initial',m,extras=ex,status='paused')
d.write_text('module words; fn phrase()->Text{return "v2 evidence";}')
run('pause_edit_rejected',m,extras=ex,code='E_RUN_MISMATCH')
d.write_text(original);run('pause_original_resumes',m,extras=ex,want='v1 evidence')
run('pause_replay',m,extras=ex,want='v1 evidence')
# Correct the initial harness protocol assumptions using isolated fresh durable run.
n=pkg/'pure.prm';n.write_text('module pure; import words; task main()->Text effects[]{return words::phrase();}')
ex=['--store',db,'--run-id','pure-module']
run('pure_durable_first',n,extras=ex,want='v1 evidence');run('pure_durable_replay',n,extras=ex,want='v1 evidence')
d.write_text('module words; fn phrase()->Text{return "v2 evidence";}');run('pure_changed_rejected',n,extras=ex,code='E_RUN_MISMATCH');d.write_text(original)
for label,expr,code in [('missing','match Ok<I64>(1){Ok(n)=>n}','E_EXHAUSTIVE'),('duplicate','match Ok<I64>(1){Ok(n)=>n,Err(e)=>0,Ok(n)=>2}','E_MATCH'),('wrong_result','match Ok<I64>(1){Ok(n)=>n,Err(e)=>e}','E_TYPE'),('unwrap','Ok<I64>(1)+1','E_TYPE')]:
 p=F/('before_effect_'+label+'.prm');p.write_text('module audit; task main()->I64 effects[store.write]{let a=remember("must not be written");return '+expr+';}')
 target=O/(label+'.sqlite')
 if target.exists():target.unlink()
 run('pre_effect_'+label,p,extras=['--store',target,'--run-id',label,'--allow','store.write'],code=code)
 rows.append(dict(label='no_store_'+label,passed=not target.exists()))
p=F/'record_inputs.prm';p.write_text('module audit; record Box<T>{value:T} task main(b:Box<List<I64>>)->I64 effects[]{return list_len<I64>(b.value);}')
for label,v,w,c in [('valid',{'$type':'audit::Box<List<I64>>','fields':{'value':[1,5]}},2,None),('extra',{'$type':'audit::Box<List<I64>>','fields':{'value':[],'x':0}},None,'E_INPUT_TYPE'),('wrong_nominal',{'$type':'other::Box<List<I64>>','fields':{'value':[]}},None,'E_INPUT_TYPE'),('mixed_nested',{'$type':'audit::Box<List<I64>>','fields':{'value':[1,False]}},None,'E_INPUT_TYPE')]:run('record_input_'+label,p,{'b':v},want=w,code=c)
# Identical closure must be independent of absolute directory location.
loc=F/'relocated';loc.mkdir(exist_ok=True)
for f in [m,d]:(loc/f.name).write_bytes(f.read_bytes())
def check(path):
 args=[sys.executable,'-m','primordial','check',str(path),'--json'];q=subprocess.run(args,cwd=R,env=env,capture_output=True,text=True);return json.loads(q.stdout)
a,b=check(m),check(loc/'main.prm')
rows.append(dict(label='closure_location_independent',a=a,b=b,passed=a.get('closure_hash')==b.get('closure_hash')))
(O/'supplement-results.json').write_text(json.dumps(rows,indent=2));print(json.dumps({'count':len(rows),'passed':sum(x['passed'] for x in rows),'failed':[x for x in rows if not x['passed']]},indent=2))
