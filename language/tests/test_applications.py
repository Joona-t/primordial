# SPDX-License-Identifier: AGPL-3.0-or-later
"""Independent expected outcomes for actual Primordial application sources."""
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

LANGUAGE=Path(__file__).resolve().parents[1]
ROOT=LANGUAGE.parent
APPS=LANGUAGE/'apps'
sys.path.insert(0,str(LANGUAGE))
from primordial.general import load, evaluate, check_source
from primordial.general_runtime import execute_general, runtime_intrinsics, inspect_general
from primordial.capabilities import Capabilities
from primordial.frontend import Diagnostic
from primordial.lockfile import lock_from_program, write_lock


def record(name,**fields): return {'$type':name,'fields':fields}
def variant(name,tag,*values): return {'$type':name,'tag':tag,'values':list(values)}
def document(name,text): return record('indexer::Document',id=name,text=text)
def request(tag,*values): return variant('inventory::Request',tag,*values)
def caps(capacity=4):
    return Capabilities({'state.read':['warehouse'],'state.write':['warehouse'],
        'store.read':['default'],'store.write':['default'],'outbox.write':['default'],
        'mailbox.read':['jobs'],'mailbox.send':['jobs'],'mailbox.receive':['jobs']},mailboxes={'jobs':capacity})

def unwrapped(value):
    if value['tag']!='Ok': raise AssertionError(value)
    return value['values'][0]

CHILD_RUNNER=r'''
import json,os,sys,sqlite3,time
from pathlib import Path
from primordial.general import load
from primordial.general_runtime import execute_general,runtime_intrinsics
from primordial.capabilities import Capabilities
from primordial.frontend import Diagnostic
source,db,run,inputs,phase,site,barrier=sys.argv[1:]
caps=Capabilities({'state.read':['warehouse'],'state.write':['warehouse'],'store.read':['default'],'store.write':['default'],'outbox.write':['default'],'mailbox.read':['jobs'],'mailbox.send':['jobs'],'mailbox.receive':['jobs']},mailboxes={'jobs':4})
def fault(current,address):
    if phase and current==phase and site in address: os._exit(73 if phase=='after_commit' else 72)
    if barrier and current=='after_commit':
        con=sqlite3.connect(db)
        row=con.execute('select op from g_events where run=? and address=?',(run,address)).fetchone()
        count=con.execute("select count(*) from g_events where run=? and op='state_version'",(run,)).fetchone()[0]
        con.close()
        if row and row[0]=='state_version' and count==2:
            root=Path(barrier);(root/run).write_text('ready');deadline=time.monotonic()+10
            while len(list(root.glob('racer-*')))<2:
                if time.monotonic()>deadline: raise RuntimeError('barrier timeout')
                time.sleep(.01)
try:
    result=execute_general(load(source,intrinsics=runtime_intrinsics()),json.loads(inputs),db,run,caps,fault=fault,fuel=5000000)
    print(json.dumps(result))
except Diagnostic as exc:
    print(json.dumps({'code':exc.code}));sys.exit(7)
'''

class ApplicationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.db=self.root/'apps.sqlite'
        self.env=dict(os.environ,PYTHONPATH=str(LANGUAGE))
        self.programs={name:load(APPS/(name+'.prm'),intrinsics=runtime_intrinsics()) for name in ['indexer','inventory','worker']}
    def tearDown(self):self.tmp.cleanup()
    def query(self,sql,args=()):
        with closing(sqlite3.connect(self.db)) as db:return db.execute(sql,args).fetchall()
    def durable(self,app,inputs,run,entry='main',**kw):
        return execute_general(self.programs[app],inputs,self.db,run,kw.pop('capabilities',caps()),entry=entry,fuel=5000000,**kw)
    def finish(self,app,inputs,run,entry='main',**kw):
        for _ in range(4):
            result=self.durable(app,inputs,run,entry,**kw)
            if result['status']=='complete':return result['result']
        self.fail('application exceeded documented checkpoints')
    def cli(self,app,inputs,run=None,entry='main'):
        path=self.root/'input.json';path.write_text(json.dumps(inputs))
        command=[sys.executable,'-m','primordial','run',str(APPS/(app+'.prm')),'--input-file',str(path),'--entry',entry,'--fuel','5000000','--json']
        if run:
            # Owner decision 2026-10-27: minting a durable run identity through the CLI needs a verified lock, one per entry program.
            lock=self.root/(app+'.lock')
            if not lock.exists():write_lock(lock_from_program(self.programs[app],APPS/(app+'.prm')),lock)
            command+=['--store',str(self.db),'--run-id',run,'--capabilities',str(APPS/'fixtures/capabilities.json'),'--lock',str(lock)]
        out=subprocess.run(command,cwd=self.root,env=self.env,capture_output=True,text=True,timeout=30)
        self.assertTrue(out.stdout,out.stderr)
        return out.returncode,json.loads(out.stdout)
    def enqueue(self,id='job',op='sum',payload='3,-1,7',expected=0,run='send',capacity=4):
        return self.finish('worker',{'queue':'jobs','id':id,'operation':op,'payload':payload,'expected':expected},run,'enqueue',capabilities=caps(capacity))
    def child(self,app,inputs,run,phase='',operation='',barrier=''):
        site=f'{app}:{(APPS/(app+".prm")).read_text().index(operation+"(")}:' if operation else ''
        return subprocess.Popen([sys.executable,'-c',CHILD_RUNNER,str(APPS/(app+'.prm')),str(self.db),run,json.dumps(inputs),phase,site,str(barrier)],env=self.env,cwd=self.root,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    def assert_error(self,code,fn):
        with self.assertRaises(Diagnostic) as caught:fn()
        self.assertEqual(caught.exception.code,code)

    def test_index_exact_updates_postings_queries_and_restart(self):
        inputs=json.loads((APPS/'fixtures/index.json').read_text())
        code,result=self.cli('indexer',inputs);self.assertEqual(code,0)
        index=unwrapped(result['value'])['fields']
        self.assertEqual(index['documents'],[document('doc-a','green 🜂'),document('doc-c','green red')])
        self.assertEqual([x['fields'] for x in index['postings']],[{'term':'green','documents':['doc-a','doc-c']},{'term':'🜂','documents':['doc-a']},{'term':'red','documents':['doc-c']}])
        self.assertEqual([x['fields']['documents'] for x in index['queries']],[['doc-a','doc-c'],[],['doc-a'],['doc-c']])
        _,again=self.cli('indexer',inputs);self.assertEqual(result,again)
    def test_index_empty_unicode_case_and_dedup(self):
        empty=unwrapped(evaluate(self.programs['indexer'],inputs={'documents':[],'edits':[],'queries':['x','']}))['fields']
        self.assertEqual(empty['postings'],[]);self.assertEqual([q['fields']['documents'] for q in empty['queries']],[[],[]])
        inputs={'documents':[document('one','a\ta\nb\r🜂\va\fA'),document('two','🜂 a!')],'edits':[],'queries':['a','A','a!','🜂','missing']}
        index=unwrapped(evaluate(self.programs['indexer'],inputs=inputs))['fields']
        self.assertEqual([x['fields']['term'] for x in index['postings']],['a','b','🜂','A','a!'])
        self.assertEqual([q['fields']['documents'] for q in index['queries']],[['one'],['one'],['two'],['one','two'],[]])
    def test_index_invalid_ids_delete_and_ordered_edits(self):
        for docs,edits,reason in [([document('','x')],[],'document ids must be nonempty and unique'),([document('a','x'),document('a','y')],[],'document ids must be nonempty and unique'),([], [variant('indexer::Edit','Delete','lost')],'missing document id'),([], [variant('indexer::Edit','Upsert',document('','x'))],'empty document id')]:
            with self.subTest(reason=reason):
                out=evaluate(self.programs['indexer'],inputs={'documents':docs,'edits':edits,'queries':[]})
                self.assertEqual(out['tag'],'Err');self.assertEqual(out['values'],[reason])
        edits=[variant('indexer::Edit','Upsert',document('a','old')),variant('indexer::Edit','Delete','a'),variant('indexer::Edit','Upsert',document('a','new'))]
        out=unwrapped(evaluate(self.programs['indexer'],inputs={'documents':[],'edits':edits,'queries':['old','new']}))['fields']
        self.assertEqual([q['fields']['documents'] for q in out['queries']],[[],['a']])
    def test_index_large_list_has_bounded_recursion(self):
        ids=[f'd{i}' for i in range(256)]
        out=unwrapped(evaluate(self.programs['indexer'],inputs={'documents':[document(i,'shared shared') for i in ids],'edits':[],'queries':['shared']},budget=5000000))['fields']
        self.assertEqual(out['postings'],[record('indexer::Posting',term='shared',documents=ids)])
    def test_service_cli_mutations_read_domain_and_replay(self):
        add=json.loads((APPS/'fixtures/inventory-add.json').read_text());reserve=json.loads((APPS/'fixtures/inventory-reserve.json').read_text());read=json.loads((APPS/'fixtures/inventory-read.json').read_text())
        code,a=self.cli('inventory',add,'add');self.assertEqual((code,a['status']),(0,'paused'))
        code,a=self.cli('inventory',add,'add');self.assertEqual(unwrapped(a['result'])['fields']['stock'],12)
        self.assertEqual(self.query('select value,version from g_state'),[('12',1)])
        self.assertEqual(self.cli('inventory',reserve,'reserve')[1]['status'],'paused')
        result=self.cli('inventory',reserve,'reserve')[1]['result'];self.assertEqual(unwrapped(result)['fields']['stock'],7)
        current=self.cli('inventory',read,'read')[1]['result'];self.assertEqual(unwrapped(current)['fields'],{'key':'warehouse','stock':7,'version':2,'operation':'read'})
        self.assertEqual(self.cli('inventory',reserve,'reserve')[1]['result'],result)
        self.assertEqual(self.query('select value,version from g_state'),[('7',2)])
        for name,req,expected,message in [('stale',request('Read'),1,'version conflict'),('zero',request('Add',0),2,'quantity must be positive'),('negative',request('Reserve',-1),2,'quantity must be positive'),('short',request('Reserve',99),2,'insufficient stock'),('overflow',request('Add',2**63-1),2,'integer overflow')]:
            out=self.finish('inventory',{'key':'warehouse','expected':expected,'request':req},name)
            self.assertEqual(out['tag'],'Err');self.assertEqual(out['values'],[message])
        self.assertEqual(self.query('select value,version from g_state'),[('7',2)])
        self.assert_error('E_RUN_MISMATCH',lambda:self.durable('inventory',dict(add,expected=2),'add'))
    def test_service_invalid_state_and_scope(self):
        self.finish('inventory',{'key':'warehouse','expected':0,'request':request('Read')},'empty')
        with closing(sqlite3.connect(self.db)) as db:db.execute("insert into g_state values ('warehouse','not a number',1)");db.commit()
        out=self.finish('inventory',{'key':'warehouse','expected':1,'request':request('Read')},'corrupt')
        self.assertEqual(out['values'],['invalid stored stock'])
        self.assert_error('E_PERMISSION',lambda:self.durable('inventory',{'key':'other','expected':0,'request':request('Add',1)},'scope'))
    def test_service_detects_change_between_version_and_data(self):
        changed=[False]
        def fault(phase,address):
            if phase=='after_commit' and not changed[0]:
                rows=self.query('select op from g_events where run=? and address=?',('reader',address))
                if rows==[('state_version',)]:
                    changed[0]=True
                    self.durable('inventory',{'key':'warehouse','expected':0,'request':request('Add',9)},'writer')
        out=self.durable('inventory',{'key':'warehouse','expected':0,'request':request('Read')},'reader',fault=fault)['result']
        self.assertEqual(out['values'],['state changed while reading'])
        self.assertEqual(self.query('select value,version from g_state'),[('9',1)])
    def test_service_competing_cas_never_loses_update(self):
        barrier=self.root/'barrier';barrier.mkdir()
        children=[self.child('inventory',{'key':'warehouse','expected':0,'request':request('Add',n)},f'racer-{n}',barrier=barrier) for n in [3,4]]
        results=[]
        try:
            for child in children:
                out,err=child.communicate(timeout=20);self.assertTrue(out,err);results.append((child.returncode,json.loads(out)))
        finally:
            for child in children:
                if child.poll() is None:child.kill();child.wait()
        self.assertEqual(sorted(code for code,_ in results),[0,7])
        self.assertEqual([r['code'] for code,r in results if code==7],['E_VERSION_CONFLICT'])
        value,version=self.query('select value,version from g_state')[0];self.assertIn(value,{'3','4'});self.assertEqual(version,1)
        self.assertEqual(self.query("select count(*) from g_events where op='state_put'"),[(1,)])
    def test_service_process_crashes_before_and_after_commit(self):
        for phase,exitcode in [('before_commit',72),('after_commit',73)]:
            with self.subTest(phase=phase):
                self.db=self.root/(phase+'.sqlite');inputs={'key':'warehouse','expected':0,'request':request('Add',5)}
                child=self.child('inventory',inputs,'crash',phase,'state_put');out,err=child.communicate(timeout=15);self.assertEqual(child.returncode,exitcode,err+out)
                self.assertEqual(self.query('select value,version from g_state'),[] if phase=='before_commit' else [('5',1)])
                result=unwrapped(self.finish('inventory',inputs,'crash'))['fields'];self.assertEqual(result['stock'],5);self.assertEqual(result['version'],1)
                self.assertEqual(self.query("select count(*) from g_events where op='state_put'"),[(1,)])
    def test_worker_cli_success_checkpoints_provenance_pair(self):
        send=json.loads((APPS/'fixtures/enqueue.json').read_text());work=json.loads((APPS/'fixtures/worker.json').read_text())
        self.assertEqual(unwrapped(self.cli('worker',send,'send','enqueue')[1]['result']),0)
        self.assertEqual(self.cli('worker',work,'work')[1]['status'],'paused')
        self.assertEqual(self.query('select consumed from g_messages'),[(1,)])
        self.assertEqual(self.cli('worker',work,'work')[1]['status'],'paused')
        code,out=self.cli('worker',work,'work');receipt=unwrapped(out['result'])['fields'];self.assertEqual((code,receipt['job'],receipt['status']),(0,'sum-1','complete'))
        self.assertEqual(self.query('select text from g_outbox'),[('sum-1:9',)])
        self.assertEqual(receipt['source']['id'],self.query('select artifact from g_messages')[0][0])
        self.assertEqual(receipt['output']['id'],self.query('select artifact from g_outbox')[0][0])
        for handle in [receipt['source'],receipt['output']]:
            body=json.loads(self.query('select body from artifacts where id=?',(handle['id'],))[0][0]);self.assertEqual(body['sources'],[])
        self.assertEqual(self.cli('worker',work,'work')[1]['result'],out['result'])
        self.assertEqual(self.query("select count(*) from g_events where op='mailbox_receive'"),[(1,)])
        self.assertEqual(self.query('select count(*) from g_outbox'),[(1,)])
    def test_worker_errors_empty_count_and_overflow(self):
        cases=[('sum','1,x','rejected','error:Invalid I64 text'),('sum','9223372036854775807,1','rejected','error:integer overflow'),('count',' \tα\r🜂  ','complete','job:2'),('sum','','complete','job:0')]
        for i,(op,payload,status,text) in enumerate(cases):
            with self.subTest(payload=payload):
                self.db=self.root/(str(i)+'.sqlite');self.enqueue(op=op,payload=payload)
                receipt=unwrapped(self.finish('worker',{'queue':'jobs','expected':1},'work'))['fields'];self.assertEqual(receipt['status'],status)
                self.assertEqual(self.query('select text from g_outbox'),[(text,)])
                empty=self.finish('worker',{'queue':'jobs','expected':2},'empty');self.assertEqual(empty['values'],['E_MAILBOX_EMPTY'])
        invalid=self.finish('worker',{'queue':'jobs','id':'','operation':'sum','payload':'1','expected':2},'invalid','enqueue');self.assertEqual(invalid['tag'],'Err')
    def test_worker_identity_backpressure_conflict_and_changed_input(self):
        self.enqueue(capacity=1)
        self.assertEqual(unwrapped(self.enqueue(run='duplicate',capacity=1)),0)
        self.assert_error('E_MESSAGE_CONFLICT',lambda:self.enqueue(payload='9',run='conflict',capacity=1))
        self.assert_error('E_BACKPRESSURE',lambda:self.enqueue(id='second',expected=1,run='full',capacity=1))
        self.assert_error('E_VERSION_CONFLICT',lambda:self.durable('worker',{'queue':'jobs','expected':0},'wrongversion',capabilities=caps(1)))
        self.finish('worker',{'queue':'jobs','expected':1},'work',capabilities=caps(1))
        self.assertEqual(unwrapped(self.enqueue(run='duplicate-after',capacity=1)),0)
        self.assertEqual(self.query('select version from g_mailboxes'),[(2,)])
        self.assert_error('E_RUN_MISMATCH',lambda:self.durable('worker',{'queue':'jobs','expected':2},'work',capabilities=caps(1)))
    def test_worker_publication_process_crashes_and_restart(self):
        for phase,exitcode in [('before_commit',72),('after_commit',73)]:
            with self.subTest(phase=phase):
                self.db=self.root/(phase+'.sqlite');self.enqueue();inputs={'queue':'jobs','expected':1}
                self.assertEqual(self.durable('worker',inputs,'work')['status'],'paused')
                child=self.child('worker',inputs,'work',phase,'publish');out,err=child.communicate(timeout=15);self.assertEqual(child.returncode,exitcode,err+out)
                self.assertEqual(self.query('select count(*) from g_outbox'),[(0 if phase=='before_commit' else 1,)])
                self.assertEqual(unwrapped(self.finish('worker',inputs,'work'))['fields']['status'],'complete')
                self.assertEqual(self.query('select text from g_outbox'),[('job:9',)])
                self.assertEqual(self.query('select consumed from g_messages'),[(1,)])
    def test_worker_receive_process_crashes_and_large_sum(self):
        for phase,exitcode in [('before_commit',72),('after_commit',73)]:
            with self.subTest(phase=phase):
                self.db=self.root/(phase+'.sqlite');self.enqueue();inputs={'queue':'jobs','expected':1}
                child=self.child('worker',inputs,'work',phase,'mailbox_receive');out,err=child.communicate(timeout=15);self.assertEqual(child.returncode,exitcode,err+out)
                self.assertEqual(self.query('select consumed from g_messages'),[(0 if phase=='before_commit' else 1,)])
                self.assertEqual(unwrapped(self.finish('worker',inputs,'work'))['fields']['status'],'complete')
                self.assertEqual(self.query("select count(*) from g_events where op='mailbox_receive'"),[(1,)])
                self.assertEqual(self.query('select text from g_outbox'),[('job:9',)])
        self.db=self.root/'large.sqlite';self.enqueue(payload=','.join(['1']*2048))
        self.finish('worker',{'queue':'jobs','expected':1},'large')
        self.assertEqual(self.query('select text from g_outbox'),[('job:2048',)])
    def test_application_invalid_request_inputs(self):
        out=self.finish('inventory',{'key':'warehouse','expected':-1,'request':request('Read')},'negative-version')
        self.assertEqual(out['values'],['invalid request identity or version'])
        for i,(id,op,payload) in enumerate([('bad\nname','sum','1'),('ok','unknown','1'),('ok','sum','1\n2')]):
            out=self.finish('worker',{'queue':'jobs','id':id,'operation':op,'payload':payload,'expected':0},'bad-'+str(i),'enqueue')
            self.assertEqual(out['tag'],'Err')
        self.assertEqual(self.query('select count(*) from g_messages'),[(0,)])
        self.assertEqual(self.query('select count(*) from artifacts'),[(0,)])
    def test_worker_malformed_envelope_from_another_producer(self):
        sender=check_source('module producer; task main()->I64 effects[store.write,store.read,mailbox.send]{let source=remember("broken");return mailbox_send("jobs","raw",source,0);}',intrinsics=runtime_intrinsics())
        execute_general(sender,{},self.db,'raw-send',caps())
        result=unwrapped(self.finish('worker',{'queue':'jobs','expected':1},'work'))['fields']
        self.assertEqual((result['job'],result['status']),('unparsed','rejected'))
        self.assertEqual(self.query('select text from g_outbox'),[('error:invalid job envelope',)])
    def test_worker_missing_evidence_stops_before_publish(self):
        self.enqueue();inputs={'queue':'jobs','expected':1};self.durable('worker',inputs,'work')
        ref=self.query('select artifact from g_messages')[0][0]
        with closing(sqlite3.connect(self.db)) as db:db.execute('update artifacts set body=? where id=?',('{"text":"tampered","sources":[]}',ref));db.commit()
        self.assert_error('E_INTEGRITY',lambda:self.durable('worker',inputs,'work'))
        self.assertEqual(self.query('select count(*) from g_outbox'),[(0,)])

if __name__=='__main__':unittest.main()
