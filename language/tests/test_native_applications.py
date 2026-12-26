# SPDX-License-Identifier: AGPL-3.0-or-later
"""The three shipped applications execute as standalone native programs."""
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from primordial.general import load,evaluate
from primordial.general_runtime import runtime_intrinsics,execute_general
from primordial.native_backend import compile_program
from primordial.capabilities import Capabilities
from primordial.lockfile import lock_from_program, write_lock

APPS=Path(__file__).resolve().parents[1]/'apps'
def unwrap(v):
    if v['tag']!='Ok':raise AssertionError(v)
    return v['values'][0]

class NativeApplicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='primordial-native-apps-');cls.build=Path(cls.temp.name)
        cls.programs={name:load(APPS/(name+'.prm'),intrinsics=runtime_intrinsics()) for name in ['indexer','inventory','worker']}
        cls.binaries={};cls.locks={}
        for name,program in cls.programs.items():
            cls.binaries[name]=cls.build/name;compile_program(program,cls.binaries[name])
            # Owner decision 2026-10-27: a compiled binary, like the reference CLI, mints a new durable identity only with a verified lock.
            cls.locks[name]=cls.build/(name+'.lock');write_lock(lock_from_program(program,APPS/(name+'.prm')),cls.locks[name])
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def setUp(self):
        self.tempdir=tempfile.TemporaryDirectory();self.root=Path(self.tempdir.name);self.db=self.root/'apps.sqlite'
        raw=json.loads((APPS/'fixtures/capabilities.json').read_text());self.caps=Capabilities(raw['grants'],mailboxes=raw['mailboxes'])
    def tearDown(self):self.tempdir.cleanup()
    def fixture(self,name):return json.loads((APPS/'fixtures'/name).read_text())
    def native(self,name,inputs,run=None,entry='main'):
        path=self.root/'input.json';path.write_text(json.dumps(inputs));args=[str(self.binaries[name]),'--input-file',str(path),'--entry',entry,'--fuel','5000000','--json']
        if run:args+=['--store',str(self.db),'--run-id',run,'--capabilities',str(APPS/'fixtures/capabilities.json'),'--lock',str(self.locks[name])]
        process=subprocess.run(args,capture_output=True,text=True,timeout=30,env={**os.environ,'PATH':'/nonexistent'})
        self.assertEqual(process.returncode,0,process.stdout+process.stderr);return json.loads(process.stdout)
    def reference(self,name,inputs,run,entry='main'):
        return execute_general(self.programs[name],inputs,self.db,run,self.caps,entry=entry,fuel=5000000)
    def rows(self,sql):
        with closing(sqlite3.connect(self.db)) as db:return db.execute(sql).fetchall()
    def test_indexer_variable_inputs_exact_queries(self):
        for inputs in [self.fixture('index.json'),{'documents':[],'edits':[],'queries':['x','']}, {'documents':[{'$type':'indexer::Document','fields':{'id':'one','text':'a a 🜂'}}],'edits':[],'queries':['a','🜂','missing']}]:
            result=self.native('indexer',inputs)['value'];self.assertEqual(result,evaluate(self.programs['indexer'],inputs=inputs,budget=5000000))
        index=unwrap(self.native('indexer',self.fixture('index.json'))['value'])['fields']
        self.assertEqual([x['fields']['documents'] for x in index['queries']],[['doc-a','doc-c'],[],['doc-a'],['doc-c']])
    def test_inventory_cross_engine_commit_and_replay(self):
        add=self.fixture('inventory-add.json');reserve=self.fixture('inventory-reserve.json');read=self.fixture('inventory-read.json')
        self.assertEqual(self.native('inventory',add,'add')['status'],'paused')
        self.assertEqual(unwrap(self.reference('inventory',add,'add')['result'])['fields']['stock'],12)
        self.assertEqual(self.reference('inventory',reserve,'reserve')['status'],'paused')
        result=self.native('inventory',reserve,'reserve');self.assertEqual(unwrap(result['result'])['fields']['stock'],7)
        self.assertEqual(unwrap(self.native('inventory',read,'read')['result'])['fields']['version'],2)
        self.assertEqual(self.native('inventory',reserve,'reserve'),result);self.assertEqual(self.rows('select value,version from g_state'),[('7',2)])
    def test_worker_cross_engine_receive_publication_and_evidence(self):
        send=self.fixture('enqueue.json');work=self.fixture('worker.json')
        self.assertEqual(unwrap(self.native('worker',send,'send','enqueue')['result']),0)
        self.assertEqual(self.native('worker',work,'work')['status'],'paused')
        self.assertEqual(self.reference('worker',work,'work')['status'],'paused')
        result=self.native('worker',work,'work');receipt=unwrap(result['result'])['fields']
        self.assertEqual((receipt['job'],receipt['status']),('sum-1','complete'))
        self.assertEqual(self.rows('select text from g_outbox'),[('sum-1:9',)])
        self.assertEqual(self.rows('select consumed from g_messages'),[(1,)])
        self.assertEqual(self.reference('worker',work,'work'),result)
        self.assertEqual(self.rows('select count(*) from g_outbox'),[(1,)])
        self.assertEqual(self.rows("select count(*) from g_events where op='mailbox_receive'"),[(1,)])

if __name__=='__main__':unittest.main()
