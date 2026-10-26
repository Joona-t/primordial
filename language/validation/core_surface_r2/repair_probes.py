from pathlib import Path
import os,sys,json,subprocess
out=Path(__file__).parent;root=out.parents[2];fixtures=out/'repair-fixtures';fixtures.mkdir(exist_ok=True)
env=dict(os.environ,PYTHONPATH=str(root/'language'));results=[]
def check(label,source,error=None,value=None,inputs=None,command='run'):
 p=fixtures/(label+'.prm');p.write_text(source)
 args=[sys.executable,'-m','primordial',command,str(p),'--json']
 if command=='run':args+=['--inputs',json.dumps(inputs or {})]
 r=subprocess.run(args,env=env,cwd=root,capture_output=True,text=True,timeout=10)
 try:b=json.loads(r.stdout)
 except ValueError:b={}
 passed=(r.returncode==1 and b.get('diagnostic',{}).get('code')==error and 'Traceback' not in r.stderr) if error else (r.returncode==0 and b.get('value')==value)
 results.append(dict(label=label,args=args,expected_error=error,expected_value=value,exit=r.returncode,stdout=r.stdout,stderr=r.stderr,passed=passed))
check('F1_exact','module main; task main()->I64 effects[]{return Foo {',error='E_PARSE',command='check')
for i,suffix in enumerate(['Foo {x','Foo {x:','Foo {x: 1,','[1,','match [1] { [] =>','f<List<I64>>(']):check('F1_nearby_'+str(i),'module main; task main()->I64 effects[]{return '+suffix,error='E_PARSE',command='check')
check('F2_exact','module main; fn Ok(x:I64)->I64{return x;} task main()->I64 effects[]{return Ok(7);}',error='E_DUPLICATE',command='check')
for name in ['Err','Known','I64','text_len']:
 check('F2_declaration_'+name,'module main; fn '+name+'(x:I64)->I64{return x;} task main()->I64 effects[]{return 3;}',error='E_DUPLICATE',command='check')
for label,s in [('parameter','fn f(Ok:I64)->I64{return Ok;}'),('generic','fn f<Ok>(x:Ok)->Ok{return x;}'),('local','fn f()->I64{let Err=1;return Err;}'),('constructor','union Choice{Known(I64)}'),('pattern','fn f()->I64{return match Ok<I64>(3){Ok(text_len)=>text_len,Err(e)=>0};}')]:
 check('F2_'+label,'module main; '+s+' task main()->I64 effects[]{return 3;}',error='E_DUPLICATE',command='check')
check('F2_field_preserved','module main; record Row{Ok:I64} task main(n:I64)->I64 effects[]{return Row{Ok:n}.Ok;}',value=17,inputs={'n':17})
check('F2_local_shadow_preserved','module main; task main(n:I64)->I64 effects[]{let a=n;return if true {let a=9;return a;} else {return a;};}',value=9,inputs={'n':17})
check('F3_list_wrong','module main; task main()->I64 effects[]{return match [4] {nil()=>0,cons(h,t)=>h};}',error='E_MATCH',command='check')
check('F3_union_wrong','module main; union Pretend {nil,cons(I64,List<I64>)} task main()->I64 effects[]{return match nil() {[]=>7,[h,..t]=>h};}',error='E_MATCH',command='check')
check('F3_union_correct','module main; union Pretend {nil,cons(I64,List<I64>)} task main()->I64 effects[]{return match cons(11,[]) {nil()=>7,cons(h,t)=>h};}',value=11)
for xs,w in [([],0),([19],19),([-5,2],-5)]:check('F3_list_correct_'+str(len(xs)),'module main; task main(xs:List<I64>)->I64 effects[]{return match xs{[]=>0,[h,..t]=>h};}',value=w,inputs={'xs':xs})
for b,w in [(True,8),(False,-8)]:check('F3_bool_correct_'+str(b),'module main; task main(b:Bool)->I64 effects[]{return match b{true=>8,false=>-8};}',value=w,inputs={'b':b})
# Follow the documented error and repair without changing product code.
check('F4_before','module main; task main(n:I64)->I64 effects[]{return match Ok<I64>(n){Ok(v)=>v};}',error='E_EXHAUSTIVE',inputs={'n':27})
check('F4_after','module main; task main(n:I64)->I64 effects[]{return match Ok<I64>(n){Ok(v)=>v,Err(reason)=>0};}',value=27,inputs={'n':27})
for label,vals,w,error in [('default',[1,2,3],6,None),('changed',[-4,10,7],13,None),('wrong',[True],None,'E_INPUT_TYPE')]:
 check('F4_walkthrough_'+label,(root/'language/examples/general/collections.prm').read_text(),error=error,value=w,inputs={'input':vals})
(out/'repair-results.json').write_text(json.dumps(results,indent=2));print(json.dumps({'count':len(results),'passed':sum(x['passed'] for x in results),'failed':[x for x in results if not x['passed']]},indent=2))
