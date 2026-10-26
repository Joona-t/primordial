import hashlib,json,os,pathlib,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[3];OUT=pathlib.Path(__file__).resolve().parent;ENV=dict(os.environ,PYTHONPATH=str(ROOT/'language'));records=[]
with tempfile.TemporaryDirectory(prefix='primordial-scrutiny-extra-') as td:
 p=pathlib.Path(td)/'main.prm'; db=pathlib.Path(td)/'must-not-exist.sqlite'
 def run(label,source,extra=()):
  p.write_text(source);(OUT/(label+'.prm')).write_text(source)
  argv=[sys.executable,'-m','primordial','run',str(p),'--json',*extra];r=subprocess.run(argv,env=ENV,cwd=ROOT,capture_output=True,text=True)
  records.append({'label':label,'argv':argv,'source':source,'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr,'db_exists':db.exists()});return r
 run('reject_before_effects','module main; task main()->I64 effects[store.write]{let a=remember("must not be stored");return match Ok<I64>(1){Ok(v)=>v};}', ['--store',str(db),'--run-id','before-effects','--allow','store.write'])
 run('repair_bad','module main; task main()->I64 effects[]{return match parse_i64("23"){Ok(v)=>v};}')
 run('repair_good','module main; task main()->I64 effects[]{return match parse_i64("23"){Ok(v)=>v,Err(e)=>0};}')
 run('empty_annotated','module main; task main()->I64 effects[]{let xs:List<List<I64>>=[];return list_len<List<I64>>(xs);}')
 run('nested_generic_function','module main; record Box<T>{value:T} fn box<T>(x:T)->Box<List<T>>{return Box<List<T>>{value:[x]};} task main()->I64 effects[]{return box<I64>(8).value[0]+text_len(box<Text>("xy").value[0]);}')
 run('undeclared_authority','module main; task main()->Artifact<Text> effects[]{return remember("x");}', ['--store',str(db),'--run-id','authority','--allow','store.write'])
 run('declared_without_grant','module main; task main()->Artifact<Text> effects[store.write]{return remember("x");}', ['--store',str(db),'--run-id','authority'])
(OUT/'supplement.json').write_text(json.dumps(records,indent=2));print(json.dumps(records,indent=2))
files=['language/SPEC-v1.md','language/primordial/general/parser.py','language/primordial/general/checker.py','language/primordial/general/evaluator.py','language/primordial/general/model.py','language/primordial/__main__.py','language/README.md','language/design/core.md']
snapshot={str(f):{'sha256':hashlib.sha256((ROOT/f).read_bytes()).hexdigest(),'mtime_ns':(ROOT/f).stat().st_mtime_ns} for f in files};(OUT/'snapshot.json').write_text(json.dumps(snapshot,indent=2))
