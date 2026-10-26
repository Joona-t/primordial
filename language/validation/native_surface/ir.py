from common import *
import copy
base=json.loads((OUT/'pure.ir.json').read_text()); checker=Path(ENV['PRIMORDIAL_CARGO_TARGET_DIR'])/'debug/primordial-native-checker'
# Checker was built independently by public compiler; invoke native binary directly with Python unavailable.
def verify(name,obj,want):
 path=OUT/('ir-'+name+'.json');path.write_text(obj if isinstance(obj,str) else json.dumps(obj))
 r=command([checker,path],native=True);check(name,r.get('diagnostic',{}).get('code','ok'),want)
def decl(ir,name):return next(d for d in ir['declarations'] if d['name']==name)
def node(n,kind):
 if n['kind']==kind:return n
 for c in n['children']:
  r=node(c,kind)
  if r:return r
verify('baseline',base,'ok')
def mutate(name,action,code):
 b=copy.deepcopy(base);action(b);verify(name,b,code)
mutate('operand',lambda b:node(decl(b,'math')['body'],'binary')['children'][0].update(type={'name':'Bool','args':[]}), 'E_IR_TYPE')
mutate('unknown_function',lambda b:node(decl(b,'arguments')['body'],'call')['data'].update(resolved=['function','main::gone']),'E_IR_CALL')
mutate('duplicate_field',lambda b:node(decl(b,'fields')['body'],'record')['data'].update(fields=['b','b']),'E_IR_FIELDS')
mutate('branch_missing',lambda b:node(decl(b,'nested')['body'],'if')['children'].pop(),'E_IR_SCHEMA')
mutate('source_offset',lambda b:decl(b,'main')['body']['at'].update(offset=999999),'E_IR_SPAN')
mutate('source_column',lambda b:decl(b,'main')['body']['at'].update(column=999999),'E_IR_SPAN')
mutate('source_module',lambda b:decl(b,'main')['body']['at'].update(module='unknown'),'E_IR_SPAN')
mutate('claims',lambda b:decl(b,'main')['body'].update(type={'name':'Text','args':[]}), 'E_IR_TYPE')
mutate('builtin_shadow',lambda b:decl(b,'sum').update(name='text_len'),'E_IR_SCOPE')
mutate('missing_schema',lambda b:decl(b,'Pair').pop('body'),'E_IR_SCHEMA')
mutate('unknown_schema',lambda b:b.update(unchecked=True),'E_IR_SCHEMA')
mutate('format',lambda b:b.update(format='primordial-ir-17'),'E_IR_VERSION')
mutate('hash',lambda b:b.update(closure_hash='0'*64),'E_IR_HASH')
mutate('unknown_opcode',lambda b:decl(b,'main')['body'].update(kind='execute_host'),'E_IR_OPCODE')
mutate('bad_pattern',lambda b:node(decl(b,'sum')['body'],'match')['data'][0].update(kind='constructor'),'E_IR_MATCH')
def no_arm(b):
 n=node(decl(b,'sum')['body'],'match');n['data'].pop();n['children'].pop()
mutate('nonexhaustive',no_arm,'E_IR_EXHAUSTIVE')
verify('duplicate','{"format":1,"format":2}','E_IR_SCHEMA');verify('depth','['*2049+'0'+']'*2049,'E_IR_SCHEMA')
# Public CLI verify is separately exercised rather than only direct checker.
r=command([PY,'-m','primordial','verify',OUT/'pure.ir.json','--json']);check('public_verify',r.get('status'),'verified')
# Imported function visibility: remove direct dependency while retaining closure integrity? Recompute hash would trust compiler.
# Change a call to the transitive function of a separately compiled three-module source below.
s=(OUT/'visibility');s.mkdir(exist_ok=True)
(s/'a.prm').write_text('module a;import b;task main()->I64 effects[]{return b::f();}')
(s/'b.prm').write_text('module b;import c;fn f()->I64{return c::g();}')
(s/'c.prm').write_text('module c;fn g()->I64{return 27;}')
from primordial.general import load
from primordial.general_runtime import runtime_intrinsics
from primordial.general_ir import lower
ir=lower(load(s/'a.prm'));verify('visibility_valid',ir,'ok')
n=node(decl(ir,'main')['body'],'call');n['data'].update(name='c::g',resolved=['function','c::g']);verify('visibility_invalid',ir,'E_IR_CALL')
src='module effect;task main()->Artifact<Text> effects[store.write]{let x:Text="v";return remember(x);}'
(s/'effect.prm').write_text(src);ir=lower(load(s/'effect.prm',intrinsics=runtime_intrinsics()));verify('effect_valid',ir,'ok');noeffect=copy.deepcopy(ir);decl(noeffect,'main')['effects']=[];verify('effect_missing',noeffect,'E_IR_EFFECT')
claim=copy.deepcopy(ir);decl(claim,'main')['body']['data'][0]['annotation']={'name':'I64','args':[]};verify('annotation',claim,'E_IR_TYPE')
save('ir-checks')
