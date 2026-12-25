import os,sys,json,pathlib,subprocess,tempfile,hashlib,copy,sqlite3
OUT=pathlib.Path(__file__).parent;ROOT=OUT.parents[2];os.environ['PYTHONPATH']=str(ROOT/'language');os.environ['PRIMORDIAL_CARGO_TARGET_DIR']='/private/tmp/primordial-native-readiness/target';sys.path.insert(0,str(ROOT/'language'))
from primordial.general import check_source,load,evaluate
from primordial.general_ir import lower
from primordial.general_runtime import runtime_intrinsics
from primordial.frontend import Diagnostic
C=[];R=[]
def save():(OUT/'followup-results.json').write_text(json.dumps({'checks':C,'commands':R},indent=2))
def ck(n,g,w):C.append({'name':n,'passed':g==w,'got':g,'expected':w});save()
def cmd(args,raw=None,native=False):
 p=subprocess.run(list(map(str,args)),input=raw,text=True,capture_output=True,timeout=180,env={**os.environ,**({'PATH':'/nonexistent'} if native else {})});R.append({'argv':list(map(str,args)),'stdin':raw,'rc':p.returncode,'stdout':p.stdout,'stderr':p.stderr});save()
 try:return json.loads(p.stdout)
 except:return {'exit':p.returncode,'stderr':p.stderr}
scratch=pathlib.Path(tempfile.mkdtemp(prefix='native-scrutiny-followup-',dir='/private/tmp'));source=scratch/'edge.prm';binary=scratch/'edge';source.write_text('''module edge;
record Empty {}
fn choose(x:Bool)->Unit{return match x{true=>unit,false=>unit};}
task main()->I64 effects[]{return 42;}
task order(a:Text,b:Text)->List<Bool> effects[]{return [a<b,a<=b,a>b,a>=b,a==b,a!=b];}
task lexical(x:I64,b:Bool)->I64 effects[]{let n=x;let v=if b{let n=n+2;return n;}else{let n=n-2;return n;};return n+v;}
task units(b:Bool)->Empty effects[]{let u=choose(b);return Empty{};}
task deep<T>(x:T)->I64 effects[]{return deep<List<T>>([x]);}
task expansion()->I64 effects[]{return deep<I64>(1);}
''');(OUT/'edge.prm').write_bytes(source.read_bytes());cmd([sys.executable,'-m','primordial','compile',source,'--output',binary,'--json'])
def run(en,entry,inp,extra=()):return cmd(([binary] if en=='native' else [sys.executable,'-m','primordial','run',source])+['--entry',entry,'--inputs',json.dumps(inp),'--json',*extra],native=en=='native')
for en in ['native','reference']:
 for a,b in [('é','é'),('🜂','\ue000'),('',''),('Z','a')]:ck('text-order/'+en+repr((a,b)),run(en,'order',{'a':a,'b':b}).get('value'),[a<b,a<=b,a>b,a>=b,a==b,a!=b])
 for b in [True,False]:ck('lexical/'+en+str(b),run(en,'lexical',{'x':7,'b':b}).get('value'),16 if b else 12);ck('unit-boolmatch/'+en+str(b),run(en,'units',{'b':b}).get('value'),{'$type':'edge::Empty','fields':{}})
 ck('null-corrected/'+en,run(en,'main',None).get('value'),42)
 for raw in ['{"x":NaN}',r'{"x":"\ud800"}']:
  db=scratch/f'invalid-{en}-{len(R)}.sqlite';r=cmd(([binary] if en=='native' else [sys.executable,'-m','primordial','run',source])+['--entry','lexical','--inputs',raw,'--store',db,'--run-id','invalid','--json'],native=en=='native');ck('invalid-decoding/'+en+raw,r.get('diagnostic',{}).get('code'),'E_INPUT' if en=='native' else 'E_INPUT');ck('no-provider-invalid/'+en+raw,not db.exists() or sqlite3.connect(db).execute('select count(*) from g_intents').fetchone()[0]==0,True)
