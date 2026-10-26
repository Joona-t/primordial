import subprocess, sys, os, json, hashlib, itertools, pathlib, tempfile, time
ROOT=pathlib.Path(__file__).resolve().parents[3]
OUT=pathlib.Path(__file__).parent
FIX=OUT/'fixtures'; FIX.mkdir(exist_ok=True)
ENV=dict(os.environ,PYTHONPATH=str(ROOT/'language'))
records=[]

def cli(label,file,inputs=None,expected=None,error=None,command='run',extras=(),targets=()):
    args=[sys.executable,'-m','primordial',command,str(file),'--json']
    if command=='run': args+=['--inputs',json.dumps(inputs or {})]
    args+=list(map(str,extras))
    p=subprocess.run(args,cwd=ROOT,env=ENV,text=True,capture_output=True,timeout=20)
    try: body=json.loads(p.stdout)
    except Exception: body={}
    passed=(p.returncode==1 and body.get('diagnostic',{}).get('code')==error) if error else (p.returncode==0 and (command=='check' or body.get('result',body.get('value'))==expected))
    row=dict(label=label,targets=targets,args=args,exit=p.returncode,stdout=p.stdout,stderr=p.stderr,expected_error=error,expected_value=expected,passed=passed)
    records.append(row)
    return body

def case(label,expr,ret='I64',params='',prefix='',inputs=None,expected=None,error=None,targets=('VAL-B-FUNCTIONS',),command='run',extras=()):
    f=FIX/(label+'.prm');f.write_text(f'module audit; {prefix}\ntask main({params}) -> {ret} effects [] {{ return {expr}; }}\n')
    return cli(label,f,inputs,expected,error,command,extras,targets)

