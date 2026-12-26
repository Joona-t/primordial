# SPDX-License-Identifier: AGPL-3.0-or-later
"""Independent Rust IR checking, including forged executable representations."""
import copy
import json
import hashlib
import math
import random
import struct
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from primordial.general import check_source,load
from primordial.general_runtime import runtime_intrinsics
from primordial.general_ir import lower
from primordial.native_backend import checker_binary

ROOT=Path(__file__).resolve().parents[2]


def expression(node,kind):
    if node['kind']==kind:return node
    for child in node['children']:
        found=expression(child,kind)
        if found:return found


class NativeIrTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.checker=str(checker_binary())
    def verify(self,ir):
        raw=ir if isinstance(ir,bytes) else json.dumps(ir).encode()
        proc=subprocess.run([self.checker],input=raw,capture_output=True,timeout=20)
        self.assertEqual(proc.stderr,b'')
        return proc.returncode,json.loads(proc.stdout)
    def rejects(self,ir,code):
        rc,response=self.verify(ir)
        self.assertEqual(rc,1,response)
        self.assertEqual(response['diagnostic']['code'],code,response)
    def program(self,s):return lower(check_source(s,intrinsics=runtime_intrinsics()))
    def test_all_application_ir(self):
        for path in sorted((ROOT/'language/apps').glob('*.prm')):
            with self.subTest(path=path):
                ir=lower(load(path,root=path.parent,intrinsics=runtime_intrinsics()))
                rc,result=self.verify(ir)
                self.assertEqual(rc,0,result)
                self.assertEqual(result['closure_hash'],ir['closure_hash'])
    def test_forged_types_fields_calls_and_control_flow(self):
        source='module main;record Pair{x:I64,y:I64} fn id(x:I64)->I64{return x;} task main()->I64 effects[]{let p=Pair{x:2,y:3};return if true{return id(p.x);}else{return 0;};}'
        base=self.program(source)
        cases=[]
        bad=copy.deepcopy(base);bad['unknown']=1;cases.append((bad,'E_IR_SCHEMA'))
        bad=copy.deepcopy(base);del bad['declarations'][0]['body'];cases.append((bad,'E_IR_SCHEMA'))
        bad=copy.deepcopy(base);del bad['declarations'][0]['members'][0]['payload'];cases.append((bad,'E_IR_SCHEMA'))
        bad=copy.deepcopy(base);del bad['declarations'][-1]['body']['data'][0]['annotation'];cases.append((bad,'E_IR_SCHEMA'))
        bad=copy.deepcopy(base);bad['format']='primordial-ir-999';cases.append((bad,'E_IR_VERSION'))
        bad=copy.deepcopy(base);bad['closure_hash']='0'*64;cases.append((bad,'E_IR_HASH'))
        bad=copy.deepcopy(base);bad['declarations'][-1]['body']['type']={'name':'Text','args':[]};cases.append((bad,'E_IR_TYPE'))
        bad=copy.deepcopy(base);expression(bad['declarations'][-1]['body'],'call')['data']['resolved']=['intrinsic','text_len'];cases.append((bad,'E_IR_CALL'))
        bad=copy.deepcopy(base);expression(bad['declarations'][-1]['body'],'record')['data']['fields']=['x','x'];cases.append((bad,'E_IR_FIELDS'))
        bad=copy.deepcopy(base);expression(bad['declarations'][-1]['body'],'if')['children'].pop();cases.append((bad,'E_IR_SCHEMA'))
        bad=copy.deepcopy(base);bad['declarations'][-1]['body']['at']['offset']=99999;cases.append((bad,'E_IR_SPAN'))
        bad=copy.deepcopy(base);bad['declarations'][-1]['body']['at']['column']+=1;cases.append((bad,'E_IR_SPAN'))
        bad=copy.deepcopy(base);bad['declarations'][1]['name']='text_len';cases.append((bad,'E_IR_SCOPE'))
        bad=copy.deepcopy(base);bad['declarations'][1]['members'][0]['name']='Artifact';cases.append((bad,'E_IR_SCOPE'))
        for ir,code in cases:
            with self.subTest(code=code):self.rejects(ir,code)
    def test_effect_exhaustiveness_pattern_kind_and_unknown_opcode(self):
        source='module main;task main()->Artifact<Text> effects[store.write]{return remember("x");}'
        bad=self.program(source);bad['declarations'][0]['effects']=[];self.rejects(bad,'E_IR_EFFECT')
        source='module main;union My{cons(I64),nil()} task main()->I64 effects[]{return match cons(3){cons(n)=>n,nil()=>0};}'
        ir=self.program(source);self.assertEqual(self.verify(ir)[0],0)
        bad=copy.deepcopy(ir);match=expression(bad['declarations'][-1]['body'],'match');match['data'].pop();match['children'].pop();self.rejects(bad,'E_IR_EXHAUSTIVE')
        bad=copy.deepcopy(ir);expression(bad['declarations'][-1]['body'],'match')['data'][0]['kind']='list';self.rejects(bad,'E_IR_MATCH')
        bad=copy.deepcopy(ir);bad['declarations'][-1]['body']['kind']='host_python_eval';self.rejects(bad,'E_IR_OPCODE')
    def test_visibility_and_imports(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            (root/'main.prm').write_text('module main;import dep;task main()->I64 effects[]{return dep::f();}')
            (root/'dep.prm').write_text('module dep;import hidden;fn f()->I64{return hidden::secret();}')
            (root/'hidden.prm').write_text('module hidden;fn secret()->I64{return 7;}')
            ir=lower(load(root/'main.prm'))
            self.assertEqual(self.verify(ir)[0],0)
            target=next(d for d in ir['declarations'] if d['module']=='main')
            call=expression(target['body'],'call');call['data']['name']='hidden::secret';call['data']['resolved']=['function','hidden::secret']
            self.rejects(ir,'E_IR_CALL')
    def test_duplicate_json_excessive_nesting_and_foreign_forgery(self):
        self.rejects(b'{"format":1,"format":2}','E_IR_SCHEMA')
        self.rejects(b'['*2049+b'0'+b']'*2049,'E_IR_SCHEMA')
        self.rejects(b'{"x":NaN}','E_IR_SCHEMA')
        source='module main;task main()->I64 effects[]{return 1;}'
        ir=self.program(source)
        ir['externs']=[{'name':'foreign_bad','params':[],'result':{'name':'Artifact','args':[{'name':'Text','args':[]}]},'type_params':[],'effects':['foreign.call']}]
        self.rejects(ir,'E_IR_EXTERN')
    def test_finite_float_roundtrip_and_shortest_ties(self):
        rng=random.Random(87231);values=[]
        while len(values)<10000:
            value=struct.unpack('>d',rng.getrandbits(64).to_bytes(8,'big'))[0]
            if math.isfinite(value):values.append(value)
        values.extend([0.0,-0.0,math.nextafter(0.0,1.0),-math.nextafter(0.0,1.0),sys.float_info.min,sys.float_info.max])
        for boundary in [1e-4,1e16,1e23,sys.float_info.min]:
            values.extend([math.nextafter(boundary,0.0),boundary,math.nextafter(boundary,math.inf)])
        for bits in ['c2e9fbef02068424','c31a2afd00486bc1','431db329045ea1e9']:
            values.append(struct.unpack('>d',bytes.fromhex(bits))[0])
        expected=json.dumps(values,ensure_ascii=True,sort_keys=True,separators=(',',':'))
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'finite.json';path.write_text(expected)
            proc=subprocess.run([self.checker,str(path),'--canonical'],capture_output=True,text=True,timeout=10)
            self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
            observed=json.loads(proc.stdout)
            self.assertEqual(observed['canonical'],expected)
            self.assertEqual(observed['sha256'],hashlib.sha256(expected.encode()).hexdigest())
    def test_canonical_known_answer_vectors(self):
        vectors=json.loads((Path(__file__).resolve().parent/'fixtures'/'canonical-codec-vectors.json').read_text())
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'value.json'
            for case in vectors['positive_cases']:
                with self.subTest(case=case['id']):
                    path.write_text(case['input_json'])
                    proc=subprocess.run([self.checker,str(path),'--canonical'],capture_output=True,text=True,timeout=10)
                    self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
                    observed=json.loads(proc.stdout)
                    self.assertEqual(observed['canonical'],case['expected_canonical'])
                    self.assertEqual(observed['sha256'],case['expected_sha256_utf8'])

if __name__=='__main__':unittest.main()
