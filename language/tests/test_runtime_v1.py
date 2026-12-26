# SPDX-License-Identifier: AGPL-3.0-or-later
"""General runtime contract probes. Providers here are explicitly local fixtures."""
import json
import os
import shutil
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from primordial.frontend import Diagnostic
from primordial.general import check_source, load
from primordial.general_runtime import (Capabilities, GeneralStore, DurableHost, execute_general,
    runtime_intrinsics, inspect_general, reconcile, opaque, SEMANTICS, ReceiptAuthority, verify_operator_attestation)
from primordial.concurrency import Budget, Cancellation
from primordial.providers import LocalCLIProvider, OfflineProvider, ProviderResult, run_bounded, subscription_environment
from primordial.runtime import execute as legacy_execute

LANGUAGE = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / 'fixtures'


def program(source):
    return check_source(source, intrinsics=runtime_intrinsics())


class Counting(OfflineProvider):
    identity = 'counting-test-fixture-v1'
    def __init__(self): self.calls = 0
    def derive(self, text, **kw):
        self.calls += 1
        return ProviderResult(text.upper(), {'fixture': True})


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.db = self.root/'store.sqlite'
    def tearDown(self): self.tmp.cleanup()
    def run_program(self, source, inputs=None, effects=(), **kwargs):
        caps = kwargs.pop('caps', Capabilities.unrestricted_names(effects))
        return execute_general(program(source), inputs or {}, self.db, kwargs.pop('run_id','run'), caps, **kwargs)
    def assert_code(self, code, fn):
        with self.assertRaises(Diagnostic) as caught: fn()
        self.assertEqual(caught.exception.code, code)

    def test_legacy_actual_prechange_store_resumes(self):
        con=sqlite3.connect(self.db);con.executescript((FIXTURES/'legacy-5e709ec.sql').read_text());con.close()
        result=legacy_execute((FIXTURES/'legacy-5e709ec.prm').read_text(),self.db,'legacy',{'store.read','store.write','outbox.write'})
        self.assertEqual(result['status'],'complete')
        con=sqlite3.connect(self.db)
        self.assertEqual(con.execute('select count(*) from outbox').fetchone()[0],1)
        self.assertEqual(con.execute('select version from runs').fetchone()[0],'0.1.0');con.close()

    def test_changed_input_adapter_and_semantics_reject(self):
        src='module main; task main(x: Text) -> Text effects [store.write,store.read] { let a=remember(x); return artifact_text(a); }'
        effects=['store.write','store.read']
        self.assertEqual(self.run_program(src,{'x':'a'},effects)['result'],'a')
        before=self.db.read_bytes()
        self.assert_code('E_RUN_MISMATCH',lambda:self.run_program(src,{'x':'b'},effects))
        self.assert_code('E_RUN_MISMATCH',lambda:self.run_program(src,{'x':'a'},effects,adapter=Counting()))
        self.assertEqual(self.db.read_bytes(),before)

    def test_declared_semantics_lock_policy_and_argument_order_through_the_api(self):
        """Owner decisions 2026-10-27: alien store_meta is refused before mutation by both Python engines; a new
        identity is refused without a verified lock; arguments are validated before the store exists."""
        from primordial.migration import migrate
        from primordial.runtime import Store, check_declared_meta, LEGACY_FORMAT, LEGACY_SEMANTICS
        src='module main; task main(x: Text) -> Artifact<Text> effects [store.write] { return remember(x); }'
        effects=['store.write']
        for kwargs,code in (({'fuel':0},'E_BUDGET'),({'depth_limit':257},'E_BUDGET'),({'depth_limit':0},'E_BUDGET'),({'run_id':'bad id'},'E_RUN_ID'),({'allow_new_identity':False},'E_LOCK_REQUIRED')):
            with self.subTest(**kwargs):
                self.assert_code(code,lambda:self.run_program(src,{'x':'a'},effects,**kwargs))
                self.assertFalse(self.db.exists(),'a rejected run must not create the store')
        self.assertEqual(self.run_program(src,{'x':'a'},effects)['result'],self.run_program(src,{'x':'a'},effects,allow_new_identity=False)['result'],'resume does not need a lock')
        before=self.db.read_bytes()
        self.assert_code('E_LOCK_REQUIRED',lambda:self.run_program(src,{'x':'a'},effects,run_id='other',allow_new_identity=False))
        self.assert_code('E_BUDGET',lambda:self.run_program(src,{'x':'a'},effects,run_id='other',fuel=0))
        self.assertEqual(self.db.read_bytes(),before)
        self.assertEqual('migrated',migrate(self.db,'meta-1')['status'])
        con=sqlite3.connect(self.db);con.execute("UPDATE store_meta SET value='alien-semantics-9' WHERE key='semantics'");con.commit();con.close()
        before=self.db.read_bytes()
        self.assert_code('E_STORE_SEMANTICS',lambda:self.run_program(src,{'x':'a'},effects))
        self.assert_code('E_STORE_SEMANTICS',lambda:GeneralStore(self.db))
        self.assert_code('E_STORE_SEMANTICS',lambda:inspect_general(self.db,'run'))
        self.assertEqual(self.db.read_bytes(),before,'a refused open must not write')
        legacy=self.root/'legacy.sqlite';shutil.copyfile(FIXTURES/'stores'/'seed-5e709ec-remembrance-paused.sqlite',legacy)
        self.assertEqual('migrated',migrate(legacy,'meta-1')['status'])
        con=sqlite3.connect(legacy);con.execute("UPDATE store_meta SET value='primordial-general-2' WHERE key='format'");con.commit();con.close()
        before=legacy.read_bytes()
        self.assert_code('E_STORE_SEMANTICS',lambda:Store(legacy))
        self.assert_code('E_STORE_SEMANTICS',lambda:legacy_execute((LANGUAGE/'examples'/'remembrance.prm').read_text(),legacy,'remembrance',{'store.read','store.write','model.call','outbox.write'}))
        self.assertEqual(legacy.read_bytes(),before)
        con=sqlite3.connect(legacy)
        try:
            self.assert_code('E_STORE_SEMANTICS',lambda:check_declared_meta(con,LEGACY_FORMAT,LEGACY_SEMANTICS))
            con.execute("DELETE FROM store_meta WHERE key='format'");con.commit()
            self.assertIsNone(check_declared_meta(con,LEGACY_FORMAT,LEGACY_SEMANTICS),'no row means no declaration')
        finally:con.close()

    def test_recursive_dynamic_addresses_replay_once(self):
        src='''module main;
        task emit(n: I64) -> I64 effects [store.write,outbox.write,store.read] {
          return if n == 0 { return 0; } else { let a=remember("event"); let r=publish(a); return emit(n - 1) + 1; };
        }
        task main(n: I64) -> I64 effects [store.write,outbox.write,store.read] { return emit(n); }'''
        effects=['store.write','outbox.write','store.read']
        self.assertEqual(self.run_program(src,{'n':4},effects)['result'],4)
        self.assertEqual(self.run_program(src,{'n':4},effects)['result'],4)
        state=inspect_general(self.db,'run')
        self.assertEqual(len(state['outbox']),4)
        self.assertEqual(len({x['address'] for x in state['outbox']}),4)

    def test_branch_and_checkpoint_replay(self):
        src='''module main; task main(flag: Bool) -> Text effects [store.write,store.read] {
        let a=if flag { return remember("yes"); } else { return remember("no"); };
        let c=checkpoint(); return artifact_text(a); }'''
        self.assertEqual(self.run_program(src,{'flag':False},['store.write','store.read'])['status'],'paused')
        self.assertEqual(self.run_program(src,{'flag':False},['store.write','store.read'])['result'],'no')
        self.assert_code('E_RUN_MISMATCH',lambda:self.run_program(src,{'flag':True},['store.write','store.read']))

    def test_corrupt_ancestor_rejected_even_text_receipt(self):
        src='module main; task main() -> Text effects [store.write,store.read] { let a=remember("source"); return artifact_text(a); }'
        self.run_program(src,effects=['store.write','store.read'])
        con=sqlite3.connect(self.db);con.execute("update artifacts set body='{}'");con.commit();con.close()
        self.assert_code('E_INTEGRITY',lambda:self.run_program(src,effects=['store.write','store.read']))

    def test_pending_effect_blocks_retry_and_reconciliation_binds(self):
        src='module main; task main() -> Text effects [store.write,store.read,model.call] { let a=remember("hello"); let b=derive(a); return artifact_text(b); }'
        effects=['store.write','store.read','model.call'];adapter=Counting()
        def fault(phase,address):
            if phase=='after_response': raise RuntimeError('simulated receipt loss')
        self.assert_code('E_EFFECT_UNCERTAIN',lambda:self.run_program(src,effects=effects,adapter=adapter,fault=fault))
        self.assertEqual(adapter.calls,1)
        state=inspect_general(self.db,'run');self.assertEqual(len(state['uncertain']),1)
        intent=json.loads(state['intents'][0]['identity']);address=intent['address']
        receipt={'receipt_id':'test-receipt-1','intent':intent,'text':'HELLO','evidence':{'fixture_observed':True}}
        self.assert_code('E_RECONCILE_UNSUPPORTED',lambda:reconcile(self.db,'run',address,receipt))
        bad=json.loads(json.dumps(receipt));bad['intent']['adapter']='forged'
        self.assert_code('E_RECEIPT_IDENTITY',lambda:reconcile(self.db,'run',address,bad,verify_receipt=lambda _:True))
        self.assert_code('E_RECEIPT_UNVERIFIED',lambda:reconcile(self.db,'run',address,receipt,verify_receipt=lambda _:False))
        reconcile(self.db,'run',address,receipt,verify_receipt=lambda x:ReceiptAuthority('provider-receipt','independent test fixture') if x['evidence']=={'fixture_observed':True} else None)
        self.assert_code('E_RECEIPT_REUSE',lambda:reconcile(self.db,'run',address,receipt,verify_receipt=lambda _:True))
        self.assertEqual(self.run_program(src,effects=effects,adapter=adapter)['result'],'HELLO')
        self.assertEqual(len(inspect_general(self.db,'run')['intents']),1)

    def test_uncertain_model_call_is_retried_on_the_next_run(self):
        # Retry at restart (owner, 2026-11-04): the intent without a receipt is re-issued once per run.
        src='module main; task main() -> Text effects [store.write,store.read,model.call] { let a=remember("hello"); let b=derive(a); return artifact_text(b); }'
        effects=['store.write','store.read','model.call'];adapter=Counting()
        def fault(phase,address):
            if phase=='after_response': raise RuntimeError('simulated receipt loss')
        self.assert_code('E_EFFECT_UNCERTAIN',lambda:self.run_program(src,effects=effects,adapter=adapter,fault=fault))
        self.assertEqual(adapter.calls,1)
        result=self.run_program(src,effects=effects,adapter=adapter)
        self.assertEqual(result['status'],'complete');self.assertEqual(result['result'],'HELLO');self.assertEqual(adapter.calls,2)
        state=inspect_general(self.db,'run')
        self.assertEqual(len(state['intents']),1);self.assertEqual(len(state['retries']),1);self.assertEqual(json.loads(state['retries'][0]['identity'])['attempt'],2)
        self.assertEqual(len(state['uncertain']),0);self.assertEqual(len(state['provider_receipts']),1)
        self.assertEqual(self.run_program(src,effects=effects,adapter=adapter)['result'],'HELLO');self.assertEqual(adapter.calls,2)

    def test_retry_counts_against_the_call_budget(self):
        from primordial.concurrency import Budget
        src='module main; task main() -> Text effects [store.write,store.read,model.call] { let a=remember("hello"); let b=derive(a); return artifact_text(b); }'
        effects=['store.write','store.read','model.call'];adapter=Counting()
        def fault(phase,address):
            if phase=='after_response': raise RuntimeError('simulated receipt loss')
        self.assert_code('E_EFFECT_UNCERTAIN',lambda:self.run_program(src,effects=effects,adapter=adapter,fault=fault,budget=Budget(calls=1)))
        self.assertEqual(adapter.calls,1)
        self.assert_code('E_BUDGET',lambda:self.run_program(src,effects=effects,adapter=adapter,budget=Budget(calls=1)))
        self.assertEqual(adapter.calls,1)
        self.assertEqual(self.run_program(src,effects=effects,adapter=adapter,budget=Budget(calls=2))['result'],'HELLO')
        self.assertEqual(adapter.calls,2)
        self.assertEqual(len(inspect_general(self.db,'run')['retries']),1)

    def test_one_provider_fault_is_reissued_in_process_within_a_budget_of_two(self):
        # The case VAL-E-LIVE r3 attempt 1 caught: the marker that reserves the re-issue must not
        # count against the budget before the budget is checked.
        src='module main; task main() -> Text effects [store.write,store.read,model.call] { let a=remember("hello"); let b=derive(a); return artifact_text(b); }'
        effects=['store.write','store.read','model.call']
        class Flaky(Counting):
            def derive(self,text,**kw):
                self.calls+=1
                if self.calls==1: raise Diagnostic('E_PROVIDER_EXIT','Provider exited with code 1')
                return ProviderResult(text.upper(),{'fixture':True})
        adapter=Flaky()
        from primordial.concurrency import Budget
        result=self.run_program(src,effects=effects,adapter=adapter,budget=Budget(calls=2))
        self.assertEqual(result['status'],'complete');self.assertEqual(result['result'],'HELLO');self.assertEqual(adapter.calls,2)
        state=inspect_general(self.db,'run')
        self.assertEqual([json.loads(r['identity'])['kind'] for r in state['retries']],['provider-fault'])
        self.assertEqual(state['uncertain'],[])
        # Two faults under a budget of two: the second fault's marker is refused by the budget, and
        # that refusal is E_BUDGET on both engines (review 2, F1), with the intent left uncertain.
        class Dead(Counting):
            def derive(self,text,**kw):
                self.calls+=1;raise Diagnostic('E_PROVIDER_EXIT','Provider exited with code 1')
        self.db=self.root/'dead.sqlite';dead=Dead()
        self.assert_code('E_BUDGET',lambda:self.run_program(src,effects=effects,adapter=dead,budget=Budget(calls=2)))
        self.assertEqual(dead.calls,2);self.assertEqual(len(inspect_general(self.db,'run')['uncertain']),1)

    def test_provider_fault_bound_zero_ends_uncertain_at_once(self):
        # B2 step 2: the bound is a host budget; zero means no in-process re-issue.
        src='module main; task main() -> Text effects [store.write,store.read,model.call] { let a=remember("hello"); let b=derive(a); return artifact_text(b); }'
        effects=['store.write','store.read','model.call']
        class Flaky(Counting):
            def derive(self,text,**kw):
                self.calls+=1
                if self.calls==1: raise Diagnostic('E_PROVIDER_EXIT','Provider exited with code 1')
                return ProviderResult(text.upper(),{'fixture':True})
        from primordial.concurrency import Budget
        adapter=Flaky()
        self.assert_code('E_EFFECT_UNCERTAIN',lambda:self.run_program(src,effects=effects,adapter=adapter,budget=Budget(calls=5,provider_faults=0)))
        self.assertEqual(adapter.calls,1);self.assertEqual(inspect_general(self.db,'run')['retries'],[])
        self.assert_code('E_BUDGET',lambda:Budget(provider_faults=-1))

    def test_provider_fault_matrix_stays_uncertain(self):
        cases=[('hang','import time;time.sleep(2)'),('exit','raise SystemExit(3)'),
               ('bad','print("not-json")'),('large','print("x"*10000)'),('truncated','print(\'{"result":\')')]
        src='module main; task main() -> Artifact<Text> effects [store.write,store.read,model.call] { let a=remember("test"); return derive(a); }'
        for label,code in cases:
            with self.subTest(label=label):
                db=self.root/(label+'.sqlite')
                adapter=LocalCLIProvider([sys.executable,'-c',code],identity='fixture-'+label,timeout=.15,max_output=1024)
                caps=Capabilities.unrestricted_names(['store.write','store.read','model.call'])
                self.assert_code('E_EFFECT_UNCERTAIN',lambda:execute_general(program(src),{},db,'run',caps,adapter=adapter))
                self.assertEqual(len(inspect_general(db,'run')['uncertain']),1)
                self.assert_code('E_EFFECT_UNCERTAIN',lambda:execute_general(program(src),{},db,'run',caps,adapter=adapter))

    def test_provider_success_env_and_isolation(self):
        code='import os,json,sys; data=sys.stdin.read();print(json.dumps({"result":data+":"+str("ANTHROPIC_API_KEY" in os.environ)+":"+str(len(os.listdir(".")))}))'  # paid-api-gate:doc-ref
        script = "from primordial.providers import LocalCLIProvider;import sys;print(LocalCLIProvider([sys.executable,'-c',"+repr(code)+"],identity='fixture').derive('hello').text)"
        env={'PATH':os.environ['PATH'],'PYTHONPATH':str(LANGUAGE),'ANTHROPIC_API_KEY':'synthetic-forbidden-fixture'}  # paid-api-gate:doc-ref
        result=subprocess.run([sys.executable,'-c',script],env=env,text=True,capture_output=True,check=True)
        self.assertEqual(result.stdout.strip(),'hello:False:0')

    def test_scoped_files_and_symlink_escape(self):
        allowed=self.root/'allowed';allowed.mkdir();(allowed/'data').write_text('good')
        outside=self.root/'outside';outside.write_text('secret-fixture')
        (allowed/'link').symlink_to(outside)
        src='module main; task main() -> Outcome<Text> effects [file.read] { return read_text("doc"); }'
        caps=Capabilities({'file.read':{'doc'}},{'doc':'data'},allowed)
        self.assertEqual(self.run_program(src,caps=caps)['result']['values'],['good'])
        caps2=Capabilities({'file.read':{'doc'}},{'doc':'link'},allowed)
        self.assert_code('E_SCOPE',lambda:self.run_program(src,caps=caps2,run_id='escape'))
        traversal=Capabilities({'file.read':{'doc'}},{'doc':'../outside'},allowed)
        self.assert_code('E_SCOPE',lambda:self.run_program(src,caps=traversal,run_id='traverse'))
        self.assert_code('E_PERMISSION',lambda:self.run_program(src,caps=Capabilities(),run_id='denied'))

    def test_state_versions_and_scope(self):
        src='module main; task main(x: Text, version: I64) -> I64 effects [state.write] { return state_put("count",x,version); }'
        caps=Capabilities({'state.write':{'count'}})
        self.assertEqual(self.run_program(src,{'x':'one','version':0},caps=caps)['result'],1)
        self.assert_code('E_VERSION_CONFLICT',lambda:self.run_program(src,{'x':'two','version':0},caps=caps,run_id='two'))
        self.assertEqual(self.run_program(src,{'x':'two','version':1},caps=caps,run_id='three')['result'],2)

    def test_children_overlap_and_consumption(self):
        class Overlap(Counting):
            def __init__(self): super().__init__(); self.barrier=threading.Barrier(2)
            def derive(self,text,**kw):
                self.barrier.wait(timeout=2)
                return super().derive(text,**kw)
        src='''module main; task main() -> I64 effects [store.read,store.write,model.call,task.spawn,task.join] {
          let a=remember("a"); let b=remember("b"); let x=spawn_derive(a); let y=spawn_derive(b);
          let rx=await_derive(x); let ry=await_derive(y); return 2;
        }'''
        effects=['store.read','store.write','model.call','task.spawn','task.join'];adapter=Overlap()
        self.assertEqual(self.run_program(src,effects=effects,adapter=adapter)['result'],2)
        self.assertEqual(adapter.calls,2)
        self.assertEqual(self.run_program(src,effects=effects,adapter=adapter)['result'],2)
        self.assertEqual(adapter.calls,2)
        repeated=src.replace('let ry=await_derive(y)','let ry=await_derive(x)')
        self.assert_code('E_CHILD_CONSUMED',lambda:self.run_program(repeated,effects=effects,adapter=Counting(),run_id='bad'))

    def test_child_cancel_reaps_process_and_does_not_retry(self):
        pidfile=self.root/'pid'
        code='import os,time;open('+repr(str(pidfile))+',"w").write(str(os.getpid()));time.sleep(30)'
        adapter=LocalCLIProvider([sys.executable,'-c',code],identity='sleep-fixture',timeout=5)
        src='''module main; task main() -> Unit effects [store.read,store.write,model.call,task.spawn,task.cancel] {
          let a=remember("a"); let x=spawn_derive(a); return cancel_child(x);
        }'''
        effects=['store.read','store.write','model.call','task.spawn','task.cancel']
        def wait_started(phase,address):
            if phase == 'after_spawn':
                deadline=time.monotonic()+2
                while not pidfile.exists() and time.monotonic()<deadline: time.sleep(.01)
                self.assertTrue(pidfile.exists(), 'fixture process actually started')
        self.assertEqual(self.run_program(src,effects=effects,adapter=adapter,fault=wait_started)['status'],'complete')
        if pidfile.exists():
            with self.assertRaises(ProcessLookupError): os.kill(int(pidfile.read_text()),0)
        self.assertEqual(self.run_program(src,effects=effects,adapter=adapter)['status'],'complete')

    def test_parent_failure_joins_child_and_narrowing_denies(self):
        src='''module main; task main() -> I64 effects [store.read,store.write,model.call,task.spawn] {
        let a=remember("a");let x=spawn_derive(a);return 1 / 0; }'''
        effects=['store.read','store.write','model.call','task.spawn']
        self.assert_code('E_DIV_ZERO',lambda:self.run_program(src,effects=effects,adapter=Counting()))
        parent=Capabilities({'model.call':{'named'}})
        self.assert_code('E_DELEGATION',lambda:parent.delegate({'model.call':{'*'}}))
        good='''module main; task main() -> Outcome<Artifact<Text>> effects [store.read,store.write,model.call,task.spawn,task.join] {
        let a=remember("a");let x=spawn_derive(a);return await_derive(x); }'''
        adapter=Counting()
        result=self.run_program(good,effects=effects+['task.join'],adapter=adapter,child_grants={'store.read':{'*'},'store.write':{'*'}},run_id='narrow')
        self.assertEqual(result['result']['tag'],'Err');self.assertEqual(adapter.calls,0)

    def test_call_budget_survives_resume(self):
        src='''module main; task main() -> Artifact<Text> effects [store.read,store.write,model.call] {
        let a=remember("a");let x=derive(a);let c=checkpoint();return derive(x); }'''
        effects=['store.read','store.write','model.call'];adapter=Counting()
        self.assertEqual(self.run_program(src,effects=effects,adapter=adapter,budget=Budget(calls=1))['status'],'paused')
        self.assert_code('E_BUDGET',lambda:self.run_program(src,effects=effects,adapter=adapter,budget=Budget(calls=1)))
        self.assertEqual(adapter.calls,1)

    def test_mailbox_restart_duplicate_conflict_backpressure_and_provenance(self):
        send='''module main; task main(text: Text, mid: Text, version: I64) -> I64 effects [store.write,store.read,mailbox.send] {
        let a=remember(text);return mailbox_send("jobs",mid,a,version); }'''
        recv='module main; task main(version: I64) -> Outcome<Artifact<Text>> effects [store.read,mailbox.receive] { return mailbox_receive("jobs",version); }'
        caps=Capabilities({x:{'*'} for x in ['store.write','store.read','mailbox.send','mailbox.receive']},mailboxes={'jobs':1})
        self.assertEqual(self.run_program(send,{'text':'a','mid':'m','version':0},caps=caps,run_id='a')['result'],0)
        self.assertEqual(self.run_program(send,{'text':'a','mid':'m','version':0},caps=caps,run_id='dup')['result'],0)
        self.assert_code('E_MESSAGE_CONFLICT',lambda:self.run_program(send,{'text':'b','mid':'m','version':1},caps=caps,run_id='conflict'))
        self.assert_code('E_BACKPRESSURE',lambda:self.run_program(send,{'text':'b','mid':'m2','version':1},caps=caps,run_id='full'))
        self.assert_code('E_VERSION_CONFLICT',lambda:self.run_program(recv,{'version':0},caps=caps,run_id='old'))
        got=self.run_program(recv,{'version':1},caps=caps,run_id='recv')['result']
        self.assertEqual(got['tag'],'Ok')
        self.assertEqual(self.run_program(recv,{'version':2},caps=caps,run_id='empty')['result']['tag'],'Err')
        con=sqlite3.connect(self.db);con.execute("update artifacts set body='{}'");con.commit();con.close()
        self.assert_code('E_INTEGRITY',lambda:self.run_program(recv,{'version':1},caps=caps,run_id='recv'))

    def test_operator_attestation_is_distinct_from_provider_verification(self):
        from primordial.runtime import digest
        src='module main; task main() -> Artifact<Text> effects [store.write,store.read,model.call] { let a=remember("hello"); return derive(a); }'
        effects=['store.write','store.read','model.call']; adapter=Counting()
        def fault(phase,address):
            if phase=='after_response':raise RuntimeError('lost receipt')
        self.assert_code('E_EFFECT_UNCERTAIN',lambda:self.run_program(src,effects=effects,adapter=adapter,fault=fault))
        state=inspect_general(self.db,'run');intent=json.loads(state['intents'][0]['identity']);address=intent['address']
        receipt={'receipt_id':'attested-1','intent':intent,'text':'HELLO','evidence':{'arbitrary':'json'}}
        self.assert_code('E_ATTESTATION',lambda:reconcile(self.db,'run',address,receipt,verify_receipt=verify_operator_attestation))
        receipt_path=self.root/'receipt.json';receipt_path.write_text(json.dumps(receipt))
        command=[sys.executable,'-m','primordial','reconcile','--store',str(self.db),'--run-id','run','--address',address,'--receipt',str(receipt_path),'--attest','--json']
        result=subprocess.run(command,env={'PATH':os.environ['PATH'],'PYTHONPATH':str(LANGUAGE)},text=True,capture_output=True)
        self.assertEqual(result.returncode,1,result.stdout+result.stderr)
        self.assertEqual(json.loads(result.stdout)['diagnostic']['code'],'E_ATTESTATION')
        self.assertEqual(inspect_general(self.db,'run')['uncertain'],[address])
        receipt['evidence']={'kind':'operator-observation','authority':'test operator','statement':'Observed exact HELLO result in test fixture','observed_output_sha256':digest('HELLO')}
        result=reconcile(self.db,'run',address,receipt,verify_receipt=verify_operator_attestation)
        self.assertEqual(result['status'],'attested');self.assertFalse(result['provider_verified'])
        state=inspect_general(self.db,'run')
        self.assertEqual(state['uncertain'],[])
        self.assertEqual(state['provider_uncertain'],[address])
        self.assertEqual(len(state['intents']),1)
        self.assertEqual(self.run_program(src,effects=effects,adapter=adapter)['status'],'complete')

    def test_true_process_crashes_preserve_intent_and_local_atomicity(self):
        source='module main; task main() -> Receipt effects [store.write,store.read,outbox.write] { let a=remember("x");return publish(a); }'
        offset=source.index('publish(')
        for phase in ['before_commit','after_commit']:
            db=self.root/(phase+'.sqlite')
            script='''from primordial.general import check_source
from primordial.general_runtime import *
from primordial.capabilities import Capabilities
import os
src=SOURCE
p=check_source(src,intrinsics=runtime_intrinsics())
def fault(phase,address):
    if phase==PHASE and SITE in address: os._exit(43)
execute_general(p,{},DB,'run',Capabilities.unrestricted_names(['store.write','store.read','outbox.write']),fault=fault)
'''.replace('SOURCE',repr(source)).replace('PHASE',repr(phase)).replace('SITE',repr('main:'+str(offset)+':')).replace('DB',repr(str(db)))
            result=subprocess.run([sys.executable,'-c',script],env={'PATH':os.environ['PATH'],'PYTHONPATH':str(LANGUAGE)},capture_output=True)
            self.assertEqual(result.returncode,43,result.stderr)
            caps=Capabilities.unrestricted_names(['store.write','store.read','outbox.write'])
            self.assertEqual(execute_general(program(source),{},db,'run',caps)['status'],'complete')
            self.assertEqual(len(inspect_general(db,'run')['outbox']),1)
        source='module main; task main() -> Artifact<Text> effects [store.write,store.read,model.call] { let a=remember("x");return derive(a); }'
        for phase in ['after_intent','after_response']:
            db=self.root/(phase+'.sqlite')
            marker=self.root/(phase+'.called')
            script='''from primordial.general import check_source
from primordial.general_runtime import *
from primordial.capabilities import Capabilities
from primordial.providers import OfflineProvider,ProviderResult
from pathlib import Path
import os
class Adapter(OfflineProvider):
    identity='crash-fixture'
    def derive(self,text,**kw):
        Path(MARKER).write_text('called')
        return ProviderResult(text)
def fault(phase,address):
    if phase==PHASE:os._exit(44)
execute_general(check_source(SOURCE,intrinsics=runtime_intrinsics()),{},DB,'run',Capabilities.unrestricted_names(['store.write','store.read','model.call']),adapter=Adapter(),fault=fault)
'''.replace('SOURCE',repr(source)).replace('PHASE',repr(phase)).replace('DB',repr(str(db))).replace('MARKER',repr(str(marker)))
            result=subprocess.run([sys.executable,'-c',script],env={'PATH':os.environ['PATH'],'PYTHONPATH':str(LANGUAGE)},capture_output=True)
            self.assertEqual(result.returncode,44,result.stderr)
            self.assertEqual(marker.exists(),phase=='after_response')
            adapter=Counting();adapter.identity='crash-fixture'
            caps=Capabilities.unrestricted_names(['store.write','store.read','model.call'])
            # Retry at restart (2026-11-04): the intent without a receipt is re-issued once.
            self.assertEqual(execute_general(program(source),{},db,'run',caps,adapter=adapter)['status'],'complete')
            self.assertEqual(adapter.calls,1)
            state=inspect_general(db,'run')
            self.assertEqual(len(state['uncertain']),0);self.assertEqual(len(state['retries']),1)

    def test_deadline_and_parent_failure_reap_started_child(self):
        effects=['store.read','store.write','model.call','task.spawn','task.join']
        for mode in ('deadline','failure'):
            pidfile=self.root/(mode+'.pid')
            code='import os,time;open('+repr(str(pidfile))+',"w").write(str(os.getpid()));time.sleep(30)'
            adapter=LocalCLIProvider([sys.executable,'-c',code],identity='sleep-'+mode,timeout=5)
            result_expr='await_derive(x)' if mode=='deadline' else '1 / 0'
            result_type='Outcome<Artifact<Text>>' if mode=='deadline' else 'I64'
            src='module main; task main() -> '+result_type+' effects [store.read,store.write,model.call,task.spawn,task.join] { let a=remember("a");let x=spawn_derive(a);return '+result_expr+'; }'
            def started(phase,address):
                if phase=='after_spawn':
                    deadline=time.monotonic()+1
                    while not pidfile.exists() and time.monotonic()<deadline:time.sleep(.005)
                    self.assertTrue(pidfile.exists())
            try:
                self.run_program(src,effects=effects,adapter=adapter,run_id=mode,fault=started,budget=Budget(seconds=.2 if mode=='deadline' else 2))
            except Diagnostic as exc:
                self.assertIn(exc.code,{'E_DIV_ZERO','E_DEADLINE'})
            self.assertTrue(pidfile.exists())
            with self.assertRaises(ProcessLookupError):os.kill(int(pidfile.read_text()),0)
            self.assertEqual(len(inspect_general(self.db,mode)['uncertain']),1)

    def test_mailbox_competing_processes_and_order(self):
        send='module main; task main(text: Text,mid: Text,version: I64) -> I64 effects [store.write,store.read,mailbox.send] { let a=remember(text);return mailbox_send("jobs",mid,a,version); }'
        recv='module main; task main(version: I64) -> Outcome<Artifact<Text>> effects [store.read,mailbox.receive] { return mailbox_receive("jobs",version); }'
        caps=Capabilities({x:{'*'} for x in ['store.write','store.read','mailbox.send','mailbox.receive']},mailboxes={'jobs':2})
        self.run_program(send,{'text':'first','mid':'a','version':0},caps=caps,run_id='send-a')
        self.run_program(send,{'text':'second','mid':'b','version':1},caps=caps,run_id='send-b')
        script='''from primordial.general import check_source
from primordial.general_runtime import *
from primordial.capabilities import Capabilities
import sys,json
caps=Capabilities({'store.read':{'*'},'mailbox.receive':{'*'}},mailboxes={'jobs':2})
try:
 result=execute_general(check_source(SOURCE,intrinsics=runtime_intrinsics()),{'version':2},DB,sys.argv[1],caps)
 print(json.dumps(result))
except Diagnostic as exc:print(json.dumps({'code':exc.code}))
'''.replace('SOURCE',repr(recv)).replace('DB',repr(str(self.db)))
        env={'PATH':os.environ['PATH'],'PYTHONPATH':str(LANGUAGE)}
        processes=[subprocess.Popen([sys.executable,'-c',script,'consumer-'+str(i)],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for i in range(2)]
        results=[]
        for process in processes:
            stdout,stderr=process.communicate(timeout=5);self.assertEqual(process.returncode,0,stderr);results.append(json.loads(stdout))
        self.assertEqual(sum(x.get('code')=='E_VERSION_CONFLICT' for x in results),1)
        good=next(x for x in results if x.get('status')=='complete')
        store=GeneralStore(self.db)
        self.assertEqual(store.load(good['result']['values'][0]['id'])['text'],'first');store.close()
        second=self.run_program(recv,{'version':3},caps=caps,run_id='last')['result']
        store=GeneralStore(self.db);self.assertEqual(store.load(second['values'][0]['id'])['text'],'second');store.close()

    def test_provider_configuration_and_nonfinite_limits(self):
        configured=LocalCLIProvider.codex(sys.executable)
        for flag in ['exec','--skip-git-repo-check','--sandbox','read-only','--ephemeral','--json']:
            self.assertIn(flag,configured.argv)
        self.assertNotIn('--dangerously-bypass-approvals-and-sandbox',configured.argv)
        self.assertNotIn('--dangerously-skip-permissions',configured.argv)
        self.assertFalse(configured.supports_reconciliation)
        self.assert_code('E_RECONCILE_UNSUPPORTED',lambda:configured.reconcile({}))
        self.assert_code('E_BUDGET',lambda:Budget(seconds=float('nan')))
        self.assert_code('E_BUDGET',lambda:Budget(seconds=float('inf')))
        self.assert_code('E_PROVIDER_CONFIG',lambda:run_bounded([sys.executable],b'',cwd=self.root,timeout=float('inf')))


    def test_real_cli_scoped_children_and_mailbox_replay(self):
        src='''module main;
        task main(input: Text) -> Text effects [store.write,store.read,model.call,task.spawn,task.join,mailbox.read,mailbox.send,mailbox.receive] {
          let a=remember(input);let child=spawn_derive(a);let result=await_derive(child);
          let derived=match result { Ok(x) => x, Err(reason) => remember(reason) };
          let before=mailbox_version("jobs");let sent=mailbox_send("jobs","work-1",derived,before);
          let after=mailbox_version("jobs");let received=mailbox_receive("jobs",after);
          return match received { Ok(x) => artifact_text(x), Err(reason) => reason };
        }'''
        source=self.root/'main.prm';source.write_text(src)
        effects=['store.write','store.read','model.call','task.spawn','task.join','mailbox.read','mailbox.send','mailbox.receive']
        config=self.root/'capabilities.json';config.write_text(json.dumps({'grants':{x:['jobs'] if x.startswith('mailbox.') else ['default'] for x in effects},'mailboxes':{'jobs':1}}))
        env={'PATH':os.environ['PATH'],'PYTHONPATH':str(LANGUAGE)}
        args=[sys.executable,'-m','primordial','run',str(source),'--inputs','{"input":"observed"}','--store',str(self.db),'--run-id','cli','--capabilities',str(config),'--max-calls','1','--json']
        # Minting the identity needs a verified lock (owner decision 2026-10-27); the resume below runs without one.
        lock=subprocess.run([sys.executable,'-m','primordial','lock',str(source),'--json'],env=env,text=True,capture_output=True)
        self.assertEqual(json.loads(lock.stdout)['status'],'created',lock.stdout+lock.stderr)
        for extra in (['--lock',str(self.root/'primordial.lock')],[]):
            result=subprocess.run(args+extra,env=env,text=True,capture_output=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertEqual(json.loads(result.stdout)['result'],'observed')
        inspection=subprocess.run([sys.executable,'-m','primordial','runtime-inspect','--store',str(self.db),'--run-id','cli','--json'],env=env,text=True,capture_output=True)
        self.assertEqual(inspection.returncode,0,inspection.stdout+inspection.stderr)
        self.assertEqual(len(json.loads(inspection.stdout)['intents']),1)
        # A grant revoked on resume cannot be recovered from the old event receipt.
        config.write_text(json.dumps({'grants':{x:['default'] for x in effects if not x.startswith('mailbox.')},'mailboxes':{'jobs':1}}))
        denied=subprocess.run(args,env=env,text=True,capture_output=True)
        self.assertEqual(denied.returncode,1)
        self.assertEqual(json.loads(denied.stdout)['diagnostic']['code'],'E_PERMISSION')


    def test_child_authority_rechecked_on_saved_success_and_failed_terminal_replay(self):
        src='''module main; task main() -> Outcome<Artifact<Text>> effects [store.read,store.write,model.call,task.spawn,task.join] {
        let a=remember("evidence");let child=spawn_derive(a);return await_derive(child); }'''
        effects=['store.read','store.write','model.call','task.spawn','task.join']
        adapter=Counting()
        full=self.run_program(src,effects=effects,adapter=adapter,run_id='full')
        self.assertEqual(full['result']['tag'],'Ok');self.assertEqual(adapter.calls,1)
        for revoked in ['model.call','store.read','store.write']:
            narrowed={effect:{'default'} for effect in ['model.call','store.read','store.write'] if effect!=revoked}
            before=self.db.read_bytes()
            self.assert_code('E_PERMISSION',lambda:self.run_program(src,effects=effects,adapter=adapter,run_id='full',child_grants=narrowed))
            self.assertEqual(adapter.calls,1)
            self.assertEqual(self.db.read_bytes(),before)
        narrow={'store.read':{'default'},'store.write':{'default'}}
        result=self.run_program(src,effects=effects,adapter=adapter,run_id='denied',child_grants=narrow)
        self.assertEqual(result['result']['values'],['E_PERMISSION'])
        self.assertEqual(len(inspect_general(self.db,'denied')['intents']),0)
        # A previously denied terminal child may not become a new action on replay.
        replay=self.run_program(src,effects=effects,adapter=adapter,run_id='denied')
        self.assertEqual(replay['result'],result['result']);self.assertEqual(adapter.calls,1)
        self.assertEqual(len(inspect_general(self.db,'denied')['intents']),0)
        # A second await of one handle remains invalid, including on replay.
        repeated=src.replace('return await_derive(child);','let first=await_derive(child);return await_derive(child);')
        self.assert_code('E_CHILD_CONSUMED',lambda:self.run_program(repeated,effects=effects,adapter=adapter,run_id='repeat'))
        self.assert_code('E_CHILD_CONSUMED',lambda:self.run_program(repeated,effects=effects,adapter=adapter,run_id='repeat'))

    def test_pending_failed_and_cancelled_children_do_not_relaunch_on_revocation(self):
        src='''module main; task main() -> Outcome<Artifact<Text>> effects [store.read,store.write,model.call,task.spawn,task.join] {
        let a=remember("evidence");let child=spawn_derive(a);return await_derive(child); }'''
        effects=['store.read','store.write','model.call','task.spawn','task.join']
        narrow={'store.read':{'default'},'store.write':{'default'}}
        script='''from primordial.general import check_source
from primordial.general_runtime import *
from primordial.capabilities import Capabilities
import os
def fault(phase,address):
    if phase=='after_intent':os._exit(45)
execute_general(check_source(SOURCE,intrinsics=runtime_intrinsics()),{},DB,'pending',Capabilities.unrestricted_names(EFFECTS),fault=fault)
'''.replace('SOURCE',repr(src)).replace('DB',repr(str(self.db))).replace('EFFECTS',repr(effects))
        process=subprocess.run([sys.executable,'-c',script],env={'PATH':os.environ['PATH'],'PYTHONPATH':str(LANGUAGE)},capture_output=True)
        self.assertEqual(process.returncode,45,process.stderr)
        adapter=Counting();adapter.identity='extractive-stub-v1'
        result=self.run_program(src,effects=effects,adapter=adapter,run_id='pending',child_grants=narrow)
        self.assertEqual(result['result']['values'],['E_PERMISSION']);self.assertEqual(adapter.calls,0)
        self.assertEqual(len(inspect_general(self.db,'pending')['provider_uncertain']),1)
        # A recorded uncertain failure is also terminal; expanded grants do not retry it.
        failing=Counting()
        def fail_response(phase,address):
            if phase=='after_response':raise RuntimeError('lost fixture response')
        failed=self.run_program(src,effects=effects,adapter=failing,run_id='failed',fault=fail_response)
        self.assertEqual(failed['result']['values'],['E_EFFECT_UNCERTAIN'])
        self.assertEqual(failing.calls,1)
        replay=self.run_program(src,effects=effects,adapter=failing,run_id='failed',child_grants=narrow)
        self.assertEqual(replay['result'],failed['result']);self.assertEqual(failing.calls,1)
        self.assertEqual(len(inspect_general(self.db,'failed')['provider_uncertain']),1)
        cancelled=src.replace('Outcome<Artifact<Text>>','Unit').replace('task.join','task.cancel').replace('return await_derive(child);','return cancel_child(child);')
        cancel_effects=['store.read','store.write','model.call','task.spawn','task.cancel']
        self.run_program(cancelled,effects=cancel_effects,adapter=failing,run_id='cancelled')
        calls=failing.calls
        self.assertEqual(self.run_program(cancelled,effects=cancel_effects,adapter=failing,run_id='cancelled',child_grants=narrow)['status'],'complete')
        self.assertEqual(failing.calls,calls)

    def test_independent_processes_atomically_reserve_calls_and_commit_output(self):
        source='''module main; task main() -> I64 effects [store.read,store.write,model.call,task.spawn,task.join] {
        let a=remember("evidence");let x=spawn_derive(a);let y=spawn_derive(a);
        let rx=await_derive(x);let ry=await_derive(y);return 2; }'''
        for calls,output_limit in [(1,1024),(2,8)]:
            with self.subTest(calls=calls,output_limit=output_limit):
                root=self.root/('process-budget-'+str(calls));root.mkdir();db=root/'store.sqlite'
                script='''from primordial.general import check_source
from primordial.general_runtime import *
from primordial.capabilities import Capabilities
from primordial.providers import OfflineProvider,ProviderResult
from primordial.concurrency import Budget
from pathlib import Path
import sys,time,os,json
root=Path(ROOT);label=sys.argv[1]
def wait(name):
    deadline=time.monotonic()+5
    while not (root/name).exists():
        if time.monotonic()>deadline:raise RuntimeError('fixture barrier timeout '+name)
        time.sleep(.005)
class Adapter(OfflineProvider):
    identity='independent-process-fixture-v1'
    def derive(self,text,**kw):
        fd=os.open(root/'calls',os.O_WRONLY|os.O_CREAT|os.O_APPEND,0o600)
        os.write(fd,(label+'\\n').encode());os.close(fd)
        if label=='B':
            (root/'b_first').touch();wait('b_go')
        return ProviderResult(text)
def fault(phase,address):
    if label=='A' and phase=='after_commit' and not (root/'a_ready').exists():
        (root/'a_ready').touch();wait('a_go')
    if label=='B' and phase=='after_spawn' and not (root/'b_go').exists():
        wait('b_first');wait('b_go')
try:
    result=execute_general(check_source(SOURCE,intrinsics=runtime_intrinsics()),{},root/'store.sqlite','same',Capabilities.unrestricted_names(['store.read','store.write','model.call','task.spawn','task.join']),adapter=Adapter(),budget=Budget(calls=CALLS,output_bytes=OUTPUT,seconds=10),fault=fault)
except Diagnostic as exc:result={'diagnostic':exc.code}
print(json.dumps(result))
'''.replace('SOURCE',repr(source)).replace('ROOT',repr(str(root))).replace('CALLS',str(calls)).replace('OUTPUT',str(output_limit))
                env={'PATH':os.environ['PATH'],'PYTHONPATH':str(LANGUAGE)}
                def wait_marker(name):
                    deadline=time.monotonic()+5
                    while not (root/name).exists() and time.monotonic()<deadline:time.sleep(.005)
                    self.assertTrue((root/name).exists(),name)
                processes=[]
                try:
                    a=subprocess.Popen([sys.executable,'-c',script,'A'],env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE);processes.append(a)
                    wait_marker('a_ready')
                    b=subprocess.Popen([sys.executable,'-c',script,'B'],env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE);processes.append(b)
                    wait_marker('b_first');(root/'a_go').touch()
                    stdout,stderr=a.communicate(timeout=5);self.assertEqual(a.returncode,0,stderr)
                    (root/'b_go').touch()
                    stdout,stderr=b.communicate(timeout=5);self.assertEqual(b.returncode,0,stderr)
                    state=inspect_general(db,'same')
                    launches=(root/'calls').read_text().splitlines()
                    self.assertEqual(len(launches),calls)
                    self.assertEqual(len(state['intents']),calls)
                    store=GeneralStore(db)
                    try:
                        committed=sum(len(store.load(json.loads(e['result'])['id'])['text'].encode()) for e in state['events'] if e['op']=='derive')
                    finally:store.close()
                    self.assertLessEqual(committed,output_limit)
                    if calls==2:
                        self.assertEqual(committed,8)
                        self.assertEqual(len(state['provider_uncertain']),1)
                    # Replay cannot spend a second call/output allowance by starting a new host.
                    adapter=Counting();adapter.identity='independent-process-fixture-v1'
                    caps=Capabilities.unrestricted_names(['store.read','store.write','model.call','task.spawn','task.join'])
                    execute_general(program(source),{},db,'same',caps,adapter=adapter,budget=Budget(calls=calls,output_bytes=output_limit))
                    self.assertEqual(adapter.calls,0)
                finally:
                    (root/'a_go').touch();(root/'b_go').touch()
                    for process in processes:
                        if process.poll() is None:process.kill()
                        process.communicate(timeout=5)



if __name__ == '__main__': unittest.main()
