# SPDX-License-Identifier: AGPL-3.0-or-later
"""Nominal type and effect checking for general semantics 1."""
import errno
import hashlib
import json
from pathlib import Path
from .model import *
from .parser import parse, check_type_nesting

T=Type('T');A=Type('Artifact',(TEXT,));R=Type('Recovery',(TEXT,));O=lambda x:Type('Outcome',(x,));L=lambda x:Type('List',(x,))
def defaults():
    specs=[('remember',(TEXT,),A,{'store.write'}),('derive',(A,),A,{'store.read','store.write','model.call'}),('compact',(A,),R,{'store.read'}),('recover',(R,),O(A),{'store.read'}),('publish',(A,),Type('Receipt'),{'store.read','outbox.write'}),('checkpoint',(),UNIT,set()),('text_len',(TEXT,),I64,set()),('text_concat',(TEXT,TEXT),TEXT,set()),('text_contains',(TEXT,TEXT),BOOL,set()),('text_split',(TEXT,TEXT),L(TEXT),set()),('text_join',(L(TEXT),TEXT),TEXT,set()),('i64_text',(I64,),TEXT,set()),('parse_i64',(TEXT,),O(I64),set()),('list_range',(I64,I64),L(I64),set()),('state_join',(Type('State'),Type('State')),Type('State'),set()),('state_join_all',(L(Type('State')),),Type('State'),set()),('state_merge',(Type('State'),Type('State')),Type('State'),set()),('state_merge_all',(L(Type('State')),),Type('State'),set()),('state_available',(Type('State'),),BOOL,set())]
    d={n:Intrinsic(n,ps,r,frozenset(e)) for n,ps,r,e in specs}
    d.update({n:Intrinsic(n,ps,r,frozenset(),('T',)) for n,ps,r in [('list_len',(L(T),),I64),('list_push',(L(T),T),L(T)),('list_concat',(L(T),L(T)),L(T)),('list_get',(L(T),I64),O(T))]})
    return d

def builtin_types():
    tok=Token('identifier','',0,0,'builtin')
    return {d.name:d for d in [
        Decl('union','Outcome',('T',),[('Ok',(T,)),('Err',(TEXT,))],tok),
        Decl('union','Knowledge',(),[(x,()) for x in ('Known','Unknown','Invalid')],tok),
        Decl('union','Storage',(),[(x,()) for x in ('Resident','Recoverable','Missing')],tok),
        Decl('union','Access',(),[(x,()) for x in ('Allowed','Withheld')],tok),
        Decl('record','State',(),[('knowledge',Type('Knowledge')),('storage',Type('Storage')),('access',Type('Access'))],tok),
        Decl('record','BoardEntry',('T',),[('seq',I64),('author',TEXT),('kind',TEXT),('payload',T)],tok),
        Decl('record','ChildScope',(),[('profile',TEXT),('max_calls',I64),('max_output_bytes',I64),('timeout_ms',I64)],tok),
        Decl('record','ReadyChild',('T',),[('index',I64),('value',O(T))],tok),
    ]}

