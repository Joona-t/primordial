# SPDX-License-Identifier: AGPL-3.0-or-later
"""Executed ABI fixtures; no mock transports or real model/provider requests."""
import json
import os
import select
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from primordial.frontend import Diagnostic
from primordial.general import check_source
from primordial.general_runtime import execute_general,runtime_intrinsics,inspect_general,reconcile,verify_operator_attestation
from primordial.capabilities import Capabilities
from primordial.concurrency import Budget
from primordial.interop import Registry,foreign_type,validate_plain

LANGUAGE=Path(__file__).resolve().parents[1]
FIXTURE=Path(__file__).parent/'fixtures'/'interop'
SOURCE='module main; task main(input: Text) -> Text effects [foreign.call] { return foreign_echo(input); }'

class InteropTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if shutil.which('cargo') is None: raise RuntimeError('Rust fixture is required, not a skipped check')
        cls.build=tempfile.TemporaryDirectory(prefix='primordial-interop-rust-')
        build=subprocess.run(['cargo','build','--offline','--manifest-path',str(FIXTURE/'rust'/'Cargo.toml'),'--target-dir',cls.build.name],capture_output=True,text=True,timeout=90)
        if build.returncode: raise RuntimeError(build.stderr)
        cls.rust=Path(cls.build.name)/'debug'/'primordial-foreign-fixture'
    @classmethod
    def tearDownClass(cls): cls.build.cleanup()
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.marker=self.root/'calls.log';self.db=self.root/'store.sqlite';self.http=None
    def tearDown(self):
        if self.http:
            self.http.terminate(); self.http.wait(timeout=3);self.http.stdout.close();self.http.stderr.close()
        self.tmp.cleanup()
    def config(self,transport,**changes):
        config={'name':'foreign_echo','params':['Text'],'result':'Text','revision':'fixture-v1','transport':transport}
        if transport=='python':config['argv']=[sys.executable,str(FIXTURE/'python_endpoint.py'),str(self.marker)]
        elif transport=='rust':config['argv']=[str(self.rust),str(self.marker)]
        elif transport=='mcp':config.update(argv=[sys.executable,str(FIXTURE/'mcp_endpoint.py'),str(self.marker)],tool='echo',parameter_names=['input'])
        else:
            if self.http is None:
                self.http=subprocess.Popen([sys.executable,str(FIXTURE/'http_endpoint.py'),str(self.marker)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
                ready,_,_=select.select([self.http.stdout],[],[],3)
                line=self.http.stdout.readline() if ready else ''
                if not line.strip():
                    if self.http.poll() is None: self.http.kill()
                    self.http.wait(timeout=3)
                    detail=self.http.stderr.read(4096)
                    self.fail(f'HTTP fixture startup failed (returncode={self.http.returncode}): {detail}')
                self.port=int(line)
            config['url']=f'http://127.0.0.1:{self.port}/echo'
        config.update(changes);return config
    def registry(self,transport,**changes):return Registry([self.config(transport,**changes)])
    def program(self,registry,source=SOURCE):return check_source(source,intrinsics=runtime_intrinsics(registry))
    def execute(self,registry,value='hello',**kwargs):
        caps=kwargs.pop('caps',Capabilities({'foreign.call':['foreign_echo']}))
        return execute_general(self.program(registry),{'input':value},self.db,kwargs.pop('run_id','run'),caps,foreign_registry=registry,**kwargs)
    def code(self,expected,call):
        with self.assertRaises(Diagnostic) as caught:call()
        self.assertEqual(caught.exception.code,expected)
    def calls(self):return self.marker.read_text().splitlines() if self.marker.exists() else []
    def test_each_real_transport_success_replay_revoked_scope(self):
        for transport in ('python','rust','mcp','http'):
            with self.subTest(transport=transport):
                r=self.registry(transport);run_id=transport
                self.assertEqual(self.execute(r,run_id=run_id)['result'],'observed:hello')
                count=len(self.calls())
                self.assertEqual(self.execute(r,run_id=run_id)['result'],'observed:hello')
                self.assertEqual(len(self.calls()),count)
                self.code('E_PERMISSION',lambda:self.execute(r,run_id=run_id,caps=Capabilities({'foreign.call':['other']})))
                self.assertEqual(len(self.calls()),count)
                info=inspect_general(self.db,run_id)
                self.assertFalse(info['uncertain']);self.assertEqual(len(info['intents']),1)
                receipt=json.loads(info['provider_receipts'][0]['body'])
                self.assertFalse(receipt['verified_provenance']);self.assertTrue(receipt['opaque_external_effects'])
                if transport=='mcp':self.assertIn('initialize,initialized,tools/call',self.calls())
    def test_each_real_transport_invalid_forged_protocol_no_retry(self):
        for transport in ('python','rust','mcp','http'):
            r=self.registry(transport)
            for mode in ('malformed','forged','protocol','exit'):
                with self.subTest(transport=transport,mode=mode):
                    run_id=transport+'-'+mode
                    self.code('E_EFFECT_UNCERTAIN',lambda:self.execute(r,mode,run_id=run_id))
                    count=len(self.calls());self.assertGreater(count,0)
                    self.code('E_EFFECT_UNCERTAIN',lambda:self.execute(r,mode,run_id=run_id))
                    self.assertEqual(len(self.calls()),count)
                    info=inspect_general(self.db,run_id)
                    self.assertEqual(len(info['uncertain']),1);self.assertFalse(info['events'])
    def test_each_transport_bounds_and_denial_before_intent(self):
        for transport in ('python','rust','mcp','http'):
            r=self.registry(transport,timeout=.35,max_output=2048)
            with self.subTest(transport=transport):
                count=len(self.calls())
                self.code('E_PERMISSION',lambda:self.execute(r,run_id=transport+'-denied',caps=Capabilities({'foreign.call':[]})))
                self.assertEqual(len(self.calls()),count)
                self.assertFalse(inspect_general(self.db,transport+'-denied')['intents'])
                for mode in ('timeout','oversize'):
                    self.code('E_EFFECT_UNCERTAIN',lambda:self.execute(r,mode,run_id=transport+'-'+mode))
                    self.assertEqual(len(inspect_general(self.db,transport+'-'+mode)['uncertain']),1)
    def test_typed_inputs_effects_and_unforgeable_schema(self):
        r=self.registry('python')
        self.code('E_EFFECT_MISSING',lambda:self.program(r,SOURCE.replace('effects [foreign.call]','effects []')))
        self.code('E_INPUT_TYPE',lambda:self.execute(r,True))
        self.assertFalse(self.calls())
        for bad in ('Artifact<Text>','Recovery<Text>','Receipt','Child<Text>','main::Evidence'):
            self.code('E_FOREIGN_CONFIG',lambda: self.registry('python',result=bad))
        for value,kind in [(True,'I64'),({'$opaque':'Artifact<Text>','id':'x'},'Text'),({'$type':'Outcome<Text>','tag':'Ok','values':['x'],'verified':True},'Outcome<Text>')]:
            self.code('E_FOREIGN_VALUE',lambda:validate_plain(value,foreign_type(kind)))
        for kind,value in [('I64',42),('Bool',True),('Unit',None),('List<I64>',[1,2]),('Outcome<Text>',{'$type':'Outcome<Text>','tag':'Ok','values':['plain']})]:
            reg=self.registry('python',params=[kind],result=kind)
            source=f'module main; task main(input: {kind}) -> {kind} effects [foreign.call] {{ return foreign_echo(input); }}'
            result=execute_general(self.program(reg,source),{'input':value},self.db,'typed-'+kind.replace('<','-').replace('>',''),Capabilities({'foreign.call':['foreign_echo']}),foreign_registry=reg)
            self.assertEqual(result['result'],value)
    def test_registry_drift_and_script_change_reject_before_action(self):
        r=self.registry('python');self.execute(r)
        count=len(self.calls())
        for change in ({'revision':'v2'},{'argv':[sys.executable,str(FIXTURE/'python_endpoint.py'),str(self.root/'other')]}):
            changed=self.registry('python',**change)
            # Check an input-compatible program for identity admission; runtime
            # identity rejects before evaluation or any effect.
            caps=Capabilities({'foreign.call':['foreign_echo'],'file.read':['named']})
            self.code('E_RUN_MISMATCH',lambda:self.execute(changed,caps=caps))
        for change in ({'params':['I64']},{'result':'I64'},{'scopes':{'file.read':'named'}}):
            changed=self.registry('python',**change)
            self.code('E_FOREIGN_SIGNATURE',lambda:execute_general(self.program(r),{'input':'hello'},self.db,'run',caps,foreign_registry=changed))
        self.assertEqual(len(self.calls()),count)
        script=self.root/'mutable.py';script.write_text((FIXTURE/'python_endpoint.py').read_text())
        mutable=self.registry('python',argv=[sys.executable,str(script),str(self.marker)])
        self.execute(mutable,run_id='mutable');script.write_text(script.read_text()+'\n# altered\n')
        self.code('E_FOREIGN_IDENTITY',lambda:self.execute(mutable,run_id='mutable'))
    def test_http_redirect_and_exact_endpoint_identity(self):
        r=self.registry('http')
        self.code('E_EFFECT_UNCERTAIN',lambda:self.execute(r,'redirect'))
        self.assertEqual(self.calls(),['/echo'])
        changed=self.registry('http',url=f'http://127.0.0.1:{self.port}/changed')
        self.code('E_RUN_MISMATCH',lambda:self.execute(changed,'redirect'))
        self.assertEqual(self.calls(),['/echo'])
        self.code('E_FOREIGN_CONFIG',lambda:self.registry('http',url='http://example.com'))
    def test_call_output_budgets_uncertainty_and_foreign_reconcile_refused(self):
        r=self.registry('python')
        self.code('E_BUDGET',lambda:self.execute(r,budget=Budget(calls=0)))
        self.assertFalse(self.calls())
        self.code('E_EFFECT_UNCERTAIN',lambda:self.execute(r,budget=Budget(output_bytes=1)))
        info=inspect_general(self.db,'run');self.assertEqual(len(info['uncertain']),1);self.assertFalse(info['events'])
        intent=json.loads(info['intents'][0]['identity'])
        self.code('E_RECONCILE_UNSUPPORTED',lambda:reconcile(self.db,'run',info['intents'][0]['address'],{'receipt_id':'x','intent':intent,'text':'fake','evidence':{'some':'claim'}},verify_receipt=verify_operator_attestation))
        count=len(self.calls());self.code('E_EFFECT_UNCERTAIN',lambda:self.execute(r));self.assertEqual(len(self.calls()),count)
    def test_extra_scope_duplicate_json_and_same_run_process_race(self):
        reg=self.registry('python',scopes={'file.read':'fixture-input'})
        source=SOURCE.replace('[foreign.call]','[foreign.call, file.read]')
        checked=self.program(reg,source)
        self.code('E_PERMISSION',lambda:execute_general(checked,{'input':'hello'},self.db,'scope',Capabilities({'foreign.call':['foreign_echo'],'file.read':['other']}),foreign_registry=reg))
        self.assertFalse(self.calls());self.assertFalse(inspect_general(self.db,'scope')['intents'])
        reg=self.registry('python')
        self.code('E_EFFECT_UNCERTAIN',lambda:self.execute(reg,'duplicate',run_id='duplicate'))
        self.assertFalse(inspect_general(self.db,'duplicate')['events'])
        # Two independent CLI hosts execute the same typed program and journal.
        source_path=self.root/'race.prm';source_path.write_text(SOURCE)
        config=self.root/'race-registry.json';config.write_text(json.dumps({'abi':'primordial-foreign-1','entries':[self.config('python')]}))
        env=dict(os.environ,PYTHONPATH=str(LANGUAGE));before=len(self.calls())
        # A new durable identity needs a verified lock through the CLI (owner decision 2026-10-27); both hosts verify the same lock.
        lock=subprocess.run([sys.executable,'-m','primordial','lock',str(source_path),'--foreign-registry',str(config),'--output',str(self.root/'race.lock'),'--json'],env=env,capture_output=True,text=True)
        self.assertEqual(lock.returncode,0,lock.stdout+lock.stderr)
        args=[sys.executable,'-m','primordial','run',str(source_path),'--lock',str(self.root/'race.lock'),'--foreign-registry',str(config),'--allow','foreign.call','--store',str(self.db),'--run-id','race','--inputs','{"input":"overlap"}','--max-calls','1','--json']
        processes=[subprocess.Popen(args,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(2)]
        try:
            outputs=[p.communicate(timeout=10) for p in processes]
            self.assertIn(0,[p.returncode for p in processes],outputs)
            for p,(out,err) in zip(processes,outputs):
                if p.returncode: self.assertEqual(json.loads(out)['diagnostic']['code'],'E_EFFECT_UNCERTAIN',err)
        finally:
            for p in processes:
                if p.poll() is None:p.kill();p.wait()
        self.assertEqual(len(self.calls())-before,1)
        info=inspect_general(self.db,'race');self.assertEqual(len(info['intents']),1);self.assertFalse(info['uncertain'])

    def test_direct_script_alias_and_relative_binding_resume(self):
        source=SOURCE.replace('return foreign_echo(input);',
            'let first = foreign_echo(input); let paused = checkpoint(); return foreign_echo(input);')
        for transport in ('python','mcp'):
            for relative in (False,True):
                with self.subTest(transport=transport,relative=relative):
                    folder=self.root/(transport+str(relative));folder.mkdir()
                    original=FIXTURE/('python_endpoint.py' if transport=='python' else 'mcp_endpoint.py')
                    a=folder/'a.py';b=folder/'b.py';alias=folder/'entry.py'
                    a.write_text(original.read_text().replace("'observed:'","'observed:A:'"))
                    b.write_text(original.read_text().replace("'observed:'","'observed:B:'"))
                    alias.symlink_to(a.name)
                    configured='entry.py' if relative else str(alias)
                    old_cwd=Path.cwd()
                    try:
                        if relative:os.chdir(folder)
                        config=self.config(transport,argv=[sys.executable,configured,str(self.marker)])
                        registry=Registry([config])
                        self.assertEqual(registry.endpoints['foreign_echo'].descriptor['argv'][1],str(a.resolve()))
                        program=self.program(registry,source);run_id=transport+'-'+str(relative)
                        def execute(reg):
                            return execute_general(program,{'input':'hello'},self.db,run_id,
                                Capabilities({'foreign.call':['foreign_echo']}),foreign_registry=reg)
                        self.assertEqual(execute(registry)['status'],'paused')
                        alias.unlink();alias.symlink_to(b.name)
                        before=len(self.calls())
                        self.assertEqual(execute(registry)['result'],'observed:A:hello')
                        self.assertEqual(len(self.calls()),before+1)
                        changed=Registry([config])
                        self.code('E_RUN_MISMATCH',lambda:execute(changed))
                        self.assertEqual(len(self.calls()),before+1)
                    finally:os.chdir(old_cwd)

    def test_extensionless_relative_script_after_interpreter_flags(self):
        cwd=Path.cwd()
        try:
            os.chdir(self.root)
            for transport in ('python','mcp'):
                original=FIXTURE/('python_endpoint.py' if transport=='python' else 'mcp_endpoint.py')
                script=self.root/(transport+'-script');script.write_text(original.read_text())
                config=self.config(transport,argv=[sys.executable,'-I',script.name,str(self.marker)])
                reg=Registry([config])
                self.assertEqual(reg.endpoints['foreign_echo'].descriptor['argv'][2],str(script.resolve()))
                self.assertEqual(self.execute(reg,run_id=transport+'-flags')['result'],'observed:hello')
        finally:os.chdir(cwd)

    def test_dependency_alias_binding_relative_and_argv_reference(self):
        a=self.root/'data-a.txt';b=self.root/'data-b.txt';alias=self.root/'data.txt'
        a.write_text('A');b.write_text('B');alias.symlink_to(a.name)
        original_cwd=Path.cwd()
        try:
            os.chdir(self.root)
            config=self.config('python',dependencies=['data.txt'],
                argv=[sys.executable,str(FIXTURE/'python_endpoint.py'),str(self.marker),'data.txt'])
            reg=Registry([config]);descriptor=reg.endpoints['foreign_echo'].descriptor
            self.assertEqual(descriptor['argv'][-1],str(a.resolve()))
            self.assertEqual(descriptor['path_bindings'],{str(Path('data.txt').absolute()):str(a.resolve())})
            self.execute(reg)
            before=self.db.read_bytes();count=len(self.calls())
            alias.unlink();alias.symlink_to(b.name)
            self.code('E_FOREIGN_IDENTITY',lambda:self.execute(reg))
            self.assertEqual(self.db.read_bytes(),before);self.assertEqual(len(self.calls()),count)
            self.code('E_RUN_MISMATCH',lambda:self.execute(Registry([config])))
            self.assertEqual(self.db.read_bytes(),before);self.assertEqual(len(self.calls()),count)
        finally:os.chdir(original_cwd)

    def test_canonical_path_replaced_by_alias_rejects_before_invocation(self):
        script=self.root/'canonical.py';other=self.root/'identical.py'
        script.write_text((FIXTURE/'python_endpoint.py').read_text());other.write_bytes(script.read_bytes())
        reg=self.registry('python',argv=[sys.executable,str(script),str(self.marker)])
        self.execute(reg);count=len(self.calls());before=self.db.read_bytes()
        script.unlink();script.symlink_to(other.name)
        self.code('E_FOREIGN_IDENTITY',lambda:self.execute(reg))
        self.assertEqual(len(self.calls()),count);self.assertEqual(self.db.read_bytes(),before)

    def test_canonical_descriptor_compatibility_and_missing_direct_script(self):
        from primordial.interop import file_hash
        from primordial.runtime import canonical,digest
        config=self.config('python',dependencies=[str(FIXTURE/'python_endpoint.py')])
        reg=Registry([config])
        # Prior descriptor algorithm for already-canonical absolute paths: no
        # additive binding field or unconditional version bump may invalidate it.
        expected=dict(config);expected.pop('dependencies')
        expected['argv']=list(config['argv']);expected['argv'][0]=str(Path(sys.executable).resolve())
        expected.update(scopes={'foreign.call':'foreign_echo'},timeout=10,max_output=65536,abi='primordial-foreign-1')
        expected['files']={p:file_hash(p) for p in sorted({expected['argv'][0],expected['argv'][1]})}
        self.assertEqual(reg.endpoints['foreign_echo'].encoded,canonical(expected))
        self.assertEqual(reg.identity,digest(canonical({'foreign_echo':expected})))
        self.code('E_FOREIGN_CONFIG',lambda:self.registry('python',argv=[sys.executable,str(self.root/'missing.py')]))

    def test_symlink_loops_reject_cleanly_at_every_resolve_site(self):
        """A self-referential symlink at a dependency, direct script, executable or registered file is the same
        diagnostic a missing file gets, on every supported Python (3.11/3.12 raise RuntimeError from Path.resolve)."""
        loop=self.root/'loop';loop.symlink_to('loop')
        self.code('E_FOREIGN_CONFIG',lambda:self.registry('python',dependencies=[str(loop)]))
        script_loop=self.root/'script.py';script_loop.symlink_to('script.py')
        self.code('E_FOREIGN_CONFIG',lambda:self.registry('python',argv=[sys.executable,str(script_loop),str(self.marker)]))
        self.code('E_FOREIGN_CONFIG',lambda:self.registry('python',argv=[str(loop),str(FIXTURE/'python_endpoint.py')]))
        dep=self.root/'dep.txt';dep.write_text('x')
        bound=self.registry('python',dependencies=[str(dep)])
        dep.unlink();dep.symlink_to('dep.txt')
        self.code('E_FOREIGN_IDENTITY',lambda:bound.endpoints['foreign_echo'].verify_files())
        self.code('E_FOREIGN_IDENTITY',lambda:self.execute(bound))
        self.assertEqual([],self.calls(),'no endpoint ran')
        # Through the real CLI: registry file naming the loop; then a run whose registered dependency became a loop.
        source=self.root/'main.prm';source.write_text(SOURCE)
        env=dict(os.environ,PYTHONPATH=str(LANGUAGE));base=[sys.executable,'-m','primordial']
        def cli(*args):
            p=subprocess.run(base+list(args)+['--json'],env=env,capture_output=True,text=True,timeout=120)
            self.assertEqual('',p.stderr,'a symlink loop must not surface as a Python traceback')
            return p.returncode,json.loads(p.stdout)
        for name,entry in (('dep',self.config('python',dependencies=[str(loop)])),('script',self.config('python',argv=[sys.executable,str(script_loop),str(self.marker)])),('argv0',self.config('python',argv=[str(loop),str(FIXTURE/'python_endpoint.py')]))):
            with self.subTest(site=name):
                registry=self.root/f'{name}.json';registry.write_text(json.dumps({'abi':'primordial-foreign-1','entries':[entry]}))
                code,body=cli('check',str(source),'--foreign-registry',str(registry))
                self.assertEqual((1,'E_FOREIGN_CONFIG'),(code,body['diagnostic']['code']))
        dep2=self.root/'dep2.txt';dep2.write_text('y')
        registry=self.root/'vf.json';registry.write_text(json.dumps({'abi':'primordial-foreign-1','entries':[self.config('python',dependencies=[str(dep2)])]}))
        self.assertEqual(0,cli('lock',str(source),'--foreign-registry',str(registry),'--output',str(self.root/'vf.lock'))[0])
        run=['run',str(source),'--lock',str(self.root/'vf.lock'),'--foreign-registry',str(registry),'--allow','foreign.call','--store',str(self.db),'--inputs','{"input":"hello"}']
        code,body=cli(*run,'--run-id','ok');self.assertEqual((0,'observed:hello'),(code,body['result']))
        dep2.unlink();dep2.symlink_to('dep2.txt')
        code,body=cli(*run,'--run-id','after');self.assertEqual((1,'E_FOREIGN_CONFIG'),(code,body['diagnostic']['code']))
        self.assertEqual(1,len(self.calls()),'the second run never reached the endpoint')
        self.assertEqual([],[r[0] for r in __import__('sqlite3').connect(str(self.db)).execute("select id from g_runs where id='after'")],'refused before the store was touched')

    def test_cli_real_python_registry(self):
        source=self.root/'main.prm';source.write_text(SOURCE)
        config=self.root/'registry.json';config.write_text(json.dumps({'abi':'primordial-foreign-1','entries':[self.config('python')]}))
        env=dict(os.environ,PYTHONPATH=str(LANGUAGE))
        base=[sys.executable,'-m','primordial']
        check=subprocess.run(base+['check',str(source),'--foreign-registry',str(config),'--json'],env=env,capture_output=True,text=True)
        self.assertEqual(check.returncode,0,check.stdout+check.stderr)
        # A new durable identity needs a verified lock through the CLI (owner decision 2026-10-27).
        lock=subprocess.run(base+['lock',str(source),'--foreign-registry',str(config),'--output',str(self.root/'main.lock'),'--json'],env=env,capture_output=True,text=True)
        self.assertEqual(lock.returncode,0,lock.stdout+lock.stderr)
        args=base+['run',str(source),'--lock',str(self.root/'main.lock'),'--foreign-registry',str(config),'--allow','foreign.call','--store',str(self.db),'--run-id','cli','--inputs','{"input":"hello"}','--json']
        first=subprocess.run(args,env=env,capture_output=True,text=True);self.assertEqual(first.returncode,0,first.stdout+first.stderr)
        second=subprocess.run(args,env=env,capture_output=True,text=True);self.assertEqual(second.returncode,0,second.stdout+second.stderr)
        self.assertEqual(json.loads(first.stdout)['result'],'observed:hello');self.assertEqual(len(self.calls()),1)

if __name__=='__main__':unittest.main()
