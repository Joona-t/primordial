import os,sys,pathlib,tempfile,subprocess,json,threading,http.server,sqlite3,time
OUT=pathlib.Path(__file__).parent;ROOT=OUT.parents[2];os.environ['PYTHONPATH']=str(ROOT/'language');os.environ['PRIMORDIAL_CARGO_TARGET_DIR']='/private/tmp/primordial-native-readiness/target'
scratch=pathlib.Path(tempfile.mkdtemp(prefix='native-scrutiny-transport-',dir='/private/tmp'));(OUT/'transport-scratch.txt').write_text(str(scratch));R=[];C=[]
def save():(OUT/'transport-results.json').write_text(json.dumps({'checks':C,'commands':R},indent=2))
def ck(n,g,w):C.append({'name':n,'passed':g==w,'got':g,'expected':w});save()
def command(args,native=False):
 start=time.monotonic();p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=180,env={**os.environ,**({'PATH':'/nonexistent'} if native else {})});r={'argv':list(map(str,args)),'rc':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'seconds':time.monotonic()-start};R.append(r);save()
 try:return json.loads(p.stdout)
 except:return r
# Independent harmless native endpoint, records exact wire input and its own pid.
rust=r'''use std::{io::{self,Read,BufRead,Write},fs::OpenOptions};
fn emit(s:&str){println!("{}",s);io::stdout().flush().unwrap();}
fn value(s:&str,marker:&str)->String{let start=s.find(marker).unwrap()+marker.len();let b=s.as_bytes();let mut i=start+1;while i<b.len(){if b[i]==b'\\'{i+=2;continue;}if b[i]==b'"'{return s[start..=i].to_string();}i+=1;}panic!("bad fixture input")}
fn log(path:&str,s:&str){let mut f=OpenOptions::new().create(true).append(true).open(path).unwrap();writeln!(f,"{}",s).unwrap();}
fn main(){let a:Vec<String>=std::env::args().collect();let mode=&a[1];let path=&a[2];if mode=="mcp"{let mut lines=io::stdin().lock().lines();let init=lines.next().unwrap().unwrap();log(path,&init);assert!(init.contains("initialize"));emit(r#"{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-03-26","capabilities":{"tools":{}},"serverInfo":{"name":"audit","version":"1"}}}"#);let ready=lines.next().unwrap().unwrap();log(path,&ready);assert!(ready.contains("notifications/initialized"));let call=lines.next().unwrap().unwrap();log(path,&call);let v=value(&call,"\"value\":");let inner=format!("{{\"value\":{}}}",v);let escaped=inner.replace('\\',"\\\\").replace('"',"\\\"");emit(&format!("{{\"jsonrpc\":\"2.0\",\"id\":2,\"result\":{{\"content\":[{{\"type\":\"text\",\"text\":\"{}\"}}]}}}}",escaped));return;}let mut s=String::new();io::stdin().read_to_string(&mut s).unwrap();log(path,&format!("{} {}",std::process::id(),s));if mode=="sleep"{std::thread::sleep(std::time::Duration::from_secs(20));return;}if mode=="large"{emit(&format!("{{\"value\":\"{}\"}}","x".repeat(3000)));return;}emit(&format!("{{\"value\":{}}}",value(&s,"\"arguments\":[")));}'''
rs=scratch/'endpoint.rs';rs.write_text(rust);(OUT/'endpoint.rs').write_text(rust);endpoint=scratch/'endpoint';command(['rustc','--edition=2021',rs,'-o',endpoint])
if not endpoint.exists():sys.exit(1)
script=scratch/'endpoint.py';script.write_text('import sys,json,os\nr=json.load(sys.stdin)\nwith open(sys.argv[1],"a") as f:f.write(json.dumps(r)+"\\n")\nprint(json.dumps({"value":r["arguments"][0]}))\n')
requests=[]
class Handler(http.server.BaseHTTPRequestHandler):
 def do_POST(self):
  raw=self.rfile.read(int(self.headers['Content-Length']));requests.append({'path':self.path,'requestline':self.requestline,'raw':raw.decode()})
  if self.path.startswith('/drop'):self.connection.shutdown(2);self.connection.close();return
  if self.path.startswith('/redirect'):self.send_response(302);self.send_header('Location','/target');self.send_header('Content-Length','0');self.end_headers();return
  response=json.dumps({'value':json.loads(raw)['arguments'][0]}).encode();self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(response)));self.end_headers();self.wfile.write(response)
 def log_message(self,*a):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
