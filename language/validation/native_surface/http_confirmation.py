from common import *
import threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
seen=[]
class Handler(BaseHTTPRequestHandler):
 def do_POST(self):
  seen.append(self.requestline.split(' ')[1]);r=json.loads(self.rfile.read(int(self.headers['Content-Length'])));body=json.dumps({'value':'echo:'+r['arguments'][0]}).encode();self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
 def log_message(self,*a):pass
server=ThreadingHTTPServer(('127.0.0.1',0),Handler);t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
reg=OUT/'http-confirm-registry.json';entry={'name':'foreign_transform','params':['Text'],'result':'Text','revision':'independent-1','transport':'http','url':f'http://127.0.0.1:{server.server_port}/x/../z/%2F?x=%2f&x=2'};reg.write_text(json.dumps({'abi':'primordial-foreign-1','registry':'primordial-registry-2','entries':[entry]}));caps=OUT/'foreign-caps.json'
try:
 for first,second in [('native','reference'),('reference','native')]:
  db=TMP/('http-confirm-'+first+'.db');args=['--store',db,'--run-id','same','--foreign-registry',reg,'--capabilities',caps,'--max-calls','1'];src=OUT/'foreign.prm';b=TMP/'foreign';inp={'text':'é🜂 independent'}
  check(first+'http_pause',run(src,b,'main',inp,first,args).get('status'),'paused');check(first+'http_resume',val(run(src,b,'main',inp,second,args)),'echo:é🜂 independent');check(first+'http_replay',val(run(src,b,'main',inp,first,args)),'echo:é🜂 independent');check(first+'http_once',rows(db,'select count(*) from g_provider_receipts'),[(1,)]);check(first+'http_intent_once',rows(db,'select count(*) from g_intents'),[(1,)])
 check('exact_uri_no_retries',seen,['/x/../z/%2F?x=%2f&x=2']*2)
finally:server.shutdown();server.server_close();t.join();(OUT/'http-confirm-observations.json').write_text(json.dumps(seen));save('http-confirm-checks')