# Properly shaped malformed scalar inputs: documented difference is decoding vs typed stage.
for raw in ['{"x":NaN,"b":true}',r'{"x":"\ud800","b":true}']:
 for en in ['native','reference']:
  db=scratch/f'scalar-{en}-{len(R)}.sqlite';r=cmd(([binary] if en=='native' else [sys.executable,'-m','primordial','run',source])+['--entry','lexical','--inputs',raw,'--store',db,'--run-id','invalid','--json'],native=en=='native');ck('scalar-category/'+en+raw,r.get('diagnostic',{}).get('code'),'E_INPUT' if en=='native' else 'E_INPUT_TYPE');ck('scalar-store/'+en+raw,db.exists(),en=='reference')
ck('duplicate-last-wins',cmd([binary,'--entry','lexical','--inputs','{"x":1,"x":9,"b":true}'],native=True).get('value'),20)
# Explicit depth limit through native CLI and reference evaluator API; same source.
program=load(source,intrinsics=runtime_intrinsics())
for fuel in [10,40]:
 rr=[]
 for en in ['native','reference']:rr.append(run(en,'expansion',{},['--fuel',str(fuel)])['diagnostic']['code'])
 ck('generic-expansion-fuel'+str(fuel),rr,['E_BUDGET','E_BUDGET'])
r=run('native','expansion',{},['--depth-limit','5']);ck('native-expansion-depth',r['diagnostic']['code'],'E_RECURSION')
try:evaluate(program,entry='expansion',depth_limit=5);code=None
except Diagnostic as e:code=e.code
ck('reference-expansion-depth',code,'E_RECURSION')
# Original worker payload used spaces; documented sum syntax is comma separated. Preserve old results and retest valid jobs.
aroot=pathlib.Path((OUT/'apps-scratch.txt').read_text())
for first,second in [('native','reference'),('reference','native')]:
 db=scratch/f'worker-{first}.sqlite'
 def app(en,entry,inp,rid):return cmd(([aroot/'worker'] if en=='native' else [sys.executable,'-m','primordial','run',ROOT/'language/apps/worker.prm','--root',ROOT/'language/apps'])+['--entry',entry,'--inputs',json.dumps(inp),'--store',db,'--run-id',rid,'--capabilities',aroot/'caps.json','--json'],native=en=='native')
 ck('sum-corrected-enqueue/'+first,app(first,'enqueue',{'queue':'jobs','id':'valid','operation':'sum','payload':'-7,3,20','expected':0},'enqueue').get('result'),{'$type':'Outcome<I64>','tag':'Ok','values':[0]})
 ck('sum-corrected-pause1/'+first,app(first,'main',{'queue':'jobs','expected':1},'work').get('status'),'paused');ck('sum-corrected-pause2/'+first,app(second,'main',{'queue':'jobs','expected':1},'work').get('status'),'paused');r=app(first,'main',{'queue':'jobs','expected':1},'work');ck('sum-corrected-status/'+first,r['result']['values'][0]['fields']['status'],'complete')
 with sqlite3.connect(db) as c:ck('sum-corrected-output/'+first,c.execute('select text from g_outbox').fetchall(),[('valid:16',)])
# No-verifier host callback uses E_RECONCILE_UNSUPPORTED by published implementation API (CLI uses E_RECEIPT_UNVERIFIED).
old=json.loads((OUT/'host-results.json').read_text());r=next(r for r in old['commands'] if r['request'].get('action')=='reconcile-without-verifier');ck('no-verifier-corrected-category',json.loads(r['stdout'])['code'],'E_RECONCILE_UNSUPPORTED')
checker='/private/tmp/primordial-native-readiness/target/debug/primordial-native-checker'
ir=lower(check_source('module main;task main()->I64 effects[]{return 1;}',intrinsics=runtime_intrinsics()));n=ir['declarations'][0]['body'];lit=n['children'][0]
for _ in range(514):lit={'kind':'if','at':n['at'],'type':{'name':'I64','args':[]},'data':None,'children':[{'kind':'literal','at':n['at'],'type':{'name':'Bool','args':[]},'data':True,'children':[]},lit,copy.deepcopy(n['children'][0])]}
ir['declarations'][0]['body']['children'][0]=lit;sys.setrecursionlimit(10000);r=cmd([checker],json.dumps(ir));ck('expression-depth',r.get('diagnostic',{}).get('code'),'E_IR_LIMIT')
print(json.dumps({'checks':len(C),'failed':[c for c in C if not c['passed']]}))
