import json,os,pathlib,sqlite3,sys,time
from primordial.general import load
from primordial.general_runtime import execute_general,runtime_intrinsics
from primordial.capabilities import Capabilities
from primordial.frontend import Diagnostic
cfg=json.loads(pathlib.Path(sys.argv[1]).read_text());source=pathlib.Path(cfg['source']);db=cfg['db'];run=cfg['run']
caps=Capabilities({'state.read':['warehouse'],'state.write':['warehouse'],'store.read':['default'],'store.write':['default'],'outbox.write':['default'],'mailbox.read':['jobs'],'mailbox.send':['jobs'],'mailbox.receive':['jobs']},mailboxes={'jobs':2})
site=source.stem+':'+str(source.read_text().index(cfg['operation']+'('))+':' if cfg.get('operation') else ''
seen=0
def fault(phase,address):
 global seen
 if cfg.get('crash_phase')==phase and site in address:
  print(json.dumps({'pid':os.getpid(),'phase':phase,'address':address,'event':'forced_exit'}),flush=True);os._exit(81 if phase=='before_commit' else 82)
 if cfg.get('gate') and phase=='after_commit':
  with sqlite3.connect(db) as c:row=c.execute('select op,result from g_events where run=? and address=?',(run,address)).fetchone()
  if row and row[0]=='state_version':
   seen+=1
   if seen==2:
    gate=pathlib.Path(cfg['gate']);(gate/(run+'.ready')).write_text(json.dumps({'pid':os.getpid(),'version':json.loads(row[1])}));deadline=time.monotonic()+15
    while not (gate/'release').exists():
     if time.monotonic()>deadline:raise RuntimeError('validator gate timed out')
     time.sleep(.01)
try:
 r=execute_general(load(source,intrinsics=runtime_intrinsics()),cfg['inputs'],db,run,caps,fault=fault,fuel=5000000)
 print(json.dumps({'pid':os.getpid(),'result':r}),flush=True)
except Diagnostic as e:
 print(json.dumps({'pid':os.getpid(),'code':e.code,'message':e.message}),flush=True);sys.exit(7)