sem=('VAL-B-SEMANTICS','VAL-B-FUNCTIONS')
for a,b in [(-19,6),(19,-6),(-19,-6),(0,7),(9223372036854775807,1),(-9223372036854775808,1)]:
    q=(abs(a)//abs(b))*(-1 if (a<0)!=(b<0) else 1)
    for op,w in [('/',q),('%',a-q*b)]:case(f'arithmetic_{len(records)}',f'a {op} b',params='a:I64,b:I64',inputs={'a':a,'b':b},expected=w,targets=sem)
for op,a,b,err in [('+',2**63-1,1,'E_OVERFLOW'),('-',-2**63,1,'E_OVERFLOW'),('*',2**62,4,'E_OVERFLOW'),('/',-2**63,-1,'E_OVERFLOW'),('%',-2**63,-1,'E_OVERFLOW'),('/',4,0,'E_DIV_ZERO'),('%',4,0,'E_DIV_ZERO')]:case(f'arithmetic_error_{len(records)}',f'a {op} b',params='a:I64,b:I64',inputs={'a':a,'b':b},error=err,targets=sem)
case('unary_overflow','-a',params='a:I64',inputs={'a':-2**63},error='E_OVERFLOW',targets=sem)
for expr,expected in [('false && a / 0 == 1',False),('true || a / 0 == 1',True)]:case(f'short_{len(records)}',expr,'Bool','a:I64',inputs={'a':99},expected=expected,targets=sem)
case('selected_branch','if flag { return 23; } else { return 1 / 0; }',params='flag:Bool',inputs={'flag':True},expected=23,targets=sem)
case('order_operands','(1/0) + (9223372036854775807+1)',error='E_DIV_ZERO',targets=sem)
case('order_args','choose(9223372036854775807+1,1/0)',prefix='fn choose(a:I64,b:I64)->I64{return a;}',error='E_OVERFLOW',targets=sem)
case('scope','f(x)+x',params='x:I64',prefix='fn f(x:I64)->I64 { let y=x+3; return if true {let x=10;return x+y;} else {return x;};}',inputs={'x':4},expected=21,targets=sem)
for label,expr,prefix,err in [('wrong_arity','f(2,3)','fn f(x:I64)->I64{return x;}','E_ARITY'),('wrong_type','f(false)','fn f(x:I64)->I64{return x;}','E_TYPE'),('unbound','missing','','E_UNBOUND'),('duplicate_binding','f(3)','fn f(x:I64)->I64{let y=1;let y=2;return y;}','E_DUPLICATE')]:case(label,expr,prefix=prefix,error=err,targets=sem,command='check')
case('recursive_budget','loop(0)',prefix='fn loop(n:I64)->I64{return loop(n+1);}',error='E_BUDGET',extras=['--fuel','30'],targets=sem)
case('recursive_depth','loop(0)',prefix='fn loop(n:I64)->I64{return loop(n+1);}',error='E_RECURSION',targets=sem)
case('unicode','text_len(s)',params='s:Text',inputs={'s':'é🜃e\u0301'},expected=4,targets=sem)
case('unicode_order','a < b','Bool','a:Text,b:Text',inputs={'a':'\ue000','b':'🜃'},expected=True,targets=sem)
for v in [True,'3',2**63]:case(f'input_type_{len(records)}','n',params='n:I64',inputs={'n':v},error='E_INPUT_TYPE',targets=sem)

D=('VAL-B-DATA',);G=('VAL-B-GENERICS',);M=('VAL-B-MATCH',)
prefix='record Parcel<T>{payload:T} record Shipment{item:Parcel<List<I64>>, label:Text} union Decision<T>{Accept(T),Reject(Text)}'
case('nested_record','Shipment{item:Parcel<List<I64>>{payload:xs},label:""}.item.payload[1]',params='xs:List<I64>',prefix=prefix,inputs={'xs':[8,13,21]},expected=13,targets=D+G)
for label,expr,err in [('missing_fields','Parcel<I64>{}.payload','E_FIELDS'),('extra_fields','Parcel<I64>{payload:2,extra:3}.payload','E_FIELDS'),('duplicate_fields','Parcel<I64>{payload:2,payload:3}.payload','E_FIELDS'),('field_type','Parcel<I64>{payload:true}.payload','E_TYPE'),('absent_field','Parcel<I64>{payload:2}.absent','E_FIELD'),('wrong_payload','match Accept<I64>(true){Accept(x)=>x,Reject(e)=>0}','E_TYPE'),('wrong_ctor_arity','match Reject<I64>(){Accept(x)=>x,Reject(e)=>0}','E_ARITY')]:case(label,expr,prefix=prefix,error=err,targets=D,command='check')
case('nominal','take(B{x:5})',prefix='record A{x:I64} record B{x:I64} fn take(a:A)->I64{return a.x;}',error='E_TYPE',targets=D,command='check')
for values,expected in [([],0),([6],6),([6,9],7)]:case(f'nested_match_{len(records)}','match Accept<List<I64>>(xs){Accept(data)=>match data{[]=>0,[first,..rest]=>first+list_len<I64>(rest)},Reject(why)=>-1}',params='xs:List<I64>',prefix=prefix,inputs={'xs':values},expected=expected,targets=D+G+M)
for label,expr,err in [('missing_case','match Ok<I64>(1){Ok(n)=>n}','E_EXHAUSTIVE'),('duplicate_case','match Ok<I64>(1){Ok(n)=>n,Err(e)=>0,Err(e)=>1}','E_MATCH'),('wildcard','match Ok<I64>(1){Ok(n)=>n,_=>0}','E_PARSE'),('wrong_arm_type','match Ok<I64>(1){Ok(n)=>n,Err(e)=>e}','E_TYPE'),('list_missing','match [1]{[]=>0}','E_EXHAUSTIVE'),('list_duplicate','match [1]{[]=>0,[h,..t]=>h,[]=>1}','E_MATCH'),('unwrap','Ok<I64>(1)+2','E_TYPE')]:case(label,expr,error=err,targets=M,command='check')
for tag,val,expected in [('Ok',42,42),('Err','denied',-6)]:case(f'outcome_{tag}','match answer{Ok(n)=>n,Err(why)=>-text_len(why)}',params='answer:Outcome<I64>',inputs={'answer':{'$type':'Outcome<I64>','tag':tag,'values':[val]}},expected=expected,targets=M+sem)
case('outcome_invalid_payload','match answer{Ok(n)=>n,Err(e)=>0}',params='answer:Outcome<I64>',inputs={'answer':{'$type':'Outcome<I64>','tag':'Ok','values':[True]}},error='E_INPUT_TYPE',targets=D+M)
case('generic_instances','id<I64>(n)+text_len(id<Text>(s))',params='n:I64,s:Text',prefix='fn id<T>(v:T)->T{return v;}',inputs={'n':12,'s':'🜃ab'},expected=15,targets=G)
case('generic_nested','id<List<List<I64>>>([[3],[8,9]])[1][0]',prefix='fn id<T>(v:T)->T{return v;}',expected=8,targets=G)
case('empty_annotated','count()',prefix='fn count()->I64{let xs:List<I64>=[];return list_len<I64>(xs);}',expected=0,targets=G)
for label,expr,prefix,err in [('mixed_list','[2,false][0]','','E_TYPE'),('empty_untyped','[][0]','','E_INFER'),('wrong_generic_count','id<I64,Bool>(2)','fn id<T>(v:T)->T{return v;}','E_TYPE_ARITY'),('generic_cast','id<Text>(3)','fn id<T>(v:T)->T{return v;}','E_TYPE'),('bounds_negative','[3,8][-1]','','E_BOUNDS'),('bounds_high','[3,8][2]','','E_BOUNDS')]:case(label,expr,prefix=prefix,error=err,targets=G)
# Exhaustive table generated from the independently stated ranks in SPEC-v1.
A=('VAL-B-ABSENCE',)
axes=[('knowledge','Knowledge',['Known','Unknown','Invalid']),('storage','Storage',['Resident','Recoverable','Missing']),('access','Access',['Allowed','Withheld'])]
def state(ranks):return {'$type':'State','fields':{name:{'$type':typ,'tag':tags[i],'values':[]} for (name,typ,tags),i in zip(axes,ranks)}}
states=list(itertools.product(range(3),range(3),range(2)))
f=FIX/'join.prm';f.write_text('module audit; task main(a:State,b:State)->State effects[]{return state_join(a,b);}')
for i,a in enumerate(states):
 for j,b in enumerate(states):cli(f'join_{i}_{j}',f,{'a':state(a),'b':state(b)},state(tuple(max(x,y) for x,y in zip(a,b))),targets=A)
f=FIX/'available.prm';f.write_text('module audit; task main(s:State)->Bool effects[]{return state_available(s);}')
for i,s in enumerate(states):cli(f'available_{i}',f,{'s':state(s)},s==(0,0,0),targets=A)
case('state_source','state_available(State{knowledge:Known(),storage:Resident(),access:Withheld()})','Bool',expected=False,targets=A)
for name in ['Unknown','Withheld']:case('state_coercion_'+name,name+'()','Text',error='E_TYPE',targets=A,command='check')
case('empty_text','text_len("")',expected=0,targets=A)
# Dedicated filesystem module closure, pinned durable resume and exact independent SHA256.
B=('VAL-B-MODULES',)
pkg=FIX/'package';pkg.mkdir(exist_ok=True)
main=pkg/'main.prm';dep=pkg/'maths.prm'
main.write_text('module main; import maths; task main(n:I64)->I64 effects[]{return maths::scale(n);}')
dep.write_text('module maths; fn scale(n:I64)->I64{return n*7;}')
checked=cli('modules_check',main,command='check',targets=B)
want=hashlib.sha256(json.dumps(sorted([('main',main.read_text()),('maths',dep.read_text())]),separators=(',',':'),ensure_ascii=True).encode()).hexdigest()
records.append(dict(label='closure_exact_hash',targets=B,expected=want,actual=checked.get('closure_hash'),passed=want==checked.get('closure_hash')))
cli('module_run',main,{'n':6},42,targets=B)
db=OUT/'durable.sqlite'
if db.exists():db.unlink()
cli('module_durable_first',main,{'n':6},42,extras=['--store',db,'--run-id','audit-core'],targets=B)
cli('module_durable_replay',main,{'n':6},42,extras=['--store',db,'--run-id','audit-core'],targets=B)
dep.write_text('module maths; fn scale(n:I64)->I64{return n*8;}')
cli('module_changed_resume',main,{'n':6},error='E_RUN_MISMATCH',extras=['--store',db,'--run-id','audit-core'],targets=B)
checked2=cli('modules_check_changed',main,command='check',targets=B)
records.append(dict(label='closure_changed',targets=B,passed=checked.get('closure_hash')!=checked2.get('closure_hash'),before=checked.get('closure_hash'),after=checked2.get('closure_hash')))
dep.write_text('module maths; import main; fn scale(n:I64)->I64{return n;}')
cli('module_cycle',main,error='E_IMPORT_CYCLE',command='check',targets=B)
dep.write_text('module unrelated; fn scale(n:I64)->I64{return n;}')
cli('module_mismatch',main,error='E_IMPORT',command='check',targets=B)
dep.unlink();cli('module_missing',main,error='E_IMPORT',command='check',targets=B)
with tempfile.TemporaryDirectory(prefix='primordial-core-outside-') as td:
 outside=pathlib.Path(td)/'maths.prm';outside.write_text('module maths; fn scale(n:I64)->I64{return n;}');dep.symlink_to(outside)
 cli('module_symlink_escape',main,error='E_IMPORT',command='check',targets=B)
 dep.unlink()
case('module_escape_syntax','1',prefix='import ../evil;',error='E_PARSE',command='check',targets=B)
# Docs-only repair exercise: first original bad program, then repair exactly as published table.
S=('VAL-X-SIMPLICITY',)
case('repair_before','match Ok<I64>(12){Ok(n)=>n}',error='E_EXHAUSTIVE',command='check',targets=S)
case('repair_after','match Ok<I64>(12){Ok(n)=>n,Err(reason)=>0}',expected=12,targets=S)
(OUT/'results.json').write_text(json.dumps(records,indent=2))
print(json.dumps({'count':len(records),'passed':sum(r['passed'] for r in records),'failed':[{'label':r['label'],'stdout':r.get('stdout'),'expected':r.get('expected_error')} for r in records if not r['passed']]},indent=2))
