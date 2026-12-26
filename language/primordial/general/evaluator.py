# SPDX-License-Identifier: AGPL-3.0-or-later
"""Reference evaluation with checked integers and explicit host-effect boundary."""
import copy
from contextlib import contextmanager
import re
import sys
from .model import *

# Host frames the reference spends per language construct, measured on CPython 3.11 and 3.15
# (reports/native_repair_1.md): one function frame costs 8 host frames plus 2 per nested
# expression, 3 where a list comprehension sits between (3.11 call/list arguments).
HOST_FRAMES_PER_NESTING=3
HOST_FRAMES_PER_CALL=8
HOST_FRAMES_SLACK=2048  # value validation/copy (nesting<=128), intrinsics and host callbacks below the deepest frame

def expression_nesting(program):
    """Deepest expression chain in any function body, found without host recursion."""
    deepest=0
    for d in program.functions.values():
        stack=[(d.body,1)] if getattr(d,'body',None) is not None else []
        while stack:
            e,n=stack.pop()
            if n>deepest: deepest=n
            for part in list(e.args)+(e.value if type(e.value) is list else []):
                for x in (part if type(part) is tuple else (part,)):
                    if isinstance(x,Expr): stack.append((x,n+1))
    return deepest

def host_recursion_frames(program,depth_limit):
    """Host frames that depth_limit language frames of this program can need, so the language bound fires first."""
    return (depth_limit+1)*(HOST_FRAMES_PER_NESTING*expression_nesting(program)+HOST_FRAMES_PER_CALL)+HOST_FRAMES_SLACK

@contextmanager
def host_stack(frames):
    """Raise the host recursion limit for one evaluation so E_RECURSION reports the language bound; restore it after."""
    old=sys.getrecursionlimit();depth=0;frame=sys._getframe()
    while frame is not None: depth+=1;frame=frame.f_back
    sys.setrecursionlimit(max(old,depth+frames))
    try: yield
    finally: sys.setrecursionlimit(old)

def tagged(ty,tag,*values): return {'$type':str(ty),'tag':tag,'values':list(values)}

def validate_value(value,ty,program,token=None,depth=0,allow_opaque=True):
    if depth>128: fail('E_VALUE_LIMIT','Runtime value nesting exceeds128',token)
    valid=False
    if ty.name=='I64': valid=type(value) is int and I64_MIN<=value<=I64_MAX
    elif ty.name=='Bool': valid=type(value) is bool
    elif ty.name=='Text':
        valid=type(value) is str
        if valid:
            try:
                if len(value.encode('utf-8')) > 16*1048576: fail('E_VALUE_LIMIT','Text exceeds16MiB',token)
            except UnicodeError: valid=False
    elif ty.name=='Unit': valid=value is None
    elif ty.name=='List':
        valid=type(value) is list
        if valid:
            if len(value)>1000000: fail('E_VALUE_LIMIT','List exceeds1000000 values',token)
            for x in value: validate_value(x,ty.args[0],program,token,depth+1,allow_opaque)
    elif ty.name in {'Artifact','Recovery','Receipt','Child'}:
        if not allow_opaque: fail('E_INPUT_OPAQUE','Opaque handles cannot be supplied as program inputs',token)
        valid=type(value) is dict and set(value)=={'$opaque','id'} and value.get('$opaque')==str(ty) and type(value.get('id')) is str
    else:
        d=program.types.get(ty.name)
        if d and type(value) is dict and value.get('$type')==str(ty):
            sub=dict(zip(d.type_params,ty.args)); members=dict(d.members)
            if d.kind=='record':
                valid=set(value)=={'$type','fields'} and type(value.get('fields')) is dict and set(value['fields'])==set(members)
                if valid:
                    for n,t in d.members: validate_value(value['fields'][n],t.substitute(sub),program,token,depth+1,allow_opaque)
            else:
                ps=members.get(value.get('tag')) if type(value.get('tag')) is str else None
                valid=set(value)=={'$type','tag','values'} and ps is not None and type(value.get('values')) is list and len(value['values'])==len(ps)
                if valid:
                    for v,t in zip(value['values'],ps): validate_value(v,t.substitute(sub),program,token,depth+1,allow_opaque)
    if not valid: fail('E_INPUT_TYPE',f'Runtime value does not match {ty}',token)
    return value

