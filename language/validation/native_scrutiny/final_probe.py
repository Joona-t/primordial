import os,sys,pathlib,tempfile,subprocess,json,copy,hashlib,concurrent.futures
OUT=pathlib.Path(__file__).parent;ROOT=OUT.parents[2];sys.path.insert(0,str(ROOT/'language'));os.environ['PYTHONPATH']=str(ROOT/'language');os.environ['PRIMORDIAL_CARGO_TARGET_DIR']='/private/tmp/primordial-native-readiness/target'
from primordial.general import load
from primordial.general_ir import lower
C=[];R=[]
def save():(OUT/'final-results.json').write_text(json.dumps({'checks':C,'commands':R},indent=2))
def ck(n,g,w):C.append({'name':n,'passed':g==w,'got':g,'expected':w});save()
def cmd(a,raw=None):
 p=subprocess.run(list(map(str,a)),input=raw,capture_output=True,text=True,timeout=180);r={'argv':list(map(str,a)),'stdin':raw,'rc':p.returncode,'stdout':p.stdout,'stderr':p.stderr};R.append(r);save()
 try:return json.loads(p.stdout)
 except:return r
scratch=pathlib.Path(tempfile.mkdtemp(prefix='native-scrutiny-final-',dir='/private/tmp'))
# Two overlapping public compiler calls must retain distinct requested program identity through artifact copying.
for n in [17,29]:(scratch/f'm{n}.prm').write_text(f'module m{n};task main(x:I64)->I64 effects[]{{return x+{n};}}')
with concurrent.futures.ThreadPoolExecutor(2) as ex:
 fs=[ex.submit(cmd,[sys.executable,'-m','primordial','compile',scratch/f'm{n}.prm','--output',scratch/f'bin{n}','--json']) for n in [17,29]]
 builds=[f.result() for f in fs]
for n,b in zip([17,29],builds):
 ck('concurrent-built'+str(n),b.get('status'),'compiled');r=cmd([scratch/f'bin{n}','--inputs','{"x":6}']);ck('concurrent-identity'+str(n),r.get('value'),6+n)
ck('distinct-binary-hashes',hashlib.sha256((scratch/'bin17').read_bytes()).hexdigest()!=hashlib.sha256((scratch/'bin29').read_bytes()).hexdigest(),True)
# Inputs are genuine runtime input, and finite CLI timeout rejection precedes mutation.
db=scratch/'timeout.sqlite';r=cmd([scratch/'bin17','--inputs','{"x":6}','--store',db,'--run-id','r','--timeout','1e300']);ck('finite-host-deadline',r.get('diagnostic',{}).get('code'),'E_BUDGET');ck('finite-host-deadline-no-store',db.exists(),False)
for path,body in [('main.prm','module main;import dep;task main()->I64 effects[]{return dep::f();}'),('dep.prm','module dep;import hidden;fn f()->I64{return hidden::secret();}'),('hidden.prm','module hidden;fn secret()->I64{return 7;}')]: (scratch/path).write_text(body)
ir=lower(load(scratch/'main.prm'));checker='/private/tmp/primordial-native-readiness/target/debug/primordial-native-checker'
ck('visibility-valid',cmd([checker],json.dumps(ir)).get('status'),'verified')
call=next(d for d in ir['declarations'] if d['module']=='main')['body']['children'][0];call['data']['name']='hidden::secret';call['data']['resolved']=['function','hidden::secret'];ck('transitive-import-not-visible',cmd([checker],json.dumps(ir)).get('diagnostic',{}).get('code'),'E_IR_CALL')
# Bad source typing never creates a CPU output.
for i,(body,code) in enumerate([('task main()->I64 effects[]{return true;}','E_TYPE'),('record R{x:I64}task main()->R effects[]{return R{};}','E_FIELDS'),('task main()->I64 effects[]{return match Ok<I64>(1){Ok(v)=>v};}','E_EXHAUSTIVE'),('task main()->Artifact<Text> effects[]{return remember("x");}','E_EFFECT_MISSING')]):
 p=scratch/f'bad{i}.prm';p.write_text('module bad;'+body);out=scratch/f'bad{i}';r=cmd([sys.executable,'-m','primordial','compile',p,'--output',out,'--json']);ck('bad-source-'+str(i),r.get('diagnostic',{}).get('code'),code);ck('no-bad-binary-'+str(i),out.exists(),False)
# Native fixed limits reject before mutation with no broad valid-type exemption.
print(json.dumps({'checks':len(C),'failed':[c for c in C if not c['passed']]}))
