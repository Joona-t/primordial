import hashlib, itertools, json, os, pathlib, subprocess, sys, tempfile, time
ROOT=pathlib.Path(__file__).resolve().parents[3]
OUT=pathlib.Path(__file__).resolve().parent
ENV=dict(os.environ,PYTHONPATH=str(ROOT/'language'))
records=[]
def cli(label,path,inputs=None,command='run',extra=(),value=...,code=None):
    argv=[sys.executable,'-m','primordial',command,str(path),'--json',*extra]
    if inputs is not None:argv+=['--inputs',json.dumps(inputs)]
    p=subprocess.run(argv,cwd=ROOT,env=ENV,text=True,capture_output=True,timeout=20)
    try:r=json.loads(p.stdout)
    except ValueError:r={}
    okay=(p.returncode==1 and r.get('diagnostic',{}).get('code')==code) if code else (p.returncode==0 and (value is ... or r.get('value')==value))
    records.append(dict(label=label,argv=argv,exit=p.returncode,stdout=p.stdout,stderr=p.stderr,expected_code=code,expected_value=None if value is ... else value,matched=okay))
    return r
with tempfile.TemporaryDirectory(prefix='primordial-core-scrutiny-') as td:
    root=pathlib.Path(td)
    def case(label,expr,ret='I64',prefix='',params='',inputs=None,value=...,code=None,extra=(),command='run'):
        s=f'module main; {prefix} task main({params})->{ret} effects [] {{return {expr};}}'
        p=root/(label+'.prm');p.write_text(s);(OUT/(label+'.prm')).write_text(s)
        return cli(label,p,inputs,command,extra,value,code)
    for label,expr,want in [('max','9223372036854775807',2**63-1),('min','-9223372036854775808',-2**63),('negative_div','-17/5',-3),('negative_rem','-17%5',-2),('negative_divisor','17/-5',-3),('negative_divisor_rem','17%-5',2),('precedence','10-2*3',4)]:case(label,expr,value=want)
    for label,expr,code in [('overflow_add','9223372036854775807+1','E_OVERFLOW'),('overflow_sub','-9223372036854775808-1','E_OVERFLOW'),('overflow_mul','9223372036854775807*2','E_OVERFLOW'),('overflow_div','-9223372036854775808/-1','E_OVERFLOW'),('overflow_rem','-9223372036854775808%-1','E_OVERFLOW'),('overflow_neg','-(-9223372036854775808)','E_OVERFLOW'),('zero_div','1/0','E_DIV_ZERO'),('left_first','1/0 + (9223372036854775807+1)','E_DIV_ZERO')]:case(label,expr,code=code)
    case('and_short','false && 1/0==2','Bool',value=False)
    case('or_short','true || 1/0==2','Bool',value=True)
    case('scope','f(4)+f(6)',prefix='fn f(x:I64)->I64 {let y=x;return if true {let x=100;return y+x;} else {return x;};}',value=210)
    case('argument_order','f(1/0,9223372036854775807+1)',prefix='fn f(a:I64,b:I64)->I64{return a;}',code='E_DIV_ZERO')
    case('record_order','P{a:1/0,b:9223372036854775807+1}.a',prefix='record P{a:I64,b:I64}',code='E_DIV_ZERO')
    for x in [-11,0,19]:case('runtime_'+str(x).replace('-','neg'),'f(x)',prefix='fn f(v:I64)->I64{return v*3+2;}',params='x:I64',inputs={'x':x},value=x*3+2)
    for label,expr,prefix,code in [('arity','f()','fn f(x:I64)->I64{return x;}','E_ARITY'),('type','f(true)','fn f(x:I64)->I64{return x;}','E_TYPE'),('unbound','outside','','E_UNBOUND')]:case(label,expr,prefix=prefix,code=code,command='check')
    case('fuel','f(0)',prefix='fn f(x:I64)->I64{return f(x);}',extra=['--fuel','10'],code='E_BUDGET')
    case('recursion','f(0)',prefix='fn f(x:I64)->I64{return f(x);}',code='E_RECURSION')
    prefix='record Pair<T>{left:T,right:T} record Wrap{data:Pair<List<I64>>}'
    case('nested_record','Wrap{data:Pair<List<I64>>{left:[1,4],right:[8]}}.data.left[1]',prefix=prefix,value=4)
    for label,record,code in [('missing_field','Pair<I64>{left:1}','E_FIELDS'),('extra_field','Pair<I64>{left:1,right:2,z:3}','E_FIELDS'),('duplicate_field','Pair<I64>{left:1,left:2,right:3}','E_FIELDS'),('wrong_field','Pair<I64>{left:true,right:2}','E_TYPE')]:case(label,record+'.left',prefix=prefix,command='check',code=code)
    case('wrong_nominal','f(B{x:2})',prefix='record A{x:I64} record B{x:I64} fn f(a:A)->I64{return a.x;}',command='check',code='E_TYPE')
    case('absent_field','A{x:1}.other',prefix='record A{x:I64}',command='check',code='E_FIELD')
    case('union_nested','match Present<List<I64>>([4,5]) {Present(xs)=>match xs {[]=>0,[h,..t]=>h+t[0]},Absent()=>0}',prefix='union Maybe<T>{Present(T),Absent}',value=9)
    case('union_payload','Present<I64>(true)',ret='Maybe<I64>',prefix='union Maybe<T>{Present(T),Absent}',command='check',code='E_TYPE')
    case('outcome_ok','match parse_i64("-42") {Ok(x)=>x,Err(e)=>0}',value=-42)
    case('outcome_error','match parse_i64("overflow") {Ok(x)=>x,Err(e)=>8}',value=8)
    for label,expr,code in [('implicit_outcome','Ok<I64>(4)+1','E_TYPE'),('missing_arm','match Ok<I64>(4) {Ok(x)=>x}','E_EXHAUSTIVE'),('duplicate_arm','match Ok<I64>(4) {Ok(x)=>x,Ok(y)=>y,Err(e)=>0}','E_MATCH'),('unknown_arm','match Ok<I64>(4) {Ok(x)=>x,Err(e)=>0,Other()=>9}','E_MATCH'),('wrong_arm_type','match Ok<I64>(4) {Ok(x)=>x,Err(e)=>e}','E_TYPE'),('missing_list','match [1] {[]=>0}','E_EXHAUSTIVE')]:case(label,expr,code=code,command='check')
    case('generic_instantiations','id<I64>(3)+text_len(id<Text>("🜂ab"))',prefix='fn id<T>(x:T)->T{return x;}',value=6)
    case('empty','list_len<I64>([])',value=0)
    for label,expr,code in [('empty_unannotated','[][0]','E_INFER'),('mixed','[1,true][0]','E_TYPE'),('wrong_type_args','list_len<I64,Text>([1])','E_TYPE_ARITY'),('negative_index','[1][-1]','E_BOUNDS'),('upper_index','[1][1]','E_BOUNDS')]:case(label,expr,code=code)
    case('nominal_constructor_shadow','Ok(7)',prefix='fn Ok(x:I64)->I64{return x;}',code='E_DUPLICATE')
    case('list_pattern_on_union','match nil() {[]=>7,[h,..t]=>h}',prefix='union Pretend {nil,cons(I64,List<I64>)}',code='E_MATCH')
    case('constructor_pattern_on_list','match [4] {nil()=>0,cons(h,t)=>h}',code='E_MATCH')
    case('unknown_coercion','Unknown()',ret='Text',code='E_TYPE',command='check')
    case('withheld_coercion','Withheld()',ret='Text',code='E_TYPE',command='check')
    # Exhaust each state and pair from ordinary source calls through CLI.
    axes=[('Knowledge',['Known','Unknown','Invalid']),('Storage',['Resident','Recoverable','Missing']),('Access',['Allowed','Withheld'])]
    def state(combo):return {'$type':'State','fields':{key:{'$type':typ,'tag':tag,'values':[]} for key,(typ,_),tag in zip(['knowledge','storage','access'],axes,combo)}}
    combos=list(itertools.product(*[tags for typ,tags in axes]));states=[state(x) for x in combos]
    ps=root/'join.prm';ps.write_text('module main; task main(a:State,b:State)->State effects[]{return state_join(a,b);}')
    (OUT/'join.prm').write_text(ps.read_text())
    for i,a in enumerate(states):
        for j,b in enumerate(states):
            expected=state(tuple(tags[max(tags.index(combos[i][k]),tags.index(combos[j][k]))] for k,(typ,tags) in enumerate(axes)))
            cli(f'join_{i}_{j}',ps,{'a':a,'b':b},value=expected)
    pa=root/'available.prm';pa.write_text('module main; task main(s:State)->Bool effects[]{return state_available(s);}')
    for i,s in enumerate(states):cli(f'available_{i}',pa,{'s':s},value=i==0)
    # Exact JSON schemas / opacity.
    for label,input_,code in [('bool_int',{'x':True},'E_INPUT_TYPE'),('extra_input',{'x':1,'y':2},'E_INPUT'),('large_int',{'x':2**63},'E_INPUT_TYPE')]:case(label,'x',params='x:I64',inputs=input_,code=code)
    for label,v in [('bad_tag',{'$type':'Outcome<I64>','tag':[],'values':[1]}),('bool_payload',{'$type':'Outcome<I64>','tag':'Ok','values':[True]}),('extra_schema',{'$type':'Outcome<I64>','tag':'Ok','values':[1],'extra':0})]:case(label,'match x {Ok(v)=>v,Err(e)=>0}',params='x:Outcome<I64>',inputs={'x':v},code='E_INPUT_TYPE')
    case('nested_opaque','0',params='x:List<Artifact<Text>>',inputs={'x':[{'$opaque':'Artifact<Text>','id':'forged'}]},code='E_INPUT_OPAQUE')
    # Import closure exact hashes, replay, cycles and escaping symlink.
    pkg=root/'pkg';pkg.mkdir();dep=pkg/'dep.prm';main=pkg/'main.prm';dep.write_text('module dep; fn f(x:I64)->I64{return x+1;}')
    main.write_text('module main; import dep; task main(x:I64)->I64 effects[]{return dep::f(x);}')
    checked=cli('module_check',main,command='check')
    expected_hash=hashlib.sha256(json.dumps([('dep',dep.read_text()),('main',main.read_text())],ensure_ascii=True,separators=(',',':')).encode()).hexdigest()
    records.append(dict(label='exact_closure_hash',matched=checked.get('closure_hash')==expected_hash,expected_hash=expected_hash,actual_hash=checked.get('closure_hash')))
    cli('module_run',main,{'x':4},value=5)
    db=root/'run.sqlite';extra=['--store',str(db),'--run-id','scrutiny']
    cli('module_durable_first',main,{'x':4},extra=extra)
    cli('module_durable_replay',main,{'x':4},extra=extra)
    dep.write_text(dep.read_text()+'\n# a content-only edit\n')
    cli('module_changed_resume',main,{'x':4},extra=extra,code='E_RUN_MISMATCH')
    dep.write_text('module dep; import main; fn f(x:I64)->I64{return x+1;}')
    cli('module_cycle',main,command='check',code='E_IMPORT_CYCLE')
    dep.unlink();cli('module_missing',main,command='check',code='E_IMPORT')
    outside=root/'outside.prm';outside.write_text('module dep; fn f(x:I64)->I64{return x+1;}');dep.symlink_to(outside)
    cli('module_symlink_escape',main,command='check',code='E_IMPORT')
    dep.unlink();dep.write_text('module wrong; fn f(x:I64)->I64{return x+1;}');cli('module_mismatch',main,command='check',code='E_IMPORT')
    dep.write_text('module dep; fn f(x:I64)->I64{return x+1;}');mid=pkg/'mid.prm';mid.write_text('module mid; import dep; fn f()->I64{return dep::f(1);}')
    main.write_text('module main; import mid; task main()->I64 effects[]{return dep::f(1);}')
    cli('transitive_import_not_visible',main,command='check',code='E_CALL')
(OUT/'results.json').write_text(json.dumps(records,indent=2))
print(json.dumps({'cases':len(records),'matched':sum(r['matched'] for r in records),'mismatches':[r['label'] for r in records if not r['matched']]},indent=2))
