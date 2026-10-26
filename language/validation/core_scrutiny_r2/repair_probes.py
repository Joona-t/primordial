import hashlib,json,os,pathlib,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[3];OUT=pathlib.Path(__file__).resolve().parent;OLD=OUT.parent/'core_scrutiny';ENV=dict(os.environ,PYTHONPATH=str(ROOT/'language'));records=[]
with tempfile.TemporaryDirectory(prefix='core-scrutiny-r2-') as td:
 p=pathlib.Path(td)/'main.prm'
 def run(label,source,code=None,want=None,command='run',extra=(),field='value'):
  p.write_text(source);(OUT/(label+'.prm')).write_text(source)
  argv=[sys.executable,'-m','primordial',command,str(p),'--json',*extra]
  r=subprocess.run(argv,cwd=ROOT,env=ENV,capture_output=True,text=True,timeout=15)
  try:data=json.loads(r.stdout)
  except ValueError:data={}
  good=(r.returncode==1 and data.get('diagnostic',{}).get('code')==code) if code else (r.returncode==0 and data.get(field)==want)
  good=good and not r.stderr
  records.append(dict(label=label,source=source,exit=r.returncode,stdout=r.stdout,stderr=r.stderr,expected_code=code,expected_value=want,matched=good));return data
 run('F1_exact',(OLD/'truncated_record.prm').read_text(),code='E_PARSE',command='check')
 for name,code in [('nominal_constructor_shadow','E_DUPLICATE'),('list_pattern_on_union','E_MATCH'),('constructor_pattern_on_list','E_MATCH')]:run('exact_'+name,(OLD/(name+'.prm')).read_text(),code=code)
 for i,end in enumerate(['Foo {','Foo {field:','Foo {field: [','identity<I64>(', 'match [1] {','match [1] {[]=>']):run('bounded_eof_'+str(i),'module main; task main()->I64 effects[]{return '+end,code='E_PARSE',command='check')
 reserved_cases={
 'union_constructor':'union U{Known} task main()->I64 effects[]{return 1;}',
 'type_parameter':'fn f<Ok>(x:Ok)->Ok{return x;} task main()->I64 effects[]{return 1;}',
 'function_parameter':'fn f(Ok:I64)->I64{return Ok;} task main()->I64 effects[]{return 1;}',
 'local_binding':'task main()->I64 effects[]{let Ok=2;return Ok;}',
 'pattern_binding':'task main()->I64 effects[]{return match Ok<I64>(2){Ok(Known)=>Known,Err(e)=>0};}',
 'runtime_intrinsic_binding':'task main()->I64 effects[]{let artifact_text=1;return artifact_text;}',
 }
 for label,body in reserved_cases.items():run('reserved_'+label,'module main; '+body,code='E_DUPLICATE',command='check')
 run('field_namespace_preserved','module main; record R{Ok:I64,Known:Text} task main()->I64 effects[]{return R{Ok:8,Known:"ab"}.Ok;}',want=8)
 run('nominal_nil_cons_preserved','module main; union U{nil,cons(I64)} task main()->I64 effects[]{return match cons(13){nil()=>0,cons(x)=>x};}',want=13)
 run('bool_kind_preserved','module main; task main()->I64 effects[]{return match false{true=>1,false=>2};}',want=2)
 # New Pattern AST flows through durable reference execution and replay.
 source='module main; task main(input:Text)->Text effects[store.write,store.read]{let text=match parse_i64(input){Ok(value)=>i64_text(value+1),Err(message)=>"invalid"};let evidence=remember(text);return artifact_text(evidence);}'
 db=pathlib.Path(td)/'runtime.sqlite'
 for label,input_,want in [('durable_match_ok','41','42'),('durable_match_error','wrong','invalid')]:
  extra=['--store',str(db),'--run-id',label,'--allow','store.write,store.read','--inputs',json.dumps({'input':input_})]
  run(label,source,want=want,extra=extra,field='result');run(label+'_replay',source,want=want,extra=extra,field='result')
 # Execute current public README guide, then diagnostic repair of input.
 public=ROOT/'language/examples/general/collections.prm'
 for label,inputs,want,code in [('readme_valid',{'input':[1,2,3]},6,None),('readme_invalid',{'input':[1,True,3]},None,'E_INPUT_TYPE'),('readme_repaired',{'input':[1,2,3]},6,None)]:
  run(label,public.read_text(),code=code,want=want,extra=['--inputs',json.dumps(inputs)])
(OUT/'repair-results.json').write_text(json.dumps(records,indent=2));print(json.dumps({'cases':len(records),'matched':sum(x['matched'] for x in records),'mismatches':[x for x in records if not x['matched']]},indent=2))
