import ast,hashlib,json,pathlib,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[3];OUT=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/'language'))
from primordial.general import load,evaluate
from primordial.frontend import Diagnostic
results=[]
def observe(label,got,want):results.append({'label':label,'actual':got,'expected':want,'matched':got==want})
with tempfile.TemporaryDirectory(prefix='editor-loader-audit-') as td,tempfile.TemporaryDirectory(prefix='editor-loader-outside-') as od:
 root=pathlib.Path(td);main=root/'main.prm';dep=root/'dep.prm';main.write_text('module main;import dep;task main()->I64 effects[]{return dep::value();}');dep.write_text('module dep;fn value()->I64{return 7;}');replacement='module dep;fn value()->I64{return 13;}'
 before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [main,dep]};original=load(main,root=root);overlay=load(main,root=root,source_overrides={dep:replacement});observe('overlay_evaluation',evaluate(overlay),13);observe('disk_evaluation',evaluate(original),7);observe('overlay_distinct_identity',overlay.closure_hash!=original.closure_hash,True)
 outside=pathlib.Path(od)/'outside.prm';outside.write_text('module outside;');escape=root/'escape.prm';escape.symlink_to(outside)
 cases=[('missing',{root/'missing.prm':'module missing;'},'E_IMPORT'),('directory',{root:'module directory;'},'E_IMPORT'),('outside',{outside:'module outside;'},'E_IMPORT'),('symlink_escape',{escape:'module outside;'},'E_IMPORT'),('duplicate_identity',{dep:replacement,str(dep):replacement},'E_IMPORT'),('wrong_module',{dep:'module renamed;fn value()->I64{return 13;}'},'E_IMPORT'),('source_too_large',{dep:'module dep;#'+'x'*1048576},'E_LIMIT'),('non_text',{dep:True},'E_ENCODING'),('invalid_scalar',{dep:'\ud800'},'E_ENCODING'),('cycle',{dep:'module dep;import main;fn value()->I64{return 7;}'},'E_IMPORT_CYCLE')]
 for label,overrides,expected in cases:
  try:load(main,root=root,source_overrides=overrides);code='ACCEPTED'
  except Diagnostic as e:code=e.code
  observe(label,code,expected)
 observe('overlay_never_writes',{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [main,dep]},before)
 # Every direct static diagnostic code in production Python should be registered.
 registry=json.loads((ROOT/'language/design/editor/diagnostic-codes.json').read_text())['codes'];seen={}
 for p in (ROOT/'language/primordial').rglob('*.py'):
  tree=ast.parse(p.read_text())
  for n in ast.walk(tree):
   if isinstance(n,ast.Call) and n.args and isinstance(n.args[0],ast.Constant) and isinstance(n.args[0].value,str) and n.args[0].value.startswith('E_') and isinstance(n.func,ast.Name) and n.func.id in {'Diagnostic','fail'}:seen.setdefault(n.args[0].value,[]).append(str(p.relative_to(ROOT))+':'+str(n.lineno))
 missing={k:v for k,v in seen.items() if k not in registry};observe('static_diagnostic_codes_registered',missing,{})
(OUT/'loader-checks.json').write_text(json.dumps(results,indent=2));(OUT/'code-registry-audit.json').write_text(json.dumps({'static_codes':seen,'unregistered':missing},indent=2));print(json.dumps({'checks':len(results),'passed':sum(x['matched'] for x in results),'failed':[x for x in results if not x['matched']]},indent=2))
