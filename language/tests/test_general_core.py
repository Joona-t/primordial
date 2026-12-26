# SPDX-License-Identifier: AGPL-3.0-or-later
import itertools
import json
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from primordial.general import check_source, load, evaluate, Type, Intrinsic, tagged
from primordial.frontend import Diagnostic

ROOT=Path(__file__).resolve().parents[2]

def source(expr,ret='I64',prefix='',params=''):
    return f'module main; {prefix} task main({params}) -> {ret} effects [] {{ return {expr}; }}'

class GeneralCoreTests(unittest.TestCase):
    def value(self,s,inputs=None,**kw):return evaluate(check_source(s),inputs=inputs,**kw)
    def rejects(self,s,code,inputs=None,**kw):
        with self.assertRaises(Diagnostic) as got:self.value(s,inputs,**kw)
        self.assertEqual(got.exception.code,code,str(got.exception))
    def test_i64_arithmetic_and_order(self):
        for expr,want in [('-7 / 3',-2),('-7 % 3',-1),('7 / -3',-2),('7 % -3',1),('2+3*4',14),('(2+3)*4',20),('-9223372036854775808',-(2**63))]:
            with self.subTest(expr=expr):self.assertEqual(self.value(source(expr)),want)
    def test_i64_errors(self):
        for expr,code in [('9223372036854775808','E_OVERFLOW'),('9223372036854775807+1','E_OVERFLOW'),('-9223372036854775808-1','E_OVERFLOW'),('-9223372036854775808/-1','E_OVERFLOW'),('-9223372036854775808%-1','E_OVERFLOW'),('1/0','E_DIV_ZERO'),('1%0','E_DIV_ZERO')]:
            with self.subTest(expr=expr):self.rejects(source(expr),code)
    def test_boolean_short_circuit(self):
        self.assertFalse(self.value(source('false && 1/0==0','Bool')))
        self.assertTrue(self.value(source('true || 1/0==0','Bool')))
        self.rejects(source('true + false'),'E_TYPE')
    def test_functions_recursion_inputs(self):
        s=source('sum(input)',params='input: List<I64>',prefix='fn sum(xs: List<I64>) -> I64 { return match xs { [] => 0, [h, ..t] => h+sum(t) }; }')
        for xs in [[],[1,2,3],[-2,7]]:self.assertEqual(self.value(s,{'input':xs}),sum(xs))
    def test_generic_multiple_instantiations(self):
        s=source('text_len(id<Text>("abc"))+id<I64>(4)',prefix='fn id<T>(x: T) -> T { return x; }')
        self.assertEqual(self.value(s),7)
        self.rejects(source('id(1)',prefix='fn id<T>(x:T)->T{return x;}'),'E_TYPE_ARITY')
        self.rejects(source('id<Text>(1)',prefix='fn id<T>(x:T)->T{return x;}'),'E_TYPE')
    def test_exact_nested_record(self):
        p='record Pair<T> { a: T, b: T } record Wrapper { pair: Pair<I64> }'
        self.assertEqual(self.value(source('Wrapper {pair: Pair<I64> {a:2,b:3}}.pair.b',prefix=p)),3)
        for bad in ['Pair<I64> {a:2}','Pair<I64> {a:2,b:3,c:4}','Pair<I64> {a:2,a:3}','Pair<I64> {a:"x",b:3}']:
            with self.subTest(bad=bad):
                with self.assertRaises(Diagnostic):self.value(source(bad+'.a',prefix=p))
    def test_nominal_types_distinct(self):
        self.rejects(source('get(B {x:1})',prefix='record A {x:I64} record B{x:I64} fn get(a:A)->I64{return a.x;}'),'E_TYPE')
        self.rejects(source('A {x:1}.bad',prefix='record A{x:I64}'),'E_FIELD')
    def test_union_and_outcome(self):
        self.assertEqual(self.value(source('match Ok<I64>(9) {Ok(x)=>x,Err(e)=>0}')),9)
        self.assertEqual(self.value(source('match Err<I64>("bad") {Ok(x)=>x,Err(e)=>text_len(e)}')),3)
        self.rejects(source('Ok<I64>(9)+1'),'E_TYPE')
        self.rejects(source('match Ok<I64>(9) {Ok(x)=>x}'),'E_EXHAUSTIVE')
        self.rejects(source('match Ok<I64>(9) {Ok(x)=>x,Ok(y)=>y,Err(e)=>0}'),'E_MATCH')
        self.rejects(source('match Ok<I64>(9) {Ok(x)=>x,Err(e)=>e}'),'E_TYPE')
    def test_list_context_and_bounds(self):
        self.assertEqual(self.value(source('list_len<I64>([])')),0)
        self.assertEqual(self.value(source('list_push<I64>([],4)[0]')),4)
        self.rejects(source('[1,"x"][0]'),'E_TYPE')
        self.rejects(source('[][0]'),'E_INFER')
        self.rejects(source('[1][-1]'),'E_BOUNDS')
        self.rejects(source('[1][1]'),'E_BOUNDS')
        self.assertEqual(self.value(source('match list_get<I64>([],0) {Ok(x)=>x,Err(e)=>-1}')),-1)
    def test_nested_generic_union_match(self):
        s=source('match Box<List<I64>>([3,4]) {Box(xs)=>match xs { []=>0,[h,..t]=>h+list_len<I64>(t)}}',prefix='union Wrapper<T>{Box(T)}')
        self.assertEqual(self.value(s),4)
    def test_match_lists_and_bools(self):
        self.assertEqual(self.value(source('match true {true=>3,false=>2}')),3)
        self.rejects(source('match [1] {[]=>0}'),'E_EXHAUSTIVE')
        self.rejects(source('match [1] {[]=>0,[x,..x]=>1}'),'E_DUPLICATE')
        self.rejects(source('match true {true=>1,true=>2,false=>0}'),'E_MATCH')
    def test_lexical_bindings_and_duplicate(self):
        s='module main; fn f(x:I64)->I64 {let y=x+1;return if true {let x=7;return x;} else {return y;};} task main()->I64 effects[]{return f(2);}'
        self.assertEqual(self.value(s),7)
        self.rejects(source('x'),'E_UNBOUND')
        self.rejects('module main; task main()->I64 effects[]{let x=1;let x=2;return x;}','E_DUPLICATE')
    def test_call_errors(self):
        self.rejects(source('f()',prefix='fn f(x:I64)->I64{return x;}'),'E_ARITY')
        self.rejects(source('f(true)',prefix='fn f(x:I64)->I64{return x;}'),'E_TYPE')
        self.rejects(source('absent()'),'E_CALL')
    def test_budget_recursion(self):
        s=source('f(1)',prefix='fn f(x:I64)->I64{return f(x);}')
        self.rejects(s,'E_BUDGET',budget=10)
        self.rejects(s,'E_RECURSION',depth_limit=5)
    def test_depth_bound_reached_before_host_stack(self):
        count='fn count(n: I64) -> I64 { return if n == 0 { return 0; } else { return 1 + count(n - 1); }; }'
        plain=source('count(n)',params='n: I64',prefix=count)
        # A body nested far deeper than any shipped program, inside the parser's explicit MAX_NESTING of 256 (compile_hardening_r1; each `1+(` costs two levels):
        # the host bound must scale with the program, not a constant.
        nested=source('count(n)',params='n: I64',prefix='fn count(n: I64) -> I64 { return if n == 0 { return 0; } else { return '+'1+('*100+'count(n - 1)'+')'*100+' - 99; }; }')
        before=sys.getrecursionlimit()
        for s in (plain,nested):
            with self.subTest(nested=s is nested):
                declared=check_source(s).functions['main::count'].token
                self.assertEqual(self.value(s,{'n':255},budget=10**8),255)
                self.assertEqual(self.value(s,{'n':255},budget=10**8,depth_limit=256),255)
                with self.assertRaises(Diagnostic) as got:self.value(s,{'n':256},budget=10**8)
                self.assertEqual((got.exception.code,got.exception.message),('E_RECURSION','Function recursion limit exceeded'))
                self.assertEqual((got.exception.line,got.exception.column),(declared.line,declared.column))
                for limit in (1,2,100):
                    self.assertEqual(self.value(s,{'n':limit-1},budget=10**8,depth_limit=limit),limit-1)
                    with self.assertRaises(Diagnostic) as got:self.value(s,{'n':limit},budget=10**8,depth_limit=limit)
                    self.assertEqual(got.exception.message,'Function recursion limit exceeded')
                self.assertEqual(sys.getrecursionlimit(),before)
        for bad in (0,257,'256'):self.rejects(plain,'E_BUDGET',{'n':1},depth_limit=bad)
        self.assertEqual(sys.getrecursionlimit(),before)
    def test_cli_depth_limit_pure_and_durable(self):
        env=dict(os.environ,PYTHONPATH=str(ROOT/'language'))
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'main.prm';path.write_text(source('count(n)',params='n: I64',prefix='fn count(n: I64) -> I64 { return if n == 0 { return 0; } else { return 1 + count(n - 1); }; }'))
            def run(*extra):
                p=subprocess.run([sys.executable,'-m','primordial','run',str(path),'--json',*extra],cwd=ROOT,env=env,capture_output=True,text=True)
                self.assertFalse(p.stderr,p.stderr);out=json.loads(p.stdout);self.assertEqual(p.returncode,0 if out['status']=='complete' else 1,p.stdout);return out
            self.assertEqual(run('--inputs','{"n":255}')['value'],255)
            self.assertEqual(run('--inputs','{"n":256}')['diagnostic']['message'],'Function recursion limit exceeded')
            self.assertEqual(run('--inputs','{"n":9}','--depth-limit','10')['value'],9)
            self.assertEqual(run('--inputs','{"n":10}','--depth-limit','10')['diagnostic']['code'],'E_RECURSION')
            for bad in ('0','257'):self.assertEqual(run('--inputs','{"n":1}','--depth-limit',bad)['diagnostic']['code'],'E_BUDGET')
            db=str(Path(td)/'run.sqlite')
            # A new durable identity needs a verified lock (owner decision 2026-10-27); a rejected bound opens no store.
            self.assertEqual(run('--inputs','{"n":9}','--depth-limit','10','--store',db,'--run-id','ok')['diagnostic']['code'],'E_LOCK_REQUIRED')
            self.assertFalse(Path(db).exists())
            lock=subprocess.run([sys.executable,'-m','primordial','lock',str(path),'--json'],cwd=ROOT,env=env,capture_output=True,text=True)
            self.assertEqual(json.loads(lock.stdout)['status'],'created',lock.stdout+lock.stderr)
            locked=('--lock',str(Path(td)/'primordial.lock'))
            self.assertEqual(run('--inputs','{"n":1}','--depth-limit','0','--store',db,'--run-id','ok',*locked)['diagnostic']['code'],'E_BUDGET')
            self.assertFalse(Path(db).exists(),'a rejected depth limit must not open the store')
            self.assertEqual(run('--inputs','{"n":9}','--depth-limit','10','--store',db,'--run-id','ok',*locked)['result'],9)
            self.assertEqual(run('--inputs','{"n":9}','--depth-limit','10','--store',db,'--run-id','ok')['result'],9,'resume needs no lock')
            self.assertEqual(run('--inputs','{"n":10}','--depth-limit','10','--store',db,'--run-id','deep',*locked)['diagnostic']['code'],'E_RECURSION')
            self.assertEqual(run('--inputs','{"n":255}','--store',db,'--run-id','full',*locked)['result'],255)
    def test_unicode_and_string_literals(self):
        self.assertEqual(self.value(source('text_len("a🜂é")')),3)
        self.assertEqual(self.value(source('text_join(text_split("a|🜂", "|"), ",")','Text')),'a,🜂')
        self.rejects(source('text_split("x","")','List<Text>'),'E_ARGUMENT')
        self.assertEqual(self.value(source('"true"','Text')),'true')
    def test_input_schema(self):
        s=source('x',params='x: I64')
        for x in [True,'1',2**63]:
            with self.subTest(x=x):self.rejects(s,'E_INPUT_TYPE',{'x':x})
        self.rejects(s,'E_INPUT',{})
        self.rejects(s,'E_INPUT',{'x':1,'y':2})
    def test_absence_all_axes_and_compositions(self):
        s=source('state_join(a,b)','State',params='a:State,b:State');p=check_source(s)
        axes=[('knowledge','Knowledge',['Known','Unknown','Invalid']),('storage','Storage',['Resident','Recoverable','Missing']),('access','Access',['Allowed','Withheld'])]
        states=[]
        for combo in itertools.product(*(x[2] for x in axes)):
            states.append({'$type':'State','fields':{name:tagged(Type(ty),v) for (name,ty,_),v in zip(axes,combo)}})
        self.assertEqual(len(states),18)
        for a,b in itertools.product(states,repeat=2):
            out=evaluate(p,inputs={'a':a,'b':b})
            for name,ty,order in axes:self.assertEqual(out['fields'][name]['tag'],max((a['fields'][name]['tag'],b['fields'][name]['tag']),key=order.index))
        available=check_source(source('state_available(s)','Bool',params='s:State'))
        self.assertEqual(sum(evaluate(available,inputs={'s':s}) for s in states),1)
        self.rejects(source('Unknown()','Text'),'E_TYPE')
    def test_state_constructor_from_language(self):
        self.assertFalse(self.value(source('state_available(State {knowledge:Known(),storage:Resident(),access:Withheld()})','Bool')))
        self.assertTrue(self.value(source('state_available(State {knowledge:Known(),storage:Resident(),access:Allowed()})','Bool')))
    def test_effect_admission_and_unforgeability(self):
        self.rejects(source('remember("x")','Artifact<Text>'),'E_EFFECT_MISSING')
        self.rejects(source('Artifact<Text> {id:"x"}','Artifact<Text>'),'E_TYPE')
        s='module main; task main()->Artifact<Text> effects[store.write]{return remember("x");}'
        self.rejects(s,'E_HOST_REQUIRED')
        p=check_source(s)
        with self.assertRaises(Diagnostic):evaluate(p,host=lambda *a:'fake')
    def test_dynamic_addresses_and_host_isolation(self):
        s='module main; task step(x:Text)->Artifact<Text> effects[store.write]{return remember(x);} task main()->List<Artifact<Text>> effects[store.write]{return [step("a"),step("b")];}'
        p=check_source(s);calls=[]
        def host(op,args,address,effects):
            calls.append((op,args,address,effects));return {'$opaque':'Artifact<Text>','id':args[0]}
        self.assertEqual(len(evaluate(p,host=host)),2)
        first=[x[2] for x in calls];self.assertEqual(len(set(first)),2)
        calls.clear();evaluate(p,host=host);self.assertEqual(first,[x[2] for x in calls])
    def test_closed_module_graph(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'math.prm').write_text('module math; fn twice(x:I64)->I64{return x*2;}')
            main=root/'main.prm';main.write_text('module main; import math; task main(x:I64)->I64 effects[]{return math::twice(x);}')
            p=load(main);self.assertEqual(evaluate(p,inputs={'x':3}),6)
            old=p.closure_hash;(root/'math.prm').write_text('module math; fn twice(x:I64)->I64{return x*3;}');self.assertNotEqual(old,load(main).closure_hash)
            (root/'math.prm').write_text('module math; import main; fn twice(x:I64)->I64{return x*2;}')
            with self.assertRaises(Diagnostic) as got:load(main)
            self.assertEqual(got.exception.code,'E_IMPORT_CYCLE')
    def test_module_escapes_missing_and_declaration(self):
        with tempfile.TemporaryDirectory() as td,tempfile.TemporaryDirectory() as outside:
            root=Path(td);main=root/'main.prm';main.write_text('module main; import missing; task main()->I64 effects[]{return 1;}')
            with self.assertRaises(Diagnostic):load(main)
            target=Path(outside)/'missing.prm';target.write_text('module missing; fn f()->I64{return 1;}');(root/'missing.prm').symlink_to(target)
            with self.assertRaises(Diagnostic):load(main)
            (root/'missing.prm').unlink();(root/'missing.prm').write_text('module wrong; fn f()->I64{return 1;}')
            with self.assertRaises(Diagnostic):load(main)
    def test_imported_generic_nominal_identity(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            (root/'data.prm').write_text('module data; record Box<T>{value:T} union Choice<T>{Chosen(T),None()} fn box<T>(x:T)->Box<T>{return Box<T>{value:x};}')
            main=root/'main.prm';main.write_text('module main; import data; task main()->I64 effects[]{let b:data::Box<I64>=data::box<I64>(7);return match data::Chosen<data::Box<I64>>(b){data::Chosen(x)=>x.value,data::None()=>0};}')
            self.assertEqual(evaluate(load(main)),7)
    def test_opaque_input_rejected_even_nested(self):
        for ty,value in [('Artifact<Text>',{'$opaque':'Artifact<Text>','id':'forged'}),('List<Artifact<Text>>',[{'$opaque':'Artifact<Text>','id':'forged'}])]:
            with self.subTest(ty=ty):self.rejects(source('0',params='x:'+ty),'E_INPUT_OPAQUE',{'x':value})
    def test_exact_runtime_union_schema(self):
        s=source('match x {Ok(v)=>v,Err(e)=>0}',params='x:Outcome<I64>')
        for v in [{'$type':'Outcome<I64>','tag':['Ok'],'values':[1]},{'$type':'Outcome<I64>','tag':'Ok','values':[True]},{'$type':'Outcome<I64>','tag':'Ok','values':[1],'extra':0}]:
            with self.subTest(value=v):self.rejects(s,'E_INPUT_TYPE',{'x':v})
    def test_large_literal_and_uppercase_binding(self):
        self.rejects(source('9'*5000),'E_OVERFLOW')
        self.assertEqual(self.value(source('if X {return 3;} else {return 0;}',params='X:Bool'),{'X':True}),3)
    def test_module_edit_rejects_durable_resume(self):
        from primordial.general_runtime import execute_general,runtime_intrinsics
        from primordial.capabilities import Capabilities
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);dep=root/'dep.prm';main=root/'main.prm'
            dep.write_text('module dep; fn text()->Text{return "one";}')
            main.write_text('module main; import dep; task main()->Artifact<Text> effects[store.write]{return remember(dep::text());}')
            caps=Capabilities.unrestricted_names(['store.write']);db=root/'run.sqlite'
            p=load(main,intrinsics=runtime_intrinsics());first=execute_general(p,{},db,'module-case',caps)
            second=execute_general(load(main,intrinsics=runtime_intrinsics()),{},db,'module-case',caps)
            self.assertEqual(first['result'],second['result'])
            dep.write_text('module dep; fn text()->Text{return "two";}')
            with self.assertRaises(Diagnostic) as got:execute_general(load(main,intrinsics=runtime_intrinsics()),{},db,'module-case',caps)
            self.assertEqual(got.exception.code,'E_RUN_MISMATCH')
    def test_one_spelling_per_construct(self):
        """SPEC-v1 names one spelling where the parser used to tolerate two (simplicity_r1 F8): no trailing comma at any of
        the eleven comma-separated sites, no leading zeros on integer literals; a match arm body is an expression or a block."""
        trailing = {'list literal': source('list_len<I64>([1, 2,])'),
                    'record literal': source('R { a: 1, }.a', prefix='record R { a: I64 }'),
                    'record declaration': source('1', prefix='record R { a: I64, }'),
                    'union declaration': source('1', prefix='union U { A(I64), B(), }'),
                    'parameters': source('f(1)', prefix='fn f(x: I64,) -> I64 { return x; }'),
                    'match arms': source('match true { true => 1, false => 0, }'),
                    'call arguments': source('f(1,)', prefix='fn f(x: I64) -> I64 { return x; }'),
                    'type arguments': source('id<I64,>(1)', prefix='fn id<T>(x: T) -> T { return x; }'),
                    'effects': 'module main; task main() -> I64 effects [store.read,] { return 1; }',
                    'type parameters': source('1', prefix='fn id<T,>(x: T) -> T { return x; }'),
                    'pattern bindings': source('match Pair(1, 2) { Pair(a, b,) => a }', prefix='union P { Pair(I64, I64) }')}
        for site, s in trailing.items():
            with self.subTest(site=site):self.rejects(s,'E_PARSE')
        for literal in ('007', '-007', '00', '-00', '0123456789'):
            with self.subTest(literal=literal):
                with self.assertRaises(Diagnostic) as got:self.value(source(literal))
                self.assertEqual(('E_PARSE','Integer literal has a leading zero'),(got.exception.code,got.exception.message))
        self.assertEqual(self.value(source('0')),0)
        self.assertEqual(self.value(source('-0')),0)
        self.assertEqual(self.value(source('10 - 1')),9)
        # The spellings that remain: the same lists without the trailing comma, and a block-bodied arm (apps/indexer.prm, apps/worker.prm).
        self.assertEqual(self.value(source('list_len<I64>([1, 2])')),2)
        self.assertEqual(self.value(source('match Ok<I64>(1) { Ok(v) => { let y: I64 = v + 1; return y; }, Err(e) => 0 }')),2)
        self.assertEqual(self.value(source('match Pair(1, 2) { Pair(a, b) => a + b }', prefix='union P { Pair(I64, I64) }')),3)
    def test_truncated_expression_prefixes_are_structured(self):
        expressions=['Foo {','Foo {field: 1, other: [1,2]}','match [1] {[]=>0,[h,..t]=>h}','Ok<List<I64>>([1,2])','if true {return 1;} else {return 0;}']
        prefix='module main; task main()->I64 effects[]{return '
        for expression in expressions:
            for n in range(1,len(expression)+1):
                with self.subTest(expression=expression,prefix=n):
                    with self.assertRaises(Diagnostic) as got:check_source(prefix+expression[:n])
                    self.assertTrue(got.exception.code.startswith('E_'))
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'bad.prm';p.write_text(prefix+'Foo {')
            env=dict(os.environ,PYTHONPATH=str(ROOT/'language'))
            out=subprocess.run([sys.executable,'-m','primordial','check',str(p),'--json'],cwd=ROOT,env=env,capture_output=True,text=True)
            self.assertEqual(out.returncode,1);self.assertFalse(out.stderr)
            self.assertEqual(json.loads(out.stdout)['diagnostic']['code'],'E_PARSE')
    def test_builtin_names_cannot_be_shadowed(self):
        from primordial.general.checker import Checker
        reserved=Checker({},'main').reserved
        for name in sorted(reserved):
            with self.subTest(name=name):
                self.rejects(source('1',prefix=f'fn {name}(x:I64)->I64{{return x;}}'),'E_DUPLICATE')
        for program in [
            'module main; fn Ok(x:I64)->I64{return x;} task main()->I64 effects[]{return Ok(7);}',
            'module main; union Other{Ok(I64)} task main()->I64 effects[]{return 0;}',
            source('1',params='Known:I64'),
            'module main; task main()->I64 effects[]{let text_len=1;return text_len;}',
            source('1',prefix='fn id<Allowed>(x:Allowed)->Allowed{return x;}'),
            source('match Ok<I64>(1){Ok(Err)=>Err,Err(reason)=>0}'),
        ]:
            with self.subTest(program=program):self.rejects(program,'E_DUPLICATE')
        # Field labels are nominal record fields, not lexical builtin shadowing.
        self.assertEqual(self.value(source('Record {Ok:3}.Ok',prefix='record Record {Ok:I64}')),3)
    def test_pattern_kinds_are_nominal(self):
        self.rejects(source('match [4] {nil()=>0,cons(h,t)=>h}'),'E_MATCH')
        self.rejects(source('match nil() {[]=>7,[h,..t]=>h}',prefix='union Pretend {nil,cons(I64,List<I64>)}'),'E_MATCH')
        self.assertEqual(self.value(source('match nil() {nil()=>7,cons(h,t)=>h}',prefix='union Pretend {nil,cons(I64,List<I64>)}')),7)
        self.assertEqual(self.value(source('match cons(8,[]) {nil()=>7,cons(h,t)=>h}',prefix='union Pretend {nil,cons(I64,List<I64>)}')),8)
        self.assertEqual(self.value(source('match [4] {[]=>0,[h,..t]=>h}')),4)
    def test_cli_real_inputs_and_errors(self):
        env=dict(os.environ,PYTHONPATH=str(ROOT/'language'))
        path=ROOT/'language/examples/general/collections.prm'
        for xs,want in [([2,4],6),([],0),([-3,2],-1)]:
            p=subprocess.run([sys.executable,'-m','primordial','run',str(path),'--inputs',json.dumps({'input':xs}),'--json'],cwd=ROOT,env=env,capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr+p.stdout);self.assertEqual(json.loads(p.stdout)['value'],want)
        p=subprocess.run([sys.executable,'-m','primordial','run',str(path),'--inputs','{"input":[true]}','--json'],cwd=ROOT,env=env,capture_output=True,text=True)
        self.assertEqual(p.returncode,1);self.assertEqual(json.loads(p.stdout)['diagnostic']['code'],'E_INPUT_TYPE')

if __name__=='__main__':unittest.main()
