"""Observe actual endpoint/broker cleanup after cancellation, without external requests."""
import os,sys,json,time,threading,subprocess,select
from pathlib import Path
OUT=Path(__file__).resolve().parent;LANG=OUT.parents[1];sys.path.insert(0,str(LANG))
from primordial.interop import Registry
from primordial.general import check_source
from primordial.general_runtime import execute_general,runtime_intrinsics,inspect_general
from primordial.capabilities import Capabilities
from primordial.concurrency import Cancellation
ROOT=Path(json.loads((OUT/'independent_matrix.json').read_text())['fixture_root']);marker=ROOT/'cancel.jsonl'
server=subprocess.Popen([sys.executable,str(ROOT/'loopback_fixture.py'),str(marker)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
SOURCE='module main;task main()->Outcome<List<I64>> effects[foreign.call]{return foreign_map("timeout",[1]);}'
records=[]
def gone(pid):
 try:os.kill(pid,0)
 except ProcessLookupError:return True
 return False
try:
 ready,_,_=select.select([server.stdout],[],[],3);assert ready
 line=server.stdout.readline();assert line.strip(),server.stderr.read(4096);port=int(line)
 for transport in ['python','rust','mcp','http']:
  cfg={'name':'foreign_map','params':['Text','List<I64>'],'result':'Outcome<List<I64>>','revision':'cancel-audit','transport':transport,'timeout':5,'max_output':4096}
  if transport=='http':cfg['url']=f'http://127.0.0.1:{port}/fixed-affine'
  elif transport=='rust':cfg['argv']=[str(ROOT/'target/debug/audit-foreign'),str(marker)]
  else:cfg['argv']=[sys.executable,str(ROOT/('mcp.py' if transport=='mcp' else 'endpoint.py')),str(marker)]
  if transport=='mcp':cfg.update(tool='affine',parameter_names=['mode','numbers'])
  reg=Registry([cfg]);program=check_source(SOURCE,intrinsics=runtime_intrinsics(reg));cancel=Cancellation();result={};db=ROOT/(transport+'-cancel.sqlite')
  before=len(marker.read_text().splitlines()) if marker.exists() else 0
  def run():
   try:result['result']=execute_general(program,{},db,'same',Capabilities({'foreign.call':['foreign_map']}),foreign_registry=reg,cancellation=cancel)
   except Exception as e:result['diagnostic']=getattr(e,'code',type(e).__name__)
  thread=threading.Thread(target=run);thread.start();stop=time.monotonic()+3
  while True:
   rows=[json.loads(x) for x in marker.read_text().splitlines()[before:]] if marker.exists() else []
   calls=[x for x in rows if x['event']=='call']
   if calls:break
   assert time.monotonic()<stop,'fixture did not enter call';time.sleep(.005)
  children=subprocess.run(['pgrep','-P',str(os.getpid())],capture_output=True,text=True,check=True)
  owned=[int(x) for x in children.stdout.split() if int(x)!=server.pid]
  assert len(owned)==1,(transport,owned)
  cancel.cancel();thread.join(3);assert not thread.is_alive()
  assert result=={'diagnostic':'E_EFFECT_UNCERTAIN'},result
  stop=time.monotonic()+1
  while any(not gone(p) for p in owned) and time.monotonic()<stop:time.sleep(.005)
  assert all(gone(p) for p in owned),(transport,owned)
  if transport!='http':assert gone(calls[-1]['pid']),(transport,calls[-1])
  state=inspect_general(db,'same');assert len(state['intents'])==1 and len(state['uncertain'])==1 and not state['events']
  count=len(marker.read_text().splitlines())
  try:execute_general(program,{},db,'same',Capabilities({'foreign.call':['foreign_map']}),foreign_registry=reg)
  except Exception as e:assert getattr(e,'code',None)=='E_EFFECT_UNCERTAIN'
  else:raise AssertionError('retry occurred')
  assert count==len(marker.read_text().splitlines())
  records.append({'transport':transport,'owned_process_pid':owned[0],'endpoint_pid':calls[-1]['pid'],'owned_process_reaped':True,'endpoint_reaped':transport!='http','uncertain_intents':1,'retry_calls':0,'remote_server_kill_claimed':False})
 print(json.dumps({'status':'passed','records':records},indent=2))
finally:
 server.terminate();server.wait(timeout=3);server.stdout.close();server.stderr.close()