class Evaluator:
    def __init__(self,program,host=None,budget=100000,depth_limit=256):
        if type(budget) is not int or budget<=0 or type(depth_limit) is not int or not 1<=depth_limit<=256: fail('E_BUDGET','Positive fuel and depth1..256 required')
        self.program=program;self.host=host;self.fuel=budget;self.depth_limit=depth_limit
    def spend(self,t):
        self.fuel-=1
        if self.fuel<0: fail('E_BUDGET','Evaluation fuel exhausted',t)
    def integer(self,n,t):
        if not I64_MIN<=n<=I64_MAX: fail('E_OVERFLOW','Checked I64 arithmetic overflow',t)
        return n
    def invoke(self,name,args,tas,path,depth):
        d=self.program.functions[name]
        if depth>self.depth_limit: fail('E_RECURSION','Function recursion limit exceeded',d.token)
        self.spend(d.token);sub=dict(zip(d.type_params,tas));env=dict(zip((n for n,_ in d.members),args))
        return self.expr(d.body,env,sub,path,{},d.effects,depth)
    def address(self,e,path,counts):
        site=f'{e.token.module}:{e.token.offset}';n=counts.get(site,0);counts[site]=n+1
        return f'{path}/{site}:{n}'
    def expr(self,e,env,sub,path,counts,effects,depth):
        self.spend(e.token);k=e.kind;t=e.token
        if k=='literal': return e.value
        if k=='name': return env[e.value]
        if k=='block':
            local=dict(env)
            for n,_,x,_ in e.value: local[n]=self.expr(x,local,sub,path,counts,effects,depth)
            return self.expr(e.args[0],local,sub,path,counts,effects,depth)
        def ev(x): return self.expr(x,env,sub,path,counts,effects,depth)
        if k=='list': return [ev(x) for x in e.args]
        if k=='record': return {'$type':str(e.typ.substitute(sub)),'fields':{n:ev(x) for n,x in e.args}}
        if k=='field': return ev(e.args[0])['fields'][e.value]
        if k=='index':
            xs=ev(e.args[0]);i=ev(e.args[1])
            if i<0 or i>=len(xs): fail('E_BOUNDS','List index out of bounds',t)
            return xs[i]
        if k=='unary': return not ev(e.args[0]) if e.value=='!' else self.integer(-ev(e.args[0]),t)
        if k=='binary':
            a=ev(e.args[0]);op=e.value
            if op=='&&': return a and ev(e.args[1])
            if op=='||': return a or ev(e.args[1])
            b=ev(e.args[1])
            if op=='+': return self.integer(a+b,t)
            if op=='-': return self.integer(a-b,t)
            if op=='*': return self.integer(a*b,t)
            if op in {'/','%'}:
                if b==0: fail('E_DIV_ZERO','Division by zero',t)
                if a==I64_MIN and b==-1: fail('E_OVERFLOW','Checked I64 division overflow',t)
                q=(abs(a)//abs(b))*(-1 if (a<0)!=(b<0) else 1)
                return q if op=='/' else a-q*b
            return {'==':lambda:a==b,'!=':lambda:a!=b,'<':lambda:a<b,'<=':lambda:a<=b,'>':lambda:a>b,'>=':lambda:a>=b}[op]()
        if k=='if': return ev(e.args[1] if ev(e.args[0]) else e.args[2])
        if k=='match':
            v=ev(e.args[0]);vt=e.args[0].typ.substitute(sub)
            if vt.name=='List': tag='cons' if v else 'nil';values=[v[0],v[1:]] if v else []
            elif vt==BOOL: tag='true' if v else 'false';values=[]
            else: tag=v['tag'];values=v['values']
            for pattern,body in e.value:
                name,names=pattern.name,pattern.bindings
                if name.split('::')[-1]==tag:
                    local=dict(env);local.update(zip(names,values));return self.expr(body,local,sub,path,counts,effects,depth)
            fail('E_INTERNAL','Missing checked match arm',t)
        if k=='call':
            vals=[ev(x) for x in e.args];kind,name=e.resolved;tas=tuple(x.substitute(sub) for x in e.value[1]);addr=self.address(e,path,counts)
            if kind=='constructor': return tagged(e.typ.substitute(sub),name.split('::')[-1],*vals)
            if kind=='function': return self.invoke(name,vals,tas,addr,depth+1)
            result=self.intrinsic(name,vals,tas,e.typ.substitute(sub),t,addr,effects)
            validate_value(result,e.typ.substitute(sub),self.program,t)
            return copy.deepcopy(result)
        if k=='spawn':
            _,raw_tas,has_scope=e.value;_,callee=e.resolved
            tas=tuple(x.substitute(sub) for x in raw_tas)
            scope_val=ev(e.args[0]) if has_scope else None
            arg_vals=[ev(x) for x in (e.args[1:] if has_scope else e.args)]
            addr=self.address(e,path,counts)
            if self.host is None: fail('E_HOST_REQUIRED','spawn requires a granted host runtime',t)
            ret_ty=e.typ.substitute(sub).args[0]
            ret_spec=build_type_spec(ret_ty,self.program,t,allow_durable_handles=True)
            tas_list=[str(x) for x in tas]
            result=self.host('spawn_task',[callee,tas_list,copy.deepcopy(arg_vals),copy.deepcopy(scope_val),ret_spec],addr,effects)
            validate_value(result,e.typ.substitute(sub),self.program,t)
            return copy.deepcopy(result)
        fail('E_INTERNAL','Unknown checked node',t)
    def intrinsic(self,n,a,tas,result,t,address,effects):
        if n=='text_len': return len(a[0])
        if n=='text_concat':
            if len(a[0])+len(a[1])>4*1048576 and len(a[0].encode('utf-8'))+len(a[1].encode('utf-8'))>16*1048576:
                fail('E_VALUE_LIMIT','Text exceeds16MiB',t)
            return a[0]+a[1]
        if n=='text_contains': return a[1] in a[0]
        if n=='text_split':
            if not a[1]: fail('E_ARGUMENT','text_split separator cannot be empty',t)
            if a[0].count(a[1])+1>1000000: fail('E_VALUE_LIMIT','Split exceeds1000000 values',t)
            return a[0].split(a[1])
        if n=='text_join':
            size=max(0,len(a[0])-1)*len(a[1])
            for text in a[0]:
                size+=len(text)
                if size>16*1048576: fail('E_VALUE_LIMIT','Text exceeds16MiB',t)
            if size>4*1048576:
                bsize=max(0,len(a[0])-1)*len(a[1].encode('utf-8'))
                for text in a[0]:
                    bsize+=len(text.encode('utf-8'))
                    if bsize>16*1048576: fail('E_VALUE_LIMIT','Text exceeds16MiB',t)
            return a[1].join(a[0])
        if n=='i64_text': return str(a[0])
        if n=='parse_i64':
            if not re.fullmatch(r'-?(0|[1-9][0-9]*)',a[0]) or len(a[0])>20: return tagged(result,'Err','Invalid I64 text')
            x=int(a[0]);return tagged(result,'Ok',x) if I64_MIN<=x<=I64_MAX else tagged(result,'Err','I64 overflow')
        if n=='list_len': return len(a[0])
        if n=='list_push':
            if len(a[0])>=1000000: fail('E_VALUE_LIMIT','List exceeds1000000 values',t)
            return a[0]+[a[1]]
        if n=='list_concat':
            if len(a[0])+len(a[1])>1000000: fail('E_VALUE_LIMIT','List exceeds1000000 values',t)
            return a[0]+a[1]
        if n=='list_get': return tagged(result,'Ok',a[0][a[1]]) if 0<=a[1]<len(a[0]) else tagged(result,'Err','List index out of bounds')
        if n=='list_range':
            if a[1]<=a[0]: return []
            if a[1]-a[0]>1000000: fail('E_VALUE_LIMIT','List exceeds1000000 values',t)
            return list(range(a[0],a[1]))
        if n=='state_available': return tuple(a[0]['fields'][k]['tag'] for k in ('knowledge','storage','access'))==('Known','Resident','Allowed')
        if n=='state_join':
            fields={}
            for key,ty,order in [('knowledge','Knowledge',('Known','Unknown','Invalid')),('storage','Storage',('Resident','Recoverable','Missing')),('access','Access',('Allowed','Withheld'))]:
                rank=max(order.index(x['fields'][key]['tag']) for x in a);fields[key]=tagged(Type(ty),order[rank])
            return {'$type':'State','fields':fields}
        if n=='state_join_all':
            xs=a[0]
            if not xs:
                return {'$type':'State','fields':{'knowledge':tagged(Type('Knowledge'),'Known'),'storage':tagged(Type('Storage'),'Resident'),'access':tagged(Type('Access'),'Allowed')}}
            fields={}
            for key,ty,order in [('knowledge','Knowledge',('Known','Unknown','Invalid')),('storage','Storage',('Resident','Recoverable','Missing')),('access','Access',('Allowed','Withheld'))]:
                rank=max(order.index(x['fields'][key]['tag']) for x in xs);fields[key]=tagged(Type(ty),order[rank])
            return {'$type':'State','fields':fields}
        if n=='state_merge':
            fields={}
            for key,ty,order in [('knowledge','Knowledge',('Unknown','Known','Invalid')),('storage','Storage',('Missing','Recoverable','Resident')),('access','Access',('Allowed','Withheld'))]:
                rank=max(order.index(x['fields'][key]['tag']) for x in a);fields[key]=tagged(Type(ty),order[rank])
            return {'$type':'State','fields':fields}
        if n=='state_merge_all':
            xs=a[0]
            if not xs:
                return {'$type':'State','fields':{'knowledge':tagged(Type('Knowledge'),'Unknown'),'storage':tagged(Type('Storage'),'Missing'),'access':tagged(Type('Access'),'Allowed')}}
            fields={}
            for key,ty,order in [('knowledge','Knowledge',('Unknown','Known','Invalid')),('storage','Storage',('Missing','Recoverable','Resident')),('access','Access',('Allowed','Withheld'))]:
                rank=max(order.index(x['fields'][key]['tag']) for x in xs);fields[key]=tagged(Type(ty),order[rank])
            return {'$type':'State','fields':fields}
        if self.host is None: fail('E_HOST_REQUIRED',f'{n} requires a granted host runtime',t)
        if n=='derive_typed':
            spec=build_type_spec(tas[0],self.program,t)
            return self.host(n,[copy.deepcopy(a[0]),spec],address,effects)
        if n=='derive_typed_on':
            spec=build_type_spec(tas[0],self.program,t)
            return self.host(n,[copy.deepcopy(a[0]),copy.deepcopy(a[1]),spec],address,effects)
        if n in {'board_post','board_read','board_wait','await_child','await_all','await_any','cancel_task','cancel_all'}:
            spec=build_type_spec(tas[0],self.program,t,allow_durable_handles=True)
            return self.host(n,copy.deepcopy(a)+[spec],address,effects)
        return self.host(n,copy.deepcopy(a),address,effects)


def build_type_spec(ty, program, token=None, *, allow_durable_handles=False):
    """Build the canonical self-contained TypeSpec JSON descriptor.
    Rejects `Child` handles always; rejects `Artifact`/`Recovery`/`Receipt` unless `allow_durable_handles` is True."""
    defs = {}
    opaque_names = {'Artifact', 'Recovery', 'Receipt', 'Child'}

    def walk(t, depth=0):
        if depth > 128:
            fail('E_LIMIT', 'Type specification nesting exceeds limit', token)
        if t.name in opaque_names:
            if allow_durable_handles and t.name != 'Child':
                return {'opaque': str(t)}
            msg = 'Child handles cannot cross task/board boundaries' if allow_durable_handles else 'Model result type cannot contain opaque handles'
            fail('E_TYPE', msg, token)
        if t.name in {'I64', 'Bool', 'Text', 'Unit'}:
            return t.name
        if t.name == 'List':
            return {'list': walk(t.args[0], depth + 1)}
        if t.name not in program.types:
            fail('E_TYPE', f'Unsupported model result type {t}', token)
        key = str(t)
        if key not in defs:
            defs[key] = None  # cycle guard for recursive unions
            decl = program.types[t.name]
            sub = dict(zip(decl.type_params, t.args))
            if decl.kind == 'record':
                defs[key] = {'kind': 'record', 'fields': [[fn, walk(ft.substitute(sub), depth + 1)] for fn, ft in decl.members]}
            else:
                defs[key] = {'kind': 'union', 'variants': [[vn, [walk(pt.substitute(sub), depth + 1) for pt in ps]] for vn, ps in decl.members]}
        return {'ref': key}

    root = walk(ty, 0)
    return {'defs': defs, 'root': root, 'type': str(ty)}

def _type_contains_child(t, program, visiting=frozenset(), seen=None):
    if seen is None:
        seen = set()
    if t.name == 'Child':
        return True
    if t.name in {'List', 'Artifact', 'Recovery'}:
        return any(_type_contains_child(a, program, visiting, seen) for a in t.args)
    if t.name in program.types:
        if t.name in visiting:
            return any(_type_contains_child(a, program, visiting, seen) for a in t.args)
        key = str(t)
        if key in seen:
            return False
        seen.add(key)
        nv = visiting | {t.name}
        decl = program.types[t.name]
        sub = dict(zip(decl.type_params, t.args))
        if decl.kind == 'record':
            return any(_type_contains_child(ft.substitute(sub), program, nv, seen) for _, ft in decl.members)
        return any(_type_contains_child(pt.substitute(sub), program, nv, seen) for _, ps in decl.members for pt in ps)
    return False


def _value_contains_child(val):
    if isinstance(val, dict):
        op = val.get('$opaque')
        if isinstance(op, str) and op.startswith('Child<'):
            return True
        return any(_value_contains_child(v) for v in val.values())
    if isinstance(val, list):
        return any(_value_contains_child(v) for v in val)
    return False


def validate_inputs(program,entry='main',inputs=None):
    """Admit the entry and its typed inputs: the one predicate evaluate applies, also run by the
    durable host before any store is opened so a rejected input mints no identity (N3)."""
    name=entry if '::' in entry else program.entry_module+'::'+entry
    if name not in program.functions: fail('E_ENTRY',f'No entry function {name}')
    d=program.functions[name]
    if d.type_params: fail('E_ENTRY','Entry function cannot be generic',d.token)
    if _type_contains_child(d.result, program): fail('E_ENTRY','Entry function result cannot contain Child handles',d.token)
    inputs={} if inputs is None else inputs
    if type(inputs) is not dict or set(inputs)!={n for n,_ in d.members}: fail('E_INPUT','Input object must match entry parameter names exactly',d.token)
    for n,t in d.members: validate_value(inputs[n],t,program,d.token,allow_opaque=False)
    return name,d,inputs

def evaluate(program,entry='main',inputs=None,host=None,budget=100000,depth_limit=256):
    name,d,inputs=validate_inputs(program,entry,inputs)
    ev=Evaluator(program,host,budget,depth_limit)
    with host_stack(host_recursion_frames(program,depth_limit)):
        try: result=ev.invoke(name,[copy.deepcopy(inputs[n]) for n,_ in d.members],(),f'entry:{name}',0)
        except RecursionError: fail('E_RECURSION','Host stack bound reached before language recursion limit',d.token)
    validate_value(result,d.result,program,d.token)
    return result

def evaluate_child(program,callee,args,type_args,root_path,host,budget=100000,depth_limit=256):
    """Evaluate a spawned child task/function under `root_path` (e.g. `<spawn_addr>/child`).
    Does not shrink the process recursion limit while sibling threads may be running."""
    d=program.functions[callee]
    sub=dict(zip(d.type_params,type_args))
    if len(args)!=len(d.members): fail('E_ARITY',f'{callee} expects {len(d.members)} arguments',d.token)
    for val,(_,mty) in zip(args,d.members):
        if _value_contains_child(val):
            fail('E_TYPE','Child handles cannot cross task spawn boundaries',d.token)
        validate_value(val,mty.substitute(sub),program,d.token,allow_opaque=True)
    ev=Evaluator(program,host,budget,depth_limit)
    try: result=ev.invoke(callee,copy.deepcopy(args),tuple(type_args),root_path,0)
    except RecursionError: fail('E_RECURSION','Host stack bound reached before language recursion limit',d.token)
    validate_value(result,d.result.substitute(sub),program,d.token,allow_opaque=True)
    return result
