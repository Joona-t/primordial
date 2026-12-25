import os,sys,pathlib,json,copy,subprocess,hashlib
OUT=pathlib.Path(__file__).parent;ROOT=OUT.parents[2];sys.path.insert(0,str(ROOT/'language'))
from primordial.general import check_source
from primordial.general_runtime import runtime_intrinsics
from primordial.general_ir import lower
CHECKER='/private/tmp/primordial-native-readiness/target/debug/primordial-native-checker'
results=[]
def test(name,raw,expected=None):
 p=subprocess.run([CHECKER],input=raw if isinstance(raw,bytes) else json.dumps(raw).encode(),capture_output=True,timeout=30)
 try:r=json.loads(p.stdout)
 except:r={'raw':p.stdout.decode(errors='replace')}
 passed=p.returncode==0 if expected is None else p.returncode==1 and r.get('diagnostic',{}).get('code')==expected
 results.append({'name':name,'passed':passed,'expected':expected or 'valid','returncode':p.returncode,'result':r,'stderr':p.stderr.decode()})
 if expected is not None:(OUT/'ir-cases').mkdir(exist_ok=True);(OUT/'ir-cases'/f'{name}.json').write_bytes(raw if isinstance(raw,bytes) else json.dumps(raw).encode())
def nodes(n):
 yield n
 for c in n['children']:yield from nodes(c)
base=json.loads((OUT/'core.pir.json').read_text());test('valid-independent-source',base)
def mut(name,edit,code):
 b=copy.deepcopy(base);edit(b);test(name,b,code)
def decl(b,n):return next(d for d in b['declarations'] if d['name']==n)
def node(b,d,k):return next(x for x in nodes(decl(b,d)['body']) if x['kind']==k)
T=lambda n:{'name':n,'args':[]}
mut('wrong-literal-type',lambda b:node(b,'main','literal').update(type=T('Text')),'E_IR_TYPE')
mut('wrong-operand',lambda b:node(b,'arith','name').update(data='missing'),'E_IR_TYPE')
mut('unary-op',lambda b:node(b,'neg','unary').update(data='~'),'E_IR_OPCODE')
mut('binary-op',lambda b:node(b,'arith','binary').update(data='**'),'E_IR_OPCODE')
mut('wrong-call-resolution',lambda b:node(b,'nested','call')['data'].update(resolved=['intrinsic','remember']),'E_IR_CALL')
mut('unknown-function',lambda b:node(b,'nested','call')['data'].update(name='missing'),'E_IR_CALL')
mut('type-arity',lambda b:node(b,'nested','call')['data'].update(type_args=[]),'E_IR_CALL')
mut('field-duplicate',lambda b:node(b,'nested','record')['data'].update(fields=['a','a']),'E_IR_FIELDS')
mut('field-missing',lambda b:node(b,'nested','record')['data'].update(fields=['a']),'E_IR_FIELDS')
mut('field-unknown',lambda b:node(b,'nested','field').update(data='missing'),'E_IR_TYPE')
mut('pattern-kind',lambda b:node(b,'sum','match')['data'][0].update(kind='constructor'),'E_IR_MATCH')
mut('pattern-duplicate',lambda b:node(b,'sum','match')['data'][1].update(name='nil'),'E_IR_MATCH')
mut('pattern-missing',lambda b:(node(b,'sum','match')['data'].pop(),node(b,'sum','match')['children'].pop()),'E_IR_EXHAUSTIVE')
mut('forged-annotation',lambda b:node(b,'nested','block')['data'][0].update(annotation=T('Text')),'E_IR_TYPE')
mut('span-offset',lambda b:decl(b,'main')['at'].update(offset=999999),'E_IR_SPAN')
mut('span-line',lambda b:node(b,'main','literal')['at'].update(line=999),'E_IR_SPAN')
mut('span-module',lambda b:node(b,'main','literal')['at'].update(module='dep'),'E_IR_SPAN')
mut('shadow-builtin',lambda b:decl(b,'id').update(name='remember'),'E_IR_SCOPE')
mut('shadow-constructor',lambda b:decl(b,'id').update(name='Ok'),'E_IR_SCOPE')
mut('unknown-schema',lambda b:b.update(extra=True),'E_IR_SCHEMA')
mut('missing-nullable',lambda b:decl(b,'Pair')['members'][0].pop('payload'),'E_IR_SCHEMA')
mut('unknown-version',lambda b:b.update(semantics='unknown'),'E_IR_VERSION')
mut('hash-forgery',lambda b:b.update(closure_hash='0'*64),'E_IR_HASH')
mut('import-missing',lambda b:b['modules'][0]['imports'].append('absent'),'E_IR_TYPE')
mut('fn-has-effect',lambda b:decl(b,'id').update(effects=['store.write']),'E_IR_SCHEMA')
mut('unknown-effect',lambda b:decl(b,'main').update(effects=['system.exec']),'E_IR_EFFECT')
mut('foreign-opaque',lambda b:b['externs'].append({'name':'foreign_x','params':[],'result':{'name':'Artifact','args':[T('Text')]},'type_params':[],'effects':['foreign.call']}),'E_IR_EXTERN')
p=lower(check_source('module main;task main()->Artifact<Text> effects[store.write]{return remember("x");}',intrinsics=runtime_intrinsics()));test('valid-effect',p);p['declarations'][0]['effects']=[];test('undeclared-effect',p,'E_IR_EFFECT')
for name,raw in [('duplicate',b'{"format":1,"format":2}'),('nonfinite',b'{"x":NaN}'),('depth',b'['*2050+b'0'+b']'*2050),('surrogate',b'{"x":"\\ud800"}')]:test(name,raw,'E_IR_SCHEMA')
vectors=json.loads((ROOT/'ops/decisions/canonical-codec-vectors.json').read_text())
for v in vectors['positive_cases']:
 tmp=OUT/'canonical-input.json';tmp.write_text(v['input_json']);p=subprocess.run([CHECKER,str(tmp),'--canonical'],capture_output=True,text=True);r=json.loads(p.stdout);results.append({'name':'canonical/'+v['id'],'passed':p.returncode==0 and r.get('canonical')==v['expected_canonical'] and r.get('sha256')==v['expected_sha256_utf8'],'result':r})
(OUT/'ir-results.json').write_text(json.dumps(results,indent=2));print(json.dumps({'checks':len(results),'failed':[r for r in results if not r['passed']]}))