class Checker:
    def __init__(self,modules,entry,intrinsics=None):
        self.modules=modules;self.entry=entry;self.intrinsics=defaults();self.intrinsics.update(intrinsics or {})
        self.types=builtin_types();self.functions={};self.ctors={};self.opaque={'Artifact':1,'Recovery':1,'Receipt':0,'Child':1}
        self.primitives={'I64':0,'Bool':0,'Text':0,'Unit':0,'List':1,**self.opaque}
        self.effects=frozenset(x for v in self.intrinsics.values() for x in v.effects)
        builtin_constructors={name for d in self.types.values() if d.kind == "union" for name,_ in d.members}
        self.reserved=frozenset(self.primitives) | frozenset(self.types) | frozenset(self.intrinsics) | builtin_constructors
    def unreserved(self, name, token):
        if name in self.reserved:
            fail("E_DUPLICATE", f"Binding/declaration shadows builtin {name}", token)
    def qname(self,name,module,table):
        if name in table and ('::' not in name or name.split('::')[0]==module or name.split('::')[0] in self.modules[module].imports):return name
        if '::' not in name and module+'::'+name in table:return module+'::'+name
        return None
    def type(self,t,module,vars,token):
        if t.name in vars:
            if t.args:fail('E_TYPE','Type parameter cannot take arguments',token)
            return t
        if t.name in self.primitives:n=t.name;arity=self.primitives[n]
        else:
            n=self.qname(t.name,module,self.types)
            if not n:fail('E_TYPE',f'Unknown type {t}',token)
            arity=len(self.types[n].type_params)
        if len(t.args)!=arity:fail('E_TYPE_ARITY',f'{n} expects {arity} type arguments',token)
        args=tuple(self.type(x,module,vars,token) for x in t.args)
        if n in {'Artifact','Recovery'} and args[0]!=TEXT:
            fail('E_TYPE',f'{n} type argument must be Text',token)
        return Type(n,args)
    def build(self):
        for m in self.modules.values():
            seen=set()
            for d in m.declarations:
                if d.name in seen or d.name in self.reserved:fail('E_DUPLICATE',f'Duplicate/reserved declaration {d.name}',d.token)
                seen.add(d.name)
                for param in d.type_params: self.unreserved(param,d.token)
                if d.kind in {"fn","task","union"}:
                    for name,_ in d.members: self.unreserved(name,d.token)
                if d.kind in {'record','union'} and not d.name[0].isupper():fail('E_NAME','Type names start with uppercase ASCII',d.token)
                if d.kind=='union' and not d.members:fail('E_TYPE',f'Union {d.name} must declare at least one variant',d.token)
                if len({n for n,_ in d.members})!=len(d.members):fail('E_DUPLICATE','Duplicate parameter/field/variant',d.token)
                q=m.name+'::'+d.name
                (self.types if d.kind in {'record','union'} else self.functions)[q]=d
        for q,d in list(self.types.items())+list(self.functions.items()):
            if not d.module:continue
            if any(p in self.primitives or p in self.types for p in d.type_params):fail('E_TYPE','Type parameter shadows reserved type',d.token)
            if d.kind=='union':d.members=[(n,tuple(self.type(t,d.module,d.type_params,d.token) for t in ts)) for n,ts in d.members]
            else:d.members=[(n,self.type(t,d.module,d.type_params,d.token)) for n,t in d.members]
            if d.result:d.result=self.type(d.result,d.module,d.type_params,d.token)
            if not d.effects<=self.effects:fail('E_EFFECT_UNKNOWN','Unknown effects: '+', '.join(sorted(d.effects-self.effects)),d.token)
        for q,d in self.types.items():
            if d.kind!='union':continue
            for name,ps in d.members:
                key=d.module+'::'+name if d.module else name
                if key in self.ctors or key in self.functions or key in self.types or name in self.intrinsics:fail('E_DUPLICATE',f'Constructor conflict {name}',d.token)
                self.ctors[key]=(q,ps,d.type_params)
        self.no_opaque_params = {q: set() for q in self.functions}
        self.no_child_params = {q: set() for q in self.functions}
        self.call_insts = []
        for q,d in self.functions.items():
            self.current=d
            self.current_q=q
            got=self.expr(d.body,dict(d.members),d.result)
            self.equal(got,d.result,d.body.token)
        changed = True
        while changed:
            changed = False
            for caller_q, callee_q, tas, _tok in self.call_insts:
                caller_vars = self.functions[caller_q].type_params
                callee_tps = self.functions[callee_q].type_params
                for tp, ta in zip(callee_tps, tas):
                    if tp in self.no_opaque_params[callee_q]:
                        tvs = self.type_vars_in(ta, caller_vars)
                        if not tvs <= self.no_opaque_params[caller_q]:
                            self.no_opaque_params[caller_q] |= tvs
                            changed = True
                    if tp in self.no_child_params[callee_q]:
                        tvs = self.type_vars_in(ta, caller_vars)
                        if not tvs <= self.no_child_params[caller_q]:
                            self.no_child_params[caller_q] |= tvs
                            changed = True
        for _caller_q, callee_q, tas, tok in self.call_insts:
            callee_tps = self.functions[callee_q].type_params
            for tp, ta in zip(callee_tps, tas):
                if tp in self.no_opaque_params[callee_q] and self.contains_opaque(ta):
                    fail('E_TYPE','Model result type cannot contain opaque handles',tok)
                if tp in self.no_child_params[callee_q] and self.contains_child(ta):
                    fail('E_TYPE','Child handles cannot cross task/board boundaries',tok)
        closure=json.dumps([(n,m.source) for n,m in sorted(self.modules.items())],ensure_ascii=True,separators=(',',':'))
        return Program(self.entry,self.modules,self.functions,self.types,self.ctors,self.intrinsics,hashlib.sha256(closure.encode()).hexdigest())
    def type_vars_in(self, t, vars, visiting=frozenset(), seen=None):
        if seen is None:
            seen = set()
        if t.name in vars:
            return {t.name}
        if t.name in self.primitives:
            out = set()
            for a in t.args:
                out |= self.type_vars_in(a, vars, visiting, seen)
            return out
        if t.name in self.types:
            if t.name in visiting:
                out = set()
                for a in t.args:
                    out |= self.type_vars_in(a, vars, visiting, seen)
                return out
            key = str(t)
            if key in seen:
                return set()
            seen.add(key)
            nv = visiting | {t.name}
            decl = self.types[t.name]
            sub = dict(zip(decl.type_params, t.args))
            out = set()
            if decl.kind == 'record':
                for _, ft in decl.members:
                    out |= self.type_vars_in(ft.substitute(sub), vars, nv, seen)
            else:
                for _, ps in decl.members:
                    for pt in ps:
                        out |= self.type_vars_in(pt.substitute(sub), vars, nv, seen)
            return out
        return set()
    def contains_opaque(self, t, visiting=frozenset(), seen=None):
        if seen is None:
            seen = set()
        if t.name in self.opaque:
            return True
        if t.name == 'List':
            return self.contains_opaque(t.args[0], visiting, seen)
        if t.name in self.types:
            if t.name in visiting:
                return any(self.contains_opaque(a, visiting, seen) for a in t.args)
            key = str(t)
            if key in seen:
                return False
            seen.add(key)
            nv = visiting | {t.name}
            decl = self.types[t.name]
            sub = dict(zip(decl.type_params, t.args))
            if decl.kind == 'record':
                return any(self.contains_opaque(ft.substitute(sub), nv, seen) for _, ft in decl.members)
            return any(self.contains_opaque(pt.substitute(sub), nv, seen) for _, ps in decl.members for pt in ps)
        return False
    def contains_child(self, t, visiting=frozenset(), seen=None):
        if seen is None:
            seen = set()
        if t.name == 'Child':
            return True
        if t.name in self.primitives:
            return any(self.contains_child(a, visiting, seen) for a in t.args)
        if t.name in self.types:
            if t.name in visiting:
                return any(self.contains_child(a, visiting, seen) for a in t.args)
            key = str(t)
            if key in seen:
                return False
            seen.add(key)
            nv = visiting | {t.name}
            decl = self.types[t.name]
            sub = dict(zip(decl.type_params, t.args))
            if decl.kind == 'record':
                return any(self.contains_child(ft.substitute(sub), nv, seen) for _, ft in decl.members)
            return any(self.contains_child(pt.substitute(sub), nv, seen) for _, ps in decl.members for pt in ps)
        return False
    def equal(self,got,want,t):
        if got!=want:fail('E_TYPE',f'Expected {want}, received {got}',t)
    def expr(self,e,env,expected=None):
        d=self.current;mod=d.module;vars=d.type_params;k=e.kind;t=e.token
        if k=='literal':
            v=e.value
            ty=UNIT if v is None else BOOL if type(v) is bool else I64 if type(v) is int else TEXT
            if ty==I64 and not I64_MIN<=v<=I64_MAX:fail('E_OVERFLOW','Integer literal outside I64',t)
        elif k=='name':
            if e.value not in env:fail('E_UNBOUND',f'Unknown binding {e.value}',t)
            ty=env[e.value]
        elif k=='block':
            scope=dict(env);locals_=set();normalized=[]
            for name,ann,x,nt in e.value:
                self.unreserved(name,nt)
                if name in locals_:fail('E_DUPLICATE',f'Duplicate local {name}',nt)
                locals_.add(name);ann=self.type(ann,mod,vars,nt) if ann else None
                xt=self.expr(x,scope,ann)
                if ann:self.equal(xt,ann,nt)
                scope[name]=xt;normalized.append((name,ann,x,nt))
            e.value=normalized;ty=self.expr(e.args[0],scope,expected)
        elif k=='list':
            item=expected.args[0] if expected and expected.name=='List' else None
            if not e.args and item is None:fail('E_INFER','Empty list needs List<T> context',t)
            for x in e.args:
                xt=self.expr(x,env,item)
                if item is None:item=xt
                self.equal(xt,item,x.token)
            ty=L(item)
        elif k=='call':
            name,raw=e.value;tas=tuple(self.type(x,mod,vars,t) for x in raw)
            q=self.qname(name,mod,self.functions);ctor=self.qname(name,mod,self.ctors)
            if name in self.intrinsics:
                sig=self.intrinsics[name];params=sig.params;result=sig.result;tps=sig.type_params;effects=sig.effects;e.resolved=('intrinsic',name)
            elif q:
                fun=self.functions[q];params=tuple(x[1] for x in fun.members);result=fun.result;tps=fun.type_params;effects=fun.effects;e.resolved=('function',q)
            elif ctor:
                un,params,tps=self.ctors[ctor];result=Type(un,tuple(Type(x) for x in tps));effects=frozenset();e.resolved=('constructor',ctor)
            else:fail('E_CALL',f'Unknown function or constructor {name}',t)
            if len(tas)!=len(tps):fail('E_TYPE_ARITY',f'{name} expects {len(tps)} explicit type arguments',t)
            if e.resolved in {('intrinsic','derive_typed'),('intrinsic','derive_typed_on')}:
                if self.contains_opaque(tas[0]):
                    fail('E_TYPE','Model result type cannot contain opaque handles',t)
                self.no_opaque_params[self.current_q] |= self.type_vars_in(tas[0], vars)
            if e.resolved[0]=='intrinsic' and e.resolved[1] in {'board_post','board_read','board_wait'}:
                if self.contains_child(tas[0]):
                    fail('E_TYPE','Board payload type cannot contain Child handles',t)
                self.no_child_params[self.current_q] |= self.type_vars_in(tas[0], vars)
            if e.resolved[0]=='intrinsic' and e.resolved[1] in {'await_child','await_all','await_any','cancel_task','cancel_all'}:
                if self.contains_child(tas[0]):
                    fail('E_TYPE','Child handles cannot contain nested Child handles',t)
                self.no_child_params[self.current_q] |= self.type_vars_in(tas[0], vars)
            if e.resolved[0]=='function' and tas:
                self.call_insts.append((self.current_q, e.resolved[1], tas, t))
            sub=dict(zip(tps,tas));params=tuple(x.substitute(sub) for x in params);ty=result.substitute(sub)
            if len(e.args)!=len(params):fail('E_ARITY',f'{name} expects {len(params)} arguments',t)
            for x,want in zip(e.args,params):self.equal(self.expr(x,env,want),want,x.token)
            if not effects<=d.effects:fail('E_EFFECT_MISSING','Declare effects: '+', '.join(sorted(effects-d.effects)),t)
            e.value=(name,tas)
        elif k=='spawn':
            name,raw,has_scope=e.value;tas=tuple(self.type(x,mod,vars,t) for x in raw)
            q=self.qname(name,mod,self.functions)
            if not q:fail('E_CALL',f'Unknown function or task for spawn: {name}',t)
            fun=self.functions[q]
            if len(tas)!=len(fun.type_params):fail('E_TYPE_ARITY',f'{name} expects {len(fun.type_params)} explicit type arguments',t)
            sub=dict(zip(fun.type_params,tas))
            params=tuple(x[1].substitute(sub) for x in fun.members)
            ret=fun.result.substitute(sub)
            if any(self.contains_child(p) for p in params) or self.contains_child(ret):
                fail('E_TYPE','Child handles cannot cross task spawn boundaries',t)
            for p in params:
                self.no_child_params[self.current_q] |= self.type_vars_in(p, vars)
            self.no_child_params[self.current_q] |= self.type_vars_in(ret, vars)
            if tas:
                self.call_insts.append((self.current_q, q, tas, t))
            arg_nodes=e.args[1:] if has_scope else e.args
            if has_scope:
                self.equal(self.expr(e.args[0],env,Type('ChildScope')),Type('ChildScope'),e.args[0].token)
            if len(arg_nodes)!=len(params):fail('E_ARITY',f'{name} expects {len(params)} arguments',t)
            for x,want in zip(arg_nodes,params):self.equal(self.expr(x,env,want),want,x.token)
            needed=fun.effects | {'task.spawn'}
            if not needed<=d.effects:fail('E_EFFECT_MISSING','Declare effects: '+', '.join(sorted(needed-d.effects)),t)
            e.value=(name,tas,has_scope);e.resolved=('task_spawn',q);ty=Type('Child',(ret,))
        elif k=='record':
            name,raw=e.value;ty=self.type(Type(name,raw),mod,vars,t);rd=self.types.get(ty.name)
            if not rd or rd.kind!='record':fail('E_TYPE','Record construction needs a record type',t)
            sub=dict(zip(rd.type_params,ty.args));fields=dict(rd.members)
            names=[n for n,_ in e.args]
            if len(set(names))!=len(names) or set(names)!=set(fields):fail('E_FIELDS','Record fields must match exactly once',t)
            for n,x in e.args:
                want=fields[n].substitute(sub);self.equal(self.expr(x,env,want),want,x.token)
            e.resolved=ty
        elif k=='field':
            rt=self.expr(e.args[0],env);rd=self.types.get(rt.name)
            if not rd or rd.kind!='record' or e.value not in dict(rd.members):fail('E_FIELD',f'No record field {e.value}',t)
            ty=dict(rd.members)[e.value].substitute(dict(zip(rd.type_params,rt.args)))
        elif k=='index':
            lt=self.expr(e.args[0],env)
            if lt.name!='List':fail('E_TYPE','Indexing requires List<T>',t)
            self.equal(self.expr(e.args[1],env),I64,t);ty=lt.args[0]
        elif k=='unary':
            ty=BOOL if e.value=='!' else I64;self.equal(self.expr(e.args[0],env),ty,t)
        elif k=='binary':
            a=self.expr(e.args[0],env);b=self.expr(e.args[1],env);self.equal(a,b,t)
            if e.value in {'&&','||'}:self.equal(a,BOOL,t);ty=BOOL
            elif e.value in {'+','-','*','/','%'}:self.equal(a,I64,t);ty=I64
            else:
                if a not in {I64,BOOL,TEXT}:fail('E_TYPE','Comparison requires scalar operands',t)
                if a==BOOL and e.value not in {'==','!='}:fail('E_TYPE','Bool supports only equality comparison',t)
                ty=BOOL
        elif k=='if':
            self.equal(self.expr(e.args[0],env),BOOL,t);ty=self.expr(e.args[1],env,expected);self.equal(self.expr(e.args[2],env,ty),ty,t)
        elif k=='match':
            vt=self.expr(e.args[0],env);ud=self.types.get(vt.name);cases={}
            if vt.name=='List':cases={'nil':(), 'cons':(vt.args[0],vt)}
            elif vt==BOOL:cases={'true':(),'false':()}
            elif ud and ud.kind=='union':
                sub=dict(zip(ud.type_params,vt.args));cases={n:tuple(x.substitute(sub) for x in ps) for n,ps in ud.members}
            else:fail('E_MATCH','Match needs union, list or Bool',t)
            seen=set();ty=None
            for pattern,body in e.value:
                name,names,pt=pattern.name,pattern.bindings,pattern.token
                required_kind="list" if vt.name == "List" else "bool" if vt == BOOL else "constructor"
                if pattern.kind != required_kind: fail("E_MATCH", "Pattern form does not match scrutinee type",pt)
                for bound in names: self.unreserved(bound,pt)
                short=name.split('::')[-1]
                if short not in cases or short in seen:fail('E_MATCH','Unknown, duplicate or unreachable match arm',pt)
                if '::' in name and name.split('::')[0] != (ud.module if ud else ''):fail('E_MATCH','Pattern constructor belongs to another module',pt)
                seen.add(short);ps=cases[short]
                if len(names)!=len(ps):fail('E_ARITY','Pattern payload arity mismatch',pt)
                if len(set(names))!=len(names):fail('E_DUPLICATE','Duplicate pattern binding',pt)
                scope=dict(env);scope.update(zip(names,ps));bt=self.expr(body,scope,ty or expected)
                if ty is None:ty=bt
                self.equal(bt,ty,body.token)
            if seen!=set(cases):fail('E_EXHAUSTIVE','Missing cases: '+', '.join(sorted(set(cases)-seen)),t)
            if ty is None:fail('E_MATCH','Match requires at least one case',t)
        else:fail('E_INTERNAL','Unknown syntax node',t)
        # Every type that reaches the IR is an expression's type or a parsed annotation; the parser bounded the latter.
        check_type_nesting(ty,t);e.typ=ty;return ty

