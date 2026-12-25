import hashlib,json,os,pathlib,re,sqlite3,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[3];OUT=pathlib.Path(__file__).resolve().parent;ENV=dict(os.environ,PYTHONPATH=str(ROOT/'language'));records=[];checks=[]
def check(label,a,b):checks.append({'label':label,'actual':a,'expected':b,'matched':a==b})
def call(label,command,path,*args):
 p=subprocess.run([sys.executable,'-m','primordial',command,str(path),*args],capture_output=True,text=True,env=ENV,cwd=path.parent,timeout=20);records.append({'label':label,'command':[command,str(path),*args],'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr});return p
# Independent exact-lexeme scanner includes comments and original JSON escape spelling.
TOKEN=re.compile(r'#[^\n]*|"(?:\\.|[^"\\])*"|[A-Za-z_][A-Za-z_0-9]*|[0-9]+|->|=>|::|\.\.|==|!=|<=|>=|&&|\|\||[^\s]')
def stream(s):return TOKEN.findall(s)
with tempfile.TemporaryDirectory(prefix='editor-cli-audit-') as td:
 root=pathlib.Path(td);path=root/'main.prm'
 source='# introductory 🜂\nmodule main;task main()->I64 effects[]{let x=8;# exact trailing text  \nreturn x-3;}'
 expected='# introductory 🜂\nmodule main;\ntask main() -> I64 effects [] {\n    let x = 8;\n    # exact trailing text  \n    return x - 3;\n}\n'
 path.write_text(source);p=call('exact','fmt',path);check('exact_format',(p.returncode,p.stdout),(0,expected));p=call('check_requires_change','fmt',path,'--check','--json');check('check_requires_change',(p.returncode,json.loads(p.stdout)['diagnostic']['code']),(1,'E_FORMAT'));check('check_does_not_write',path.read_text(),source)
 path.chmod(0o640);p=call('write','fmt',path,'--write','--json');check('write_source',path.read_text(),expected);check('write_preserves_mode',path.stat().st_mode&0o777,0o640);p=call('check_canonical','fmt',path,'--check','--json');check('canonical_check',p.returncode,0);check('canonical_changed_flag',json.loads(p.stdout)['changed'],False)
 corpus=[('1+2*5','I64',11),('-11/4','I64',-2),('-11%4','I64',-3),('false && 1/0==0','Bool',False),('if true{return 19;}else{return 1/0;}','I64',19),('match [5,7]{[]=>0,[h,..tail]=>h+tail[0]}','I64',12),('match Err<I64>("bad"){Ok(v)=>v,Err(reason)=>text_len(reason)}','I64',3),('"#𓂀\\n\\u0061\\\""','Text','#𓂀\na"')]
 for i,(expr,typ,want) in enumerate(corpus):
  s=f'module main;# case {i}\ntask main()->{typ} effects[]{{return {expr};}}# eof';path.write_text(s);before=call('eval-before-'+str(i),'run',path,'--json');f=call('format-'+str(i),'fmt',path);check('lexeme_preservation_'+str(i),stream(f.stdout),stream(s));path.write_text(f.stdout);again=call('second-format-'+str(i),'fmt',path);after=call('eval-after-'+str(i),'run',path,'--json');check('format_idempotent_'+str(i),again.stdout,f.stdout);check('semantic_exact_'+str(i),(json.loads(before.stdout).get('value'),json.loads(after.stdout).get('value')),(want,want))
 # Comment boundaries/generic >= token splitting/nested record and list types.
 s='module main;record Box<T>{value:T}fn id<T>(x:T)->T{return x;}task main()->I64 effects[]{let xs:List<I64>=[];let b=Box<I64>{value:id<I64>(9)};return b.value+list_len<I64>(xs);}'
 lexemes=stream(s)
 for boundary in [1,5,12,23,35,len(lexemes)-2]:
  variant=' '.join(lexemes[:boundary])+' # note at boundary '+str(boundary)+'\n'+' '.join(lexemes[boundary:]);path.write_text(variant);f=call('comment-'+str(boundary),'fmt',path);check('comment_valid_'+str(boundary),f.returncode,0)
  if f.returncode==0:
   check('comment_sequence_'+str(boundary),stream(f.stdout),stream(variant));path.write_text(f.stdout);again=call('comment-second-'+str(boundary),'fmt',path);run=call('comment-eval-'+str(boundary),'run',path,'--json');check('comment_idempotence_'+str(boundary),again.stdout,f.stdout);check('comment_semantics_'+str(boundary),json.loads(run.stdout).get('value'),9)
 # True imported module formatting changes only requested file; closure still checks/runs.
 dep=root/'dep.prm';dep_source='module dep;fn calc<T>(x:T)->T{return x;}';dep.write_text(dep_source);s='module main;import dep;task main()->I64 effects[]{return dep::calc<I64>(27);}';path.write_text(s);f=call('import-format','fmt',path,'--root',str(root));path.write_text(f.stdout);p=call('import-run','run',path,'--root',str(root),'--json');check('import_semantics',json.loads(p.stdout).get('value'),27);check('import_untouched',dep.read_text(),dep_source)
 # Legacy executes before/after into separate fresh stores; no host precomputed result.
 legacy=root/'legacy.prm';s='task legacy effects[store.write]{let a=remember("#𓂀\\n");# retain legacy\nreturn a;}';legacy.write_text(s)
 a=call('legacy-before','run',legacy,'--store',str(root/'old.sqlite'),'--run-id','old','--allow','store.write','--json');f=call('legacy-format','fmt',legacy);legacy.write_text(f.stdout);b=call('legacy-after','run',legacy,'--store',str(root/'new.sqlite'),'--run-id','new','--allow','store.write','--json');check('legacy_runs',(a.returncode,b.returncode),(0,0));check('legacy_lexemes',stream(f.stdout),stream(s));check('legacy_idempotence',call('legacy-second','fmt',legacy).stdout,f.stdout)
 with sqlite3.connect(root/'old.sqlite') as c:old=c.execute('select id,body from artifacts').fetchall()
 with sqlite3.connect(root/'new.sqlite') as c:new=c.execute('select id,body from artifacts').fetchall()
 check('legacy_exact_artifact',new,old)
 # Changed formatted bytes must invalidate a durable general run, preserving old store.
 s='module main;task main()->Artifact<Text> effects[store.write]{return remember("pinned");}';path.write_text(s);db=root/'pinned.sqlite';a=call('pinned-before','run',path,'--store',str(db),'--run-id','pinned','--allow','store.write','--json');oldhash=hashlib.sha256(db.read_bytes()).hexdigest();call('pinned-format','fmt',path,'--write');b=call('pinned-resume','run',path,'--store',str(db),'--run-id','pinned','--allow','store.write','--json');check('format_invalidates_replay',(b.returncode,json.loads(b.stdout)['diagnostic']['code']),(1,'E_RUN_MISMATCH'));check('format_mismatch_store_unchanged',hashlib.sha256(db.read_bytes()).hexdigest(),oldhash)
 # Error categories and exact scalar anchor offsets, independent registry/schema checks.
 registry=json.loads((ROOT/'language/design/editor/diagnostic-codes.json').read_text())['codes'];required={'schema','code','message','severity','line','column','module','source','span'}
 fixtures=[('syntax','module main; task main()->I64 effects[]{return ','check','E_PARSE',None),('unicode_type','module main; fn take(x:I64)->I64{return x;} task main()->I64 effects[]{let s="𓂀🜂";return take("bad");}','check','E_TYPE','"bad"'),('effect','module main; task main()->Artifact<Text> effects[]{return remember("x");}','check','E_EFFECT_MISSING','remember'),('runtime_div','module main; task main()->I64 effects[]{return 7/0;}','run','E_DIV_ZERO','/'),('runtime_overflow','module main; task main()->I64 effects[]{return 9223372036854775807+1;}','run','E_OVERFLOW','+')]
 for label,s,cmd,code,anchor in fixtures:
  path.write_text(s);p=call(label,cmd,path,'--json');d=json.loads(p.stdout)['diagnostic'];check('error_code_'+label,(p.returncode,d['code']),(1,code));check('schema_'+label,(set(d),d['schema'],d['severity']),(required,'primordial-diagnostic-1','error'));check('registry_'+label,code in registry,True)
  off=len(s) if anchor is None else s.index(anchor);length=0 if anchor is None else len(anchor);check('span_'+label,d['span'],{'start':{'line':1,'column':off+1,'offset':off},'end':{'line':1,'column':off+length+1,'offset':off+length}})
  if label in ['syntax','unicode_type','effect']:
   old=path.read_bytes();badfmt=call('invalid-write-'+label,'fmt',path,'--write','--json');check('invalid_fmt_code_'+label,(badfmt.returncode,json.loads(badfmt.stdout)['diagnostic']['code']),(1,code));check('invalid_fmt_no_write_'+label,path.read_bytes()==old,True)
 s='module main; task main()->Artifact<Text> effects[store.write]{return remember("x");}';path.write_text(s);p=call('authority','run',path,'--store',str(root/'denied.sqlite'),'--run-id','denied','--json');d=json.loads(p.stdout)['diagnostic'];check('authority_locationless',(d['code'],d['span'],d['line'],d['column']),('E_PERMISSION',None,0,0))
 path.write_bytes(b'\xff');p=call('invalid_utf8','check',path,'--json');d=json.loads(p.stdout)['diagnostic'];check('encoding_locationless',(d['code'],d['span']),('E_ENCODING',None))
# Convert sets only for evidence serialization.
(OUT/'cli-results.json').write_text(json.dumps(records,indent=2));(OUT/'cli-checks.json').write_text(json.dumps(checks,indent=2,default=lambda x:sorted(x) if isinstance(x,set) else str(x)));print(json.dumps({'checks':len(checks),'passed':sum(x['matched'] for x in checks),'failed':[x for x in checks if not x['matched']]},indent=2,default=str))
