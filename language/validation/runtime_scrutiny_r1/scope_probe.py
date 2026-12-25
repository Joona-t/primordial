import sys,json,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from primordial.general import check_source
from primordial.general_runtime import execute_general,runtime_intrinsics,inspect_general
from primordial.capabilities import Capabilities
from primordial.providers import OfflineProvider
from primordial.frontend import Diagnostic
root=Path(tempfile.mkdtemp(prefix='runtime-scrutiny-scope-'))
src='''module main; task main() -> Outcome<Artifact<Text>> effects [store.read,store.write,model.call,task.spawn,task.join] {
 let a=remember("evidence");let child=spawn_derive(a);return await_derive(child);
}'''
p=check_source(src,intrinsics=runtime_intrinsics())
caps=Capabilities.unrestricted_names(['store.read','store.write','model.call','task.spawn','task.join'])
def attempt(db, child_grants=None):
 try: return execute_general(p,{},root/db,'same',caps,child_grants=child_grants)
 except Diagnostic as e: return {'diagnostic':e.code}
narrow={'store.read':['default'],'store.write':['default']}
print(json.dumps({'fresh_full':attempt('full.sqlite'),'fresh_narrow':attempt('narrow.sqlite',narrow),'replay_narrow':attempt('full.sqlite',narrow),'expected_replay':'reject or Err E_PERMISSION, never previous Ok with denied child authority'},indent=2))