try:
 caps=scratch/'caps.json';caps.write_text(json.dumps({'grants':{'foreign.call':['foreign_echo']}}));registry=scratch/'registry.json';source=scratch/'wire.prm';source.write_text('module wire;task main(x:Text)->Text effects[foreign.call]{let v=foreign_echo(x);let p=checkpoint();return v;}');binary=scratch/'wire'
 base={'name':'foreign_echo','params':['Text'],'result':'Text','revision':'audit-1'};log=scratch/'calls.log'
 def config(entry,version=True):
  v={'abi':'primordial-foreign-1','entries':[dict(base,**entry)]}
  if version:v['registry']='primordial-registry-2'
  registry.write_text(json.dumps(v));return v
 config({'transport':'rust','argv':[str(endpoint),'echo',str(log)]});command([sys.executable,'-m','primordial','compile',source,'--output',binary,'--foreign-registry',registry,'--json'])
 def run(en,db,x='a🜂\n"quoted"',extra=()):return command(([binary] if en=='native' else [sys.executable,'-m','primordial','run',source])+['--inputs',json.dumps({'x':x}),'--store',db,'--run-id','run','--capabilities',caps,'--foreign-registry',registry,'--max-calls','1',*extra,'--json'],en=='native')
 def code(r):return r.get('diagnostic',{}).get('code')
 entries=[('rust',{'transport':'rust','argv':[str(endpoint),'echo',str(log)]}),('python',{'transport':'python','argv':[sys.executable,str(script),str(log)]}),('mcp',{'transport':'mcp','argv':[str(endpoint),'mcp',str(log)],'tool':'echo','parameter_names':['value']}),('http',{'transport':'http','url':f'http://127.0.0.1:{server.server_port}/a/../%62?x=%2f&y=%E9%9B%AA'})]
 for name,entry in entries:
  config(entry)
  for first,second in [('native','reference'),('reference','native')]:
   db=scratch/f'{name}-{first}.sqlite';ck(name+'/'+first+'/pause',run(first,db).get('status'),'paused');before=(log.read_text() if log.exists() else '',len(requests));ck(name+'/'+first+'/resume',run(second,db).get('result'),'a🜂\n"quoted"');ck(name+'/'+first+'/no-reinvoke',(log.read_text() if log.exists() else '',len(requests)),before)
   with sqlite3.connect(db) as c:ck(name+'/'+first+'/receipts',c.execute('select (select count(*) from g_intents),(select count(*) from g_provider_receipts)').fetchall(),[(1,1)])
   caps.write_text(json.dumps({'grants':{'foreign.call':[]}}));ck(name+'/'+first+'/revoked',code(run('native',db)),'E_PERMISSION');caps.write_text(json.dumps({'grants':{'foreign.call':['foreign_echo']}}))
 ck('exact-http-target',[r['path'] for r in requests],['/a/../%62?x=%2f&y=%E9%9B%AA']*2)
 config(entries[0][1],False);absent=scratch/'v1-native.sqlite';ck('native-v1',code(run('native',absent)),'E_FOREIGN_VERSION');ck('native-v1-no-store',absent.exists(),False)
 v1db=scratch/'v1-reference.sqlite';ck('ref-default-v1',run('reference',v1db).get('status'),'paused');config(entries[0][1]);ck('v1-v2-mismatch',code(run('native',v1db)),'E_RUN_MISMATCH')
 for mode in ['drop','redirect']:
  config({'transport':'http','url':f'http://127.0.0.1:{server.server_port}/{mode}'});db=scratch/f'{mode}.sqlite';before=len(requests);ck(mode+'/first',code(run('native',db)),'E_EFFECT_UNCERTAIN');ck(mode+'/retry',code(run('reference',db)),'E_EFFECT_UNCERTAIN');ck(mode+'/one-request',len(requests)-before,1)
 for mode in ['sleep','large']:
  config({'transport':'rust','argv':[str(endpoint),mode,str(log)],'timeout':0.2,'max_output':1000});db=scratch/f'{mode}.sqlite';before=len(log.read_text().splitlines());ck(mode+'/first',code(run('native',db)),'E_EFFECT_UNCERTAIN');ck(mode+'/retry',code(run('native',db)),'E_EFFECT_UNCERTAIN');ck(mode+'/oneprocess',len(log.read_text().splitlines())-before,1)
  if mode=='sleep':
   pid=int(log.read_text().splitlines()[-1].split()[0]);
   try:os.kill(pid,0);gone=False
   except ProcessLookupError:gone=True
   ck('timeout-reaped',gone,True)
 (OUT/'transport-wire.json').write_text(json.dumps({'http':requests,'subprocess_log':log.read_text()},indent=2))
 print(json.dumps({'checks':len(C),'failed':[x for x in C if not x['passed']],'scratch':str(scratch)}))
finally:server.shutdown();server.server_close();thread.join()
