"""Actual process death in recursive foreign execution; typed source and durable observations."""
import os,sys,json,tempfile,subprocess
from pathlib import Path
OUT=Path(__file__).resolve().parent;LANG=OUT.parents[1];sys.path.insert(0,str(LANG))
from primordial.interop import Registry
from primordial.general import check_source
from primordial.general_runtime import runtime_intrinsics,execute_general,inspect_general
from primordial.capabilities import Capabilities
from primordial.frontend import Diagnostic
ROOT=Path(tempfile.mkdtemp(prefix='interop-crash-'))
SRC='''module main;
task add(n:I64)->I64 effects[foreign.call]{return if n==0{return 0;}else{let x=foreign_plus(n);return add(n-1)+x;};}
task main()->I64 effects[foreign.call]{return add(3);}'''
ENDPOINT='import sys,json;from pathlib import Path;data=json.load(sys.stdin);f=Path(sys.argv[1]).open("a");f.write(str(data["arguments"][0])+"\\n");f.close();print(json.dumps({"value":data["arguments"][0]+1}))'
CAP=Capabilities({'foreign.call':['foreign_plus']})
def reg(marker):return Registry([{'name':'foreign_plus','params':['I64'],'result':'I64','revision':'crash-audit','transport':'python','argv':[sys.executable,'-c',ENDPOINT,str(marker)]}])
records=[]
for phase in ['after_intent','after_response','before_commit','after_commit']:
 db=ROOT/(phase+'.sqlite');marker=ROOT/(phase+'.calls');r=reg(marker)
 driver=f'''import os\nfrom primordial.general import check_source\nfrom primordial.interop import Registry\nfrom primordial.general_runtime import *\nfrom primordial.capabilities import Capabilities\nsrc={SRC!r}\nconfig={list([{'name':'foreign_plus','params':['I64'],'result':'I64','revision':'crash-audit','transport':'python','argv':[sys.executable,'-c',ENDPOINT,str(marker)]}])!r}\nr=Registry(config)\ncounter=0\ndef fault(phase,address):\n global counter\n if phase=={phase!r}:\n  counter+=1\n  if counter==2:os._exit(79)\nexecute_general(check_source(src,intrinsics=runtime_intrinsics(r)),{{}},{str(db)!r},'same',Capabilities({{'foreign.call':['foreign_plus']}}),foreign_registry=r,fault=fault)\n'''
 child=subprocess.run([sys.executable,'-c',driver],env={'PATH':os.environ['PATH'],'PYTHONPATH':str(LANG)},capture_output=True,text=True,timeout=10)
 assert child.returncode==79,child.stderr
 initial=inspect_general(db,'same');before=marker.read_bytes()
 assert len(initial['intents'])==2
 if phase=='after_commit':
  result=execute_general(check_source(SRC,intrinsics=runtime_intrinsics(r)),{},db,'same',CAP,foreign_registry=r)
  assert result['result']==9,result
  final=inspect_general(db,'same');assert len(final['intents'])==3 and len(final['events'])==3 and not final['uncertain']
  # All distinct source invocations execute exactly once; final marker is an independent action trace.
  assert marker.read_text().splitlines()==['3','2','1'],marker.read_text()
  replay='complete:9'
 else:
  try:execute_general(check_source(SRC,intrinsics=runtime_intrinsics(r)),{},db,'same',CAP,foreign_registry=r)
  except Diagnostic as e:assert e.code=='E_EFFECT_UNCERTAIN',e.code
  else:raise AssertionError('uncertain foreign call was retried')
  final=inspect_general(db,'same');assert marker.read_bytes()==before and len(final['uncertain'])==1 and len(final['events'])==1
  replay='E_EFFECT_UNCERTAIN'
 records.append({'phase':phase,'process_exit':79,'initial_intents':len(initial['intents']),'initial_events':len(initial['events']),'initial_trace':before.decode(),'resume':replay,'final_intents':len(final['intents']),'final_uncertain':len(final['uncertain']),'final_trace':marker.read_text(),'unique_addresses':len({x['address'] for x in final['intents']})})
print(json.dumps({'status':'passed','records':records,'fixture_root':str(ROOT)},indent=2))
