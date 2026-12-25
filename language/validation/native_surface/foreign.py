from common import *
import threading,shutil
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from primordial.native_backend import build_lock
crate=TMP/'endpoint-crate';(crate/'src').mkdir(parents=True,exist_ok=True);shutil.copyfile(OUT/'transport_fixture.rs',crate/'src/main.rs')
(crate/'Cargo.toml').write_text('[package]\nname="native-surface-endpoint"\nversion="0.0.1"\nedition="2021"\n[dependencies]\nserde_json="=1.0.150"\n[profile.dev]\ndebug=0\nincremental=false\n')
with build_lock():
 r=command(['cargo','build','--offline','--manifest-path',crate/'Cargo.toml','--target-dir',ENV['PRIMORDIAL_CARGO_TARGET_DIR']]);check('endpoint_build',r.get('rc'),0);fixture=TMP/'endpoint';shutil.copy2(Path(ENV['PRIMORDIAL_CARGO_TARGET_DIR'])/'debug/native-surface-endpoint',fixture)
seen=[]
class Handler(BaseHTTPRequestHandler):
 def do_POST(self):
  seen.append(self.requestline.split(' ')[1]);payload=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
  if self.path.startswith('/drop'):self.close_connection=True;return
  if self.path.startswith('/redirect'):self.send_response(302);self.send_header('Location','/forbidden');self.end_headers();return
  raw=json.dumps({'value':'echo:'+payload['arguments'][0]}).encode();self.send_response(200);self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
 def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
script=OUT/'foreign_endpoint.py';script.write_text('import json,sys\nr=json.load(sys.stdin)\nprint(json.dumps({"value":"echo:"+r["arguments"][0]}))\n')
base={'name':'foreign_transform','params':['Text'],'result':'Text','revision':'independent-1'}
entries=[dict(base,transport='rust',argv=[str(fixture),'json']),dict(base,transport='python',argv=[PY,str(script)]),dict(base,transport='mcp',argv=[str(fixture),'mcp'],tool='transform',parameter_names=['text']),dict(base,transport='http',url=f'http://127.0.0.1:{server.server_port}/x/../z/%2F?x=%2f&x=2')]
registry=OUT/'registry.json';caps=OUT/'foreign-caps.json';caps.write_text(json.dumps({'grants':{'foreign.call':['foreign_transform']}}))
def setreg(entry,v2=True):registry.write_text(json.dumps({'abi':'primordial-foreign-1',**({'registry':'primordial-registry-2'} if v2 else {}),'entries':[entry]}))
setreg(entries[0]);src=OUT/'foreign.prm';src.write_text('module foreign;task main(text:Text)->Text effects[foreign.call]{let x=foreign_transform(text);let stop=checkpoint();return x;}');b=build(src,'foreign',registry)
def call(db,engine='native',rid='same',text='é🜂 independent'):
 return run(src,b,'main',{'text':text},engine,['--store',db,'--run-id',rid,'--foreign-registry',registry,'--capabilities',caps,'--max-calls','1'])
try:
 for entry in entries:
  setreg(entry);kind=entry['transport']
  for first,second in [('native','reference'),('reference','native')]:
   db=TMP/(kind+'-'+first+'.db');check(kind+first+'pause',call(db,first).get('status'),'paused');check(kind+first+'resume',val(call(db,second)),'echo:é🜂 independent');check(kind+first+'replay',val(call(db,first)),'echo:é🜂 independent');check(kind+first+'intent_once',rows(db,'select count(*) from g_intents'),[(1,)]);check(kind+first+'receipt_once',rows(db,'select count(*) from g_provider_receipts'),[(1,)])
   caps.write_text('{"grants":{}}');check(kind+first+'revoke',val(call(db,first)),'E_PERMISSION');caps.write_text(json.dumps({'grants':{'foreign.call':['foreign_transform']}}))
   setreg(dict(entry,revision='changed'));check(kind+first+'revision_identity',val(call(db,first)),'E_RUN_MISMATCH');setreg(entry)
 check('http_exact_path',seen,['/x/../z/%2F?x=%2f&x=2']*2)
 setreg(entries[0],False);db=TMP/'registry1-native.db';check('v1_refusal',val(call(db)),'E_FOREIGN_VERSION');check('v1_no_store',db.exists(),False)
 db=TMP/'registry1-reference.db';check('v1_reference_preserved',call(db,'reference').get('status'),'paused');before=rows(db,'select * from g_intents');setreg(entries[0]);check('v1_v2_identity',val(call(db)),'E_RUN_MISMATCH');check('v1_no_rewrite',rows(db,'select * from g_intents'),before)
 for mode in ['bad','duplicate','sleep']:
  entry=dict(entries[0],argv=[str(fixture),mode],timeout=0.15);setreg(entry);db=TMP/('foreign-'+mode+'.db');r=call(db);check(mode+'uncertain',val(r),'E_EFFECT_UNCERTAIN');count=(TMP/'endpoint-count.log').read_text().count(mode+' ');check(mode+'replay_uncertain',val(call(db)),'E_EFFECT_UNCERTAIN');check(mode+'no_retry',(TMP/'endpoint-count.log').read_text().count(mode+' '),count)
  if mode=='sleep':
   pid=int((TMP/'endpoint-count.log').read_text().splitlines()[-1].split()[1]);alive=True
   try:os.kill(pid,0)
   except ProcessLookupError:alive=False
   check('timeout_process_reaped',alive,False)
 for route in ['drop','redirect']:
  setreg(dict(entries[-1],url=f'http://127.0.0.1:{server.server_port}/{route}'));db=TMP/('http-'+route+'.db');count=len(seen);check(route+'uncertain',val(call(db)),'E_EFFECT_UNCERTAIN');check(route+'single_request',len(seen)-count,1);check(route+'reference_no_retry',val(call(db,'reference')),'E_EFFECT_UNCERTAIN');check(route+'still_single',len(seen)-count,1)
 check('no_redirect_follow','/forbidden' in seen,False)
finally:
 server.shutdown();server.server_close();thread.join();(OUT/'http-observations.json').write_text(json.dumps(seen,indent=2));save('foreign-checks')
