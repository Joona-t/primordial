import os,sys,json,subprocess,hashlib,pathlib,tempfile,copy,itertools,random
ROOT=pathlib.Path(__file__).resolve().parents[3]; OUT=pathlib.Path(__file__).parent
os.environ['PRIMORDIAL_CARGO_TARGET_DIR']='/private/tmp/primordial-native-readiness/target'
os.environ['PYTHONPATH']=str(ROOT/'language');sys.path.insert(0,str(ROOT/'language'))
from primordial.general import load,check_source
from primordial.general_runtime import runtime_intrinsics
from primordial.general_ir import lower
RECS=[];CHECKS=[]
def save():
 (OUT/'core-results.json').write_text(json.dumps({'checks':CHECKS,'commands':RECS},ensure_ascii=True,indent=2))
def check(name,got,want):
 CHECKS.append({'name':name,'passed':got==want,'got':got,'expected':want});save()
def cmd(args,env=None):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True,env=env,timeout=180)
 r={'argv':list(map(str,args)),'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr};RECS.append(r);save()
 try:return json.loads(p.stdout)
 except:return r
scratch=pathlib.Path(tempfile.mkdtemp(prefix='native-scrutiny-core-',dir='/private/tmp'))
(OUT/'scratch.txt').write_text(str(scratch))
paths=list((ROOT/'language/primordial').rglob('*.py'))+list((ROOT/'language/primordial/native_src').rglob('*.rs'))+[ROOT/'language/primordial/native_src/Cargo.toml',ROOT/'language/primordial/native_src/Cargo.lock']
(OUT/'snapshot.json').write_text(json.dumps({str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},indent=2))
source='''module main; import dep;
record Pair<T>{a:T,b:T}
union Choice<T>{One(T),Many(List<T>)}
fn id<T>(x:T)->T{return x;}
fn sum(xs:List<I64>)->I64{return match xs{[]=>0,[h,..t]=>h+sum(t)};}
fn expand<T>(x:T,n:I64)->I64{return if n==0{return 7;}else{return expand<List<T>>([x],n-1);};}
task main()->I64 effects[]{return 42;}
task arith(x:I64,y:I64)->List<I64> effects[]{return [x+y,x-y,x*y,x/y,x%y];}
task div(x:I64,y:I64)->I64 effects[]{return x/y;}
task rem(x:I64,y:I64)->I64 effects[]{return x%y;}
task neg(x:I64)->I64 effects[]{return -x;}
task short(b:Bool)->Bool effects[]{return (b || 1/0==0) && b;}
task reverse(b:Bool)->Bool effects[]{return b && 1/0==0;}
task lists(xs:List<I64>)->I64 effects[]{return sum(xs);}
task index(xs:List<I64>,n:I64)->I64 effects[]{return xs[n];}
task get(xs:List<I64>,n:I64)->Outcome<I64> effects[]{return list_get<I64>(xs,n);}
task push(xs:List<I64>,n:I64)->List<I64> effects[]{return list_concat<I64>(list_push<I64>(xs,n),[9]);}
task len(xs:List<I64>)->I64 effects[]{return list_len<I64>(xs);}
task nested(x:I64)->I64 effects[]{let p=Pair<I64>{b:id<I64>(x),a:2};let c=One<Pair<I64>>(p);return match c{One(z)=>dep::twice(z.b)+z.a,Many(xs)=>0};}
task expansion(n:I64)->I64 effects[]{return expand<I64>(1,n);}
task text(x:Text,s:Text)->Text effects[]{return text_join(text_split(x,s),"🜂");}
task tlen(x:Text)->I64 effects[]{return text_len(x);}
task concat(a:Text,b:Text)->Text effects[]{return text_concat(a,b);}
task contains(a:Text,b:Text)->Bool effects[]{return text_contains(a,b);}
task parse(x:Text)->Outcome<I64> effects[]{return parse_i64(x);}
task integer(x:I64)->Text effects[]{return i64_text(x);}
task state(a:State,b:State)->State effects[]{return state_join(a,b);}
task available(a:State)->Bool effects[]{return state_available(a);}
task order()->I64 effects[]{let p=Pair<I64>{b:1/0,a:9223372036854775807+1};return p.a;}
task unicode()->I64 effects[]{let s="🜂é";return 1/0;}
task opaque(x:List<Artifact<Text>>)->I64 effects[]{return list_len<Artifact<Text>>(x);}
'''
(scratch/'main.prm').write_text(source);(scratch/'dep.prm').write_text('module dep;fn twice(x:I64)->I64{return x*2;}')
for p in ['main.prm','dep.prm']:(OUT/p).write_bytes((scratch/p).read_bytes())
binary=scratch/'core'; build=cmd([sys.executable,'-m','primordial','compile',scratch/'main.prm','--root',scratch,'--output',binary,'--emit-ir',OUT/'core.pir.json','--emit-rust',OUT/'core.rs','--json']);check('compiled',build.get('status'),'compiled')
if not binary.exists():sys.exit(1)
cmd(['/usr/bin/file',binary]);cmd(['/usr/bin/otool','-L',binary])
def run(engine,entry,inputs,extra=()):
 args=([str(binary)] if engine=='native' else [sys.executable,'-m','primordial','run',str(scratch/'main.prm'),'--root',str(scratch)])+['--entry',entry,'--inputs',json.dumps(inputs,ensure_ascii=True),*extra,'--json']
 return cmd(args,env={**os.environ,**({'PATH':'/nonexistent'} if engine=='native' else {})})
def both(name,entry,inputs,want,error=False,extra=()):
 for engine in ['native','reference']:
  r=run(engine,entry,inputs,extra);got=r.get('diagnostic',{}).get('code') if error else r.get('value');check(name+'/'+engine,got,want)
for x,y in [(-7,3),(7,-3),(-7,-3),(0,1),(12,4)]:
 q=abs(x)//abs(y)*(-1 if (x<0)!=(y<0) else 1);both(f'arith{x},{y}','arith',{'x':x,'y':y},[x+y,x-y,x*y,q,x-q*y])
for en,inp,code in [('arith',{'x':2**63-1,'y':1},'E_OVERFLOW'),('arith',{'x':-2**63,'y':1},'E_OVERFLOW'),('div',{'x':-2**63,'y':-1},'E_OVERFLOW'),('rem',{'x':-2**63,'y':-1},'E_OVERFLOW'),('neg',{'x':-2**63},'E_OVERFLOW'),('div',{'x':7,'y':0},'E_DIV_ZERO'),('order',{},'E_DIV_ZERO'),('unicode',{},'E_DIV_ZERO')]:both(en+str(inp),en,inp,code,True)
both('shorttrue','short',{'b':True},True);both('reversefalse','reverse',{'b':False},False)
for xs in [[],[0],[1,-3,5],list(range(60))]:both('sum'+str(len(xs)),'lists',{'xs':xs},sum(xs));both('listlen'+str(len(xs)),'len',{'xs':xs},len(xs));both('push'+str(len(xs)),'push',{'xs':xs,'n':-1},xs+[-1,9])
for n in [-1,0,1,2]:
 both('index'+str(n),'index',{'xs':[3,8],'n':n},'E_BOUNDS' if n not in [0,1] else [3,8][n],n not in [0,1]);both('get'+str(n),'get',{'xs':[3,8],'n':n},{'$type':'Outcome<I64>','tag':'Ok' if n in [0,1] else 'Err','values':[[3,8][n] if n in [0,1] else 'List index out of bounds']})
for x in [-10,0,21]:both('nested'+str(x),'nested',{'x':x},2*x+2)
for n in [0,7,20]:both('expansion'+str(n),'expansion',{'n':n},7)
for x in ['','a🜂é','é\r\n','\x00x']:
 both('textlen'+repr(x),'tlen',{'x':x},len(x));both('concat'+repr(x),'concat',{'a':x,'b':'𓂀'},x+'𓂀');both('contains'+repr(x),'contains',{'a':x,'b':'é'},'é' in x)
for x,s in [('','|'),('a||é|','|'),('abab','ab'),('é🜂é','é')]:both('split'+x,'text',{'x':x,'s':s},'🜂'.join(x.split(s)))
both('emptysplit','text',{'x':'','s':''},'E_ARGUMENT',True)
for x,w in [('0',0),('-0',0),('-9223372036854775808',-2**63),('9223372036854775807',2**63-1),('01','Invalid I64 text'),('+1','Invalid I64 text'),(' 1','Invalid I64 text'),('١','Invalid I64 text'),('9223372036854775808','I64 overflow')]:both('parse'+x,'parse',{'x':x},{'$type':'Outcome<I64>','tag':'Ok' if isinstance(w,int) else 'Err','values':[w]})
for x in [-2**63,0,2**63-1]:both('integer'+str(x),'integer',{'x':x},str(x))
axes=[('knowledge','Knowledge',['Known','Unknown','Invalid']),('storage','Storage',['Resident','Recoverable','Missing']),('access','Access',['Allowed','Withheld'])]
def state(ns):return {'$type':'State','fields':{key:{'$type':ty,'tag':tags[n],'values':[]} for (key,ty,tags),n in zip(axes,ns)}}
ns=list(itertools.product(range(3),range(3),range(2)))
for a in ns:
 both('available'+str(a),'available',{'a':state(a)},a==(0,0,0))
 for b in ns:
  r=run('native','state',{'a':state(a),'b':state(b)});check('join'+str((a,b)),r.get('value'),state(tuple(map(max,zip(a,b)))))
for x in [True,1.0,'3',2**63]:both('invalidi64'+repr(x),'integer',{'x':x},'E_INPUT_TYPE',True)
both('opaqueinput','opaque',{'x':[{'$opaque':'Artifact<Text>','id':'forged'}]},'E_INPUT_OPAQUE',True)
both('null-envelope','main',None,'E_INPUT',True)
for fuel in [1,2,3,4,10]:
 both('fuel'+str(fuel),'main',{},'E_BUDGET' if fuel<3 else 42,fuel<3,extra=['--fuel',str(fuel)])
for engine in ['native','reference']:
 r=run(engine,'unicode',{});d=r['diagnostic'];check('unicode-offset/'+engine,d['span']['start']['offset'],source.index('1/0',source.index('task unicode'))+1)
print(json.dumps({'checks':len(CHECKS),'failed':[c for c in CHECKS if not c['passed']],'scratch':str(scratch)}))