def check_source(source,module='main',intrinsics=None):
    m=parse(source,module)
    if m.imports:fail('E_IMPORT','Use load() with host root for imports')
    try: return Checker({m.name:m},m.name,intrinsics).build()
    except RecursionError: fail('E_LIMIT','Type checking nesting exceeds limit')

def resolve_path(path,strict=False):
    """Path.resolve that reports a symlink loop as OSError on every supported Python (before 3.13 it is a RuntimeError)."""
    try:return Path(path).resolve(strict=strict)
    except RuntimeError as exc:
        if isinstance(exc,RecursionError):raise
        raise OSError(errno.ELOOP,'Symlink loop',str(path)) from exc

def resolve_existing(path):return resolve_path(path,strict=True)

def load(path,root=None,intrinsics=None,source_overrides=None):
    """Load a rooted closure; overlays replace only existing authorized files."""
    try:path=resolve_path(path);root=resolve_path(root) if root else path.parent
    except OSError:fail('E_IMPORT','Entry source or package root cannot be resolved')
    try:path.relative_to(root)
    except ValueError:fail('E_IMPORT','Entry source escapes package root')
    overrides={}
    for key,value in (source_overrides or {}).items():
        try:
            resolved=resolve_existing(key);resolved.relative_to(root)
        except (OSError,ValueError):fail('E_IMPORT','Missing or escaping overlay module')
        if not resolved.is_file():fail('E_IMPORT','Overlay module must be an existing file')
        if resolved in overrides:fail('E_IMPORT','Duplicate overlay path identity')
        if not isinstance(value,str):fail('E_ENCODING','Overlay source must be text')
        overrides[resolved]=value
    modules={};visiting=set();total=[0]
    def visit(p,expected=None):
        try:p=resolve_existing(p);p.relative_to(root)
        except (OSError,ValueError):fail('E_IMPORT','Missing or escaping module')
        if p in overrides:
            try:raw=overrides[p].encode('utf-8')
            except UnicodeError:fail('E_ENCODING','Module must be UTF-8')
        else:
            with p.open("rb") as file: raw=file.read(1048577)
        if len(raw)>1048576:fail('E_LIMIT','Module source exceeds1MiB')
        try:s=raw.decode('utf-8')
        except UnicodeError:fail('E_ENCODING','Module must be UTF-8')
        try:m=parse(s)
        except Diagnostic as exc:
            exc.source_text=s;exc.source_id=str(p);raise
        if expected and m.name!=expected:fail('E_IMPORT',f'Expected module {expected}, found {m.name}')
        if m.name in visiting:fail('E_IMPORT_CYCLE','Cyclic module import')
        if m.name in modules:
            if modules[m.name].source!=m.source:fail('E_IMPORT','Conflicting module identity')
            return m.name
        total[0]+=len(raw)
        if total[0]>8*1048576:fail('E_LIMIT','Module closure exceeds8MiB')
        if len(modules)+len(visiting)>=128:fail('E_LIMIT','Too many modules')
        visiting.add(m.name)
        for imp in m.imports:visit(root.joinpath(*imp.split('.')).with_suffix('.prm'),imp)
        visiting.remove(m.name);modules[m.name]=m;return m.name
    entry=visit(path)
    try:return Checker(modules,entry,intrinsics).build()
    except Diagnostic as exc:
        if getattr(exc,'module','') in modules:
            exc.source_text=modules[exc.module].source
            exc.source_id=str(path) if exc.module==entry else str(root.joinpath(*exc.module.split('.')).with_suffix('.prm'))
        raise
    except RecursionError:fail('E_LIMIT','Type checking nesting exceeds limit')
