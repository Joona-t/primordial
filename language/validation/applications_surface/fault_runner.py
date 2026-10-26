# Host fault instrumentation only; application logic is loaded from unchanged .prm.
import os,sys,json,time,sqlite3,pathlib
from primordial.general import load
from primordial.general_runtime import execute_general,runtime_intrinsics
from primordial.capabilities import Capabilities
from primordial.frontend import Diagnostic
app,db,run,inp,mode,operation,phase,gate=sys.argv[1:]
source=pathlib.Path(app);cfg=json.loads(source.parent.joinpath('fixtures/capabilities.json').read_text())
caps=Capabilities(cfg['grants'],mailboxes=cfg['mailboxes'])
needle=f'{source.stem}:{source.read_text().index(operation+"(")}:' if operation else ''
seen=0

def fault(current,address):
 global seen
 if mode=='crash' and current==phase and needle in address:
  pathlib.Path(gate).write_text(json.dumps({'pid':os.getpid(),'phase':current,'address':address,'operation':operation}))
  os._exit(71 if current=='before_commit' else 72)
 if mode in {'cas','read_race'} and current=='after_commit':
  with sqlite3.connect(db) as c:
   row=c.execute('select op from g_events where run=? and address=?',(run,address)).fetchone()
  if row==('state_version',):
   seen+=1
   if seen==(2 if mode=='cas' else 1):
    folder=pathlib.Path(gate);folder.joinpath(run+'.ready').write_text(str(os.getpid()));limit=time.monotonic()+15
    while not folder.joinpath('release').exists():
     if time.monotonic()>limit:raise RuntimeError('audit gate timed out')
     time.sleep(.01)
try:
 b=execute_general(load(source,intrinsics=runtime_intrinsics()),json.loads(inp),db,run,caps,fault=fault,fuel=5000000)
 print(json.dumps(b))
except Diagnostic as e:
 print(json.dumps({'status':'error','diagnostic':e.as_dict()}));sys.exit(1)
