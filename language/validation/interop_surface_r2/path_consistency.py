"""Benign registered-path consistency observations on the repaired implementation.

All scripts and aliases are disposable local fixtures. No pre-repair behavior is
executed or inferred from these observations; this is not a sandbox experiment.
"""
import os,sys,json,pathlib,tempfile,hashlib,sqlite3,traceback
OUT=pathlib.Path(__file__).resolve().parent;ROOT=OUT.parents[2];sys.path.insert(0,str(ROOT/'language'))
from primordial.interop import Registry
from primordial.general import load
from primordial.general_runtime import execute_general,runtime_intrinsics,inspect_general
from primordial.capabilities import Capabilities
from primordial.frontend import Diagnostic
TMP=pathlib.Path(tempfile.mkdtemp(prefix='primordial-path-consistency-')).resolve();RESULTS=[]
CAP=Capabilities({'foreign.call':['foreign_echo']})
SOURCE='module normal; task main() -> Text effects [foreign.call] {let first=foreign_echo("one");let pause=checkpoint();return foreign_echo("two");}'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True)
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def logs(log):return [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []
def make_script(path,transport,label,log):
 code='''import os,sys,json,pathlib
def reply(arg):
 dep=pathlib.Path(sys.argv[1]).read_text() if len(sys.argv)>1 else None
 row={'label':LABEL,'argument':arg,'dependency':dep,'script':str(pathlib.Path(__file__).resolve()),'cwd':os.getcwd(),'pid':os.getpid()}
 fd=os.open(LOG,os.O_CREAT|os.O_WRONLY|os.O_APPEND,0o600);os.write(fd,(json.dumps(row)+'\\n').encode());os.close(fd)
 return {'value':LABEL+':'+arg}
if TRANSPORT=='python':
 request=json.load(sys.stdin);assert request['abi']=='primordial-foreign-1';print(json.dumps(reply(request['arguments'][0])))
else:
 initial=json.loads(sys.stdin.readline());assert initial['method']=='initialize'
 print(json.dumps({'jsonrpc':'2.0','id':initial['id'],'result':{'protocolVersion':'2025-03-26','serverInfo':{'name':'normal-local-fixture','version':'1'},'capabilities':{'tools':{}}}}),flush=True)
 ready=json.loads(sys.stdin.readline());assert ready['method']=='notifications/initialized'
 call=json.loads(sys.stdin.readline());assert call['method']=='tools/call' and call['params']['name']=='echo'
 response=reply(call['params']['arguments']['text'])
 print(json.dumps({'jsonrpc':'2.0','id':call['id'],'result':{'content':[{'type':'text','text':json.dumps(response)}]}}),flush=True)
'''
 path.write_text('TRANSPORT='+repr(transport)+'\nLABEL='+repr(label)+'\nLOG='+repr(str(log))+'\n'+code)
def entry(t,script,flags=(),dependencies=(),extra=()):
 c={'name':'foreign_echo','params':['Text'],'result':'Text','revision':'path-v1','transport':t,'argv':[str(pathlib.Path(sys.executable).resolve()),*flags,str(script),*map(str,extra)],'dependencies':list(map(str,dependencies))}
 if t=='mcp':c.update(tool='echo',parameter_names=['text'])
 return c
def setup(name,t,extensionless=False):
 d=TMP/name;d.mkdir();log=d/'calls.jsonl';a=d/('a_program' if extensionless else 'a.py');b=d/('b_program' if extensionless else 'b.py')
 make_script(a,t,'A',log);make_script(b,t,'B',log);src=d/'normal.prm';src.write_text(SOURCE);return d,log,a,b,src
def run(reg,src,db):
 try:return {'ok':True,'value':execute_general(load(src,intrinsics=runtime_intrinsics(reg)),{},db,'same',CAP,foreign_registry=reg)}
 except Diagnostic as e:return {'ok':False,'code':e.code,'message':e.message}
def check(name,t,fn):
 try:detail=fn();RESULTS.append({'name':name,'transport':t,'passed':True,'detail':detail})
 except Exception as e:RESULTS.append({'name':name,'transport':t,'passed':False,'error':repr(e),'traceback':traceback.format_exc()})
 (OUT/'path-consistency-results.json').write_text(json.dumps({'tmp':str(TMP),'results':RESULTS},indent=2));print(name,t,RESULTS[-1]['passed'],flush=True)
def alias_case(t,relative,extensionless):
 name=t+('-relative' if relative else '-absolute')+('-extensionless' if extensionless else '-script');d,log,a,b,src=setup(name,t,extensionless);alias=d/('selection' if extensionless else 'selection.py');alias.symlink_to(a)
 cwd=pathlib.Path.cwd();os.chdir(d)
 try:
  spelling=alias.name if relative else str(alias);flags=['-I'] if extensionless else []
  conf=entry(t,spelling,flags=flags);reg=Registry([conf]);descriptor=reg.endpoints['foreign_echo'].descriptor;index=2 if flags else 1
  assert descriptor['argv'][index]==str(a) and str(a) in descriptor['files'],descriptor
  db=d/'store.db';first=run(reg,src,db);assert first['ok'] and first['value']['status']=='paused',first
  assert [x['label'] for x in logs(log)]==['A']
  alias.unlink();alias.symlink_to(b)
  resumed=run(reg,src,db);assert resumed['ok'] and resumed['value']['result']=='A:two',resumed
  assert [(x['label'],x['argument']) for x in logs(log)]==[('A','one'),('A','two')],logs(log)
  assert all(x['script']==str(a) and x['cwd']!=str(d) for x in logs(log))
  before=db.read_bytes();reloaded=Registry([conf]);rejected=run(reloaded,src,db)
  assert reloaded.identity!=reg.identity and rejected.get('code')=='E_RUN_MISMATCH' and db.read_bytes()==before and len(logs(log))==2,rejected
  return {'configuration':conf,'loaded_descriptor':descriptor,'loaded_identity':reg.identity,'reloaded_identity':reloaded.identity,'first':first,'loaded_resume':resumed,'reloaded_same_run':rejected,'calls':logs(log),'database_unchanged_on_rejection':True}
 finally:os.chdir(cwd)
def dependency_case(t):
 d,log,a,b,src=setup(t+'-dependency',t);dep_a=d/'data_a.txt';dep_b=d/'data_b.txt';dep_a.write_text('harmless-A');dep_b.write_text('harmless-B');alias=d/'selected_data';alias.symlink_to(dep_a)
 cwd=pathlib.Path.cwd();os.chdir(d)
 try:
  conf=entry(t,str(a),dependencies=[alias.name],extra=[alias.name]);reg=Registry([conf]);descriptor=reg.endpoints['foreign_echo'].descriptor
  assert descriptor['argv'][-1]==str(dep_a) and descriptor['path_bindings']=={str(alias):str(dep_a)},descriptor
  db=d/'store.db';first=run(reg,src,db);assert first['ok'] and first['value']['status']=='paused'
  assert logs(log)[0]['dependency']=='harmless-A'
  alias.unlink();alias.symlink_to(dep_b);before=db.read_bytes();loaded=run(reg,src,db)
  assert loaded.get('code')=='E_FOREIGN_IDENTITY' and db.read_bytes()==before and len(logs(log))==1,loaded
  freshdb=d/'fresh.db';fresh=run(reg,src,freshdb);assert fresh.get('code')=='E_FOREIGN_IDENTITY' and len(logs(log))==1,fresh
  assert not inspect_general(freshdb,'same')['intents']
  reloaded=Registry([conf]);changed=run(reloaded,src,db);assert changed.get('code')=='E_RUN_MISMATCH' and db.read_bytes()==before and len(logs(log))==1,changed
  return {'configuration':conf,'descriptor':descriptor,'first':first,'loaded_resume':loaded,'loaded_fresh_run':fresh,'fresh_intents':0,'reloaded_same_run':changed,'calls':logs(log),'existing_database_unchanged':True}
 finally:os.chdir(cwd)
def canonical_target_case(t):
 d,log,a,b,src=setup(t+'-canonical-target',t);conf=entry(t,str(a));reg=Registry([conf]);db=d/'store.db';first=run(reg,src,db);assert first['ok'] and first['value']['status']=='paused'
 copied=d/'same-bytes.py';a.rename(copied);a.symlink_to(copied);before=db.read_bytes();r=run(reg,src,db)
 assert r.get('code')=='E_FOREIGN_IDENTITY' and db.read_bytes()==before and len(logs(log))==1,r
 return {'same_bytes_sha256':sha(copied),'result':r,'calls':logs(log),'database_unchanged':True}
def compatibility(t):
 d,log,a,b,src=setup(t+'-canonical-compatibility',t);dep=d/'stable-data.txt';dep.write_text('stable independent data');conf=entry(t,str(a),dependencies=[str(dep)])
 reg=Registry([conf]);actual=reg.endpoints['foreign_echo'];exe=str(pathlib.Path(sys.executable).resolve())
 # Independently reconstruct the documented former normalized descriptor. Only
 # canonical absolute registrations use this oracle; aliases need new identities.
 expected={k:v for k,v in conf.items() if k!='dependencies'};expected.update(scopes={'foreign.call':'foreign_echo'},timeout=10,max_output=65536,abi='primordial-foreign-1')
 paths={exe,str(a),str(dep)}
 if t=='mcp':
  expected['protocol_version']='2025-03-26';paths.add(str((ROOT/'language/primordial/interop_broker.py').resolve()))
 expected['files']={p:sha(p) for p in sorted(paths)}
 expected_encoded=canon(expected);expected_identity=hashlib.sha256(canon({'foreign_echo':expected}).encode()).hexdigest()
 assert actual.encoded==expected_encoded and reg.identity==expected_identity and 'path_bindings' not in actual.descriptor
 return {'configuration':conf,'expected_former_encoded':expected_encoded,'actual_encoded':actual.encoded,'expected_former_identity':expected_identity,'actual_identity':reg.identity,'byte_exact':True}
for t in ['python','mcp']:
 for relative,extensionless in [(False,False),(True,False),(True,True)]:check('loaded-alias-'+str(relative)+'-'+str(extensionless),t,lambda t=t,r=relative,e=extensionless:alias_case(t,r,e))
 check('explicit-relative-dependency',t,lambda t=t:dependency_case(t))
 check('canonical-target-resolution',t,lambda t=t:canonical_target_case(t))
 check('canonical-descriptor-compatibility',t,lambda t=t:compatibility(t))
print(json.dumps(RESULTS,indent=2))
