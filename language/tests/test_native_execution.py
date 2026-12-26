# SPDX-License-Identifier: AGPL-3.0-or-later
"""Actual compiled executable goldens, Python-free runs and reference comparison."""
import itertools
from contextlib import closing
import json
import os
import sqlite3
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from primordial.general import load,evaluate
from primordial.frontend import Diagnostic
from primordial.native_backend import compile_program
from primordial.general_runtime import execute_general
from primordial.capabilities import Capabilities

SOURCE='''module main;
import data;
record Pair {left:I64,right:I64}
fn id<T>(x:T)->T{return x;}
fn grow<T>(x:T)->I64{return grow<List<T>>([x]);}
fn recurse(x:I64)->I64{return recurse(x);}
fn sum(xs:List<I64>)->I64{return match xs{[]=>0,[h,..t]=>h+sum(t)};}
fn balanced(xs:List<I64>,low:I64,high:I64)->I64{return if low>=high{return 0;}else{return if high-low==1{return xs[low];}else{let mid=low+(high-low)/2;return balanced(xs,low,mid)+balanced(xs,mid,high);};};}
task main(input:List<I64>)->I64 effects[]{return balanced(input,0,list_len<I64>(input));}
task expanding()->I64 effects[]{return grow<I64>(0);}
task deep()->I64 effects[]{return recurse(0);}
task lists(xs:List<I64>)->I64 effects[]{return sum(xs);}
task arithmetic(x:I64,y:I64)->List<I64> effects[]{return [x+y,x-y,x*y,x/y,x%y];}
task quotient(x:I64,y:I64)->I64 effects[]{return x/y;}
task remainder(x:I64,y:I64)->I64 effects[]{return x%y;}
task negate(x:I64)->I64 effects[]{return -x;}
task short(x:Bool)->Bool effects[]{return x || (false && 1/0==0);}
task unicode(x:Text)->List<I64> effects[]{let message="🜂é";return [text_len(message),text_len(x),1/0];}
task order()->Pair effects[]{return Pair{right:1/0,left:9223372036854775807+1};}
task nested(x:I64)->I64 effects[]{let b:data::Box<I64>=data::box<I64>(x);return match data::Chosen<data::Box<I64>>(b){data::Chosen(y)=>y.value,data::None()=>0};}
task generic()->Text effects[]{return id<Text>("a🜂é");}
task boolmatch(x:Bool)->I64 effects[]{return match x{true=>7,false=>9};}
task parse(x:Text)->Outcome<I64> effects[]{return parse_i64(x);}
task texts(x:Text)->Text effects[]{return text_join(text_split(text_concat(x,"|🜂"),"|"),",");}
task bounds(xs:List<I64>,n:I64)->I64 effects[]{return xs[n];}
task ops(xs:List<I64>)->Outcome<I64> effects[]{let items=list_concat<I64>(xs,list_push<I64>([],4));return list_get<I64>(items,list_len<I64>(items)-1);}
task state(a:State,b:State)->State effects[]{return state_join(a,b);}
task available(a:State)->Bool effects[]{return state_available(a);}
task opaque(x:List<Artifact<Text>>)->I64 effects[]{return 0;}
fn count(n:I64)->I64{return if n==0{return 0;}else{return 1+count(n-1);};}
task depth(n:I64)->I64 effects[]{return count(n);}
'''

class NativeExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='primordial-native-execution-');cls.root=Path(cls.temp.name)
        (cls.root/'main.prm').write_text(SOURCE)
        (cls.root/'data.prm').write_text('module data;record Box<T>{value:T} union Choice<T>{Chosen(T),None()} fn box<T>(x:T)->Box<T>{return Box<T>{value:x};}')
        cls.program=load(cls.root/'main.prm');cls.binary=cls.root/'native'
        compile_program(cls.program,cls.binary,emit_rust=cls.root/'generated.rs')
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def run_native(self,entry='main',inputs=None,**options):
        args=[str(self.binary),'--json','--entry',entry,'--inputs',json.dumps({} if inputs is None else inputs)]
        for key,val in options.items():args.extend(['--'+key.replace('_','-'),str(val)])
        proc=subprocess.run(args,capture_output=True,text=True,timeout=30,env={**os.environ,'PATH':'/nonexistent'})
        self.assertEqual(proc.stderr,'');self.assertIn(proc.returncode,(0,1),proc.stdout)
        return json.loads(proc.stdout)
    def compare(self,entry,inputs=None,**options):
        native=self.run_native(entry,inputs,**options)
        try:expected=evaluate(self.program,entry=entry,inputs=inputs,**({'budget':options['fuel']} if 'fuel' in options else {}),**({'depth_limit':options['depth_limit']} if 'depth_limit' in options else {}))
        except Diagnostic as error:
            self.assertEqual(native['status'],'error',native)
            self.assertEqual((native['diagnostic']['code'],native['diagnostic']['line'],native['diagnostic']['column']),(error.code,error.line,error.column),native)
        else:self.assertEqual(native.get('value'),expected,native)
        return native
    def test_variable_inputs_python_absent_and_direct_code(self):
        for xs in ([],[1,2,3],[-9,4,6],list(range(1000))):
            result=self.compare('main',{'input':xs},fuel=1000000);self.assertEqual(result['value'],sum(xs))
        generated=(self.root/'generated.rs').read_text();self.assertNotIn('eval_node',generated);self.assertNotIn('python',generated.lower());self.assertIn('fn f_',generated)
        self.assertEqual(self.compare('nested',{'x':37})['value'],37)
        self.assertEqual(self.compare('generic')['value'],'a🜂é')
    def test_arithmetic_error_goldens_and_order(self):
        for x,y,want in [(7,3,[10,4,21,2,1]),(-7,3,[-4,-10,-21,-2,-1]),(7,-3,[4,10,-21,-2,1])]:self.assertEqual(self.compare('arithmetic',{'x':x,'y':y})['value'],want)
        for entry,inputs,code in [('arithmetic',{'x':2**63-1,'y':1},'E_OVERFLOW'),('quotient',{'x':-2**63,'y':-1},'E_OVERFLOW'),('remainder',{'x':-2**63,'y':-1},'E_OVERFLOW'),('negate',{'x':-2**63},'E_OVERFLOW'),('quotient',{'x':1,'y':0},'E_DIV_ZERO'),('order',{},'E_DIV_ZERO')]:self.assertEqual(self.compare(entry,inputs)['diagnostic']['code'],code)
    def test_fuel_and_bounded_generic_expansion(self):
        for fuel in range(1,65):self.compare('main',{'input':[3,4]},fuel=fuel)
        for entry in ['expanding','deep']:
            self.assertEqual(self.compare(entry,depth_limit=8)['diagnostic']['code'],'E_RECURSION')
            self.assertEqual(self.compare(entry,fuel=12)['diagnostic']['code'],'E_BUDGET')
    def test_deep_recursion_language_and_reference_host_bounds(self):
        # Both engines stop at the language bound with one code, span and message; the reference may not fall back to its host stack.
        native=self.compare('deep')
        self.assertEqual(native['diagnostic']['message'],'Function recursion limit exceeded')
        with self.assertRaises(Diagnostic) as got:evaluate(self.program,entry='deep')
        self.assertEqual((got.exception.code,got.exception.message),('E_RECURSION','Function recursion limit exceeded'))
        # Exact boundary: the entry is depth 0 and count(0) sits at depth n+1, so n=255 completes and n=256 exceeds 256 on both engines.
        self.assertEqual(self.compare('depth',{'n':255})['value'],255)
        self.assertEqual(self.compare('depth',{'n':256})['diagnostic']['message'],'Function recursion limit exceeded')
        for limit in (1,2,100,256):
            self.assertEqual(self.compare('depth',{'n':limit-1},depth_limit=limit)['value'],limit-1)
            self.assertEqual(self.compare('depth',{'n':limit},depth_limit=limit)['diagnostic']['code'],'E_RECURSION')
        for bad in (0,257):self.assertEqual(self.compare('depth',{'n':1},depth_limit=bad)['diagnostic']['code'],'E_BUDGET')
    def test_lists_and_short_circuit(self):
        for xs in [[],[2],[1,2,3]]:self.assertEqual(self.compare('lists',{'xs':xs})['value'],sum(xs))
        for x in [True,False]:self.assertEqual(self.compare('short',{'x':x})['value'],x)
        self.assertEqual(self.compare('ops',{'xs':[2,3]})['value'],{'$type':'Outcome<I64>','tag':'Ok','values':[4]})
        for n in [-1,2]:self.assertEqual(self.compare('bounds',{'xs':[1,2],'n':n})['diagnostic']['code'],'E_BOUNDS')
    def test_unicode_source_span_and_scalars(self):
        result=self.compare('unicode',{'x':'é🜂'})['diagnostic'];offset=SOURCE.index('1/0',SOURCE.index('task unicode'))+1
        self.assertEqual(result['span']['start']['offset'],offset)
        self.assertEqual(result['span']['end']['offset'],offset+1)
        self.assertTrue(result['source'].endswith('/main.prm'))
        self.assertEqual(self.compare('texts',{'x':'a|é'})['value'],'a,é,🜂')
        for x in ['0','-0','01','+1','9223372036854775808','🜂']:self.compare('parse',{'x':x})
    def test_state_all_axes(self):
        axes=[('knowledge','Knowledge',['Known','Unknown','Invalid']),('storage','Storage',['Resident','Recoverable','Missing']),('access','Access',['Allowed','Withheld'])]
        states=[{'$type':'State','fields':{name:{'$type':ty,'tag':tag,'values':[]} for (name,ty,_),tag in zip(axes,combo)}} for combo in itertools.product(*(a[2] for a in axes))]
        for a in states:
            self.compare('available',{'a':a})
            for b in states:self.compare('state',{'a':a,'b':b})
    def test_host_json_decoding_boundary(self):
        duplicate=subprocess.run([str(self.binary),'--entry','nested','--inputs','{"x":2,"x":9}'],capture_output=True,text=True,timeout=10)
        self.assertEqual(json.loads(duplicate.stdout)['value'],9)
        for raw in ['{"x":NaN}','{"x":Infinity}','{"x":-Infinity}',r'{"x":"\ud800"}',r'{"x":"\udfff"}']:
            with self.subTest(raw=raw),tempfile.TemporaryDirectory() as td:
                native=Path(td)/'native.sqlite';reference=Path(td)/'reference.sqlite'
                process=subprocess.run([str(self.binary),'--entry','nested','--inputs',raw,'--store',str(native),'--run-id','invalid'],capture_output=True,text=True,timeout=10)
                self.assertEqual(json.loads(process.stdout)['diagnostic']['code'],'E_INPUT');self.assertFalse(native.exists())
                with self.assertRaises(Diagnostic) as got:execute_general(self.program,json.loads(raw),reference,'invalid',Capabilities({}),entry='nested')
                self.assertEqual(got.exception.code,'E_INPUT_TYPE')
                # Typed inputs are admitted before the store is opened (durable_policy_scrutiny_r1 N3): the
                # reference, like the native binary above, leaves no store file and mints no identity.
                self.assertFalse(reference.exists(),'a rejected input must not create the store')
    def test_input_validation(self):
        for inputs in ({'x':True},{'x':'1'},{'x':2**63},{'x':1,'extra':2},{}):self.compare('nested',inputs)
        self.assertEqual(self.compare('opaque',{'x':[{'$opaque':'Artifact<Text>','id':'fake'}]})['diagnostic']['code'],'E_INPUT_OPAQUE')
    def test_notice_bundle_written_beside_the_suite_binary(self):
        # compile_program writes the third-party notice bundle next to every binary by default (owner decision 2026-10-27).
        bundle=self.binary.with_name(self.binary.name+'.notices')
        self.assertTrue((bundle/'THIRD-PARTY-NOTICES.md').is_file(),bundle)
        record=json.loads((bundle/'third-party-notices.json').read_text())
        self.assertEqual('.',record['output']);self.assertIn(record['status'],{'complete','incomplete'})
        self.assertTrue(record['packages'],'the bundle inventories the resolved crate graph')
        generated=(self.root/'generated.rs').read_text();self.assertIn('fn f_',generated,'emit_rust still lands beside the binary and the bundle')

if __name__=='__main__':unittest.main()
