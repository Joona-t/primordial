import probe as p
import os,sys,json,pathlib,subprocess,threading,queue,traceback,time
O=p.O
p.save=lambda: (O/'isolation-checks.json').write_text(json.dumps(p.checks,indent=2))
manifest=[]
class Session:
 def __init__(self,label,root):
  self.label=label;self.messages=[];self.q=queue.Queue();self.received=bytearray();self.sent=bytearray();self.actions=[];self.n=10
  self.args=[sys.executable,'-m','primordial','lsp']+(['--root',str(root)] if root else [])
  self.proc=subprocess.Popen(self.args,cwd=p.R,env=p.ENV,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  def read():
   try:
    while True:
     hdr=bytearray()
     while not hdr.endswith(b'\r\n\r\n'):
      b=self.proc.stdout.read(1)
      if not b:return
      hdr+=b
     length=int(bytes(hdr).decode().split(':',1)[1].strip());body=self.proc.stdout.read(length)
     if len(body)!=length:raise RuntimeError('Truncated output frame')
     self.received.extend(hdr+body);self.q.put(json.loads(body))
   except Exception as e:self.q.put({'reader_error':repr(e)})
  self.reader=threading.Thread(target=read,daemon=True);self.reader.start();self.request('initialize',{})
 def send(self,msg):
  b=json.dumps(msg,ensure_ascii=True,separators=(',',':')).encode();raw=('Content-Length: '+str(len(b))+'\r\n\r\n').encode()+b;self.sent.extend(raw);self.proc.stdin.write(raw);self.proc.stdin.flush()
 def notify(self,msg):self.send(msg)
 def request(self,method,params):
  self.n+=1;id=self.n;start=len(self.messages);self.send(p.msg(method,params,id))
  while True:
   msg=self.q.get(timeout=10);self.messages.append(msg)
   if 'reader_error' in msg:raise RuntimeError(msg)
   if msg.get('id')==id:return msg,self.messages[start:]
 def hover(self,path,source,needle):return self.request('textDocument/hover',{'textDocument':{'uri':path.as_uri()},'position':p.pos(source,source.index(needle))})
 def change(self,path,source,version):self.notify(p.change(path,source,version))
 def open(self,path,source,version=1):self.notify(p.opening(path,source,version))
 def close_doc(self,path):self.notify(p.msg('textDocument/didClose',{'textDocument':{'uri':path.as_uri()}}))
 def action(self,what,path):self.actions.append({'action':what,'path':str(path),'after_received_messages':len(self.messages),'at_ns':time.monotonic_ns()})
 def finish(self):
  try:
   answer,_=self.request('shutdown',{});p.eq(self.label+'_shutdown',answer.get('result'),None);self.send(p.msg('exit'));self.proc.stdin.close();self.proc.wait(timeout=10);self.reader.join(timeout=2);stderr=self.proc.stderr.read().decode();p.eq(self.label+'_exit',self.proc.returncode,0);p.eq(self.label+'_stderr',stderr,'')
  finally:
   if self.proc.poll() is None:self.proc.kill();self.proc.wait()
   (O/(self.label+'-input.bin')).write_bytes(self.sent);(O/(self.label+'-output.bin')).write_bytes(self.received);(O/(self.label+'-messages.json')).write_text(json.dumps(self.messages,indent=2));(O/(self.label+'-actions.json')).write_text(json.dumps(self.actions,indent=2));manifest.append(dict(label=self.label,pid=self.proc.pid,args=self.args,exit=self.proc.returncode));(O/'isolation-processes.json').write_text(json.dumps(manifest,indent=2))

def value(response):
 result=response.get('result');return result.get('contents',{}).get('value') if isinstance(result,dict) else result

def diagnostics(messages,path):
 hits=[m['params']['diagnostics'] for m in messages if m.get('method')=='textDocument/publishDiagnostics' and m['params']['uri']==path.as_uri()]
 return hits[-1] if hits else None

def codes(messages,path):
 ds=diagnostics(messages,path);return [x['code'] for x in ds] if ds is not None else None

def logs(ms):return [m['params']['message'] for m in ms if m.get('method')=='window/logMessage']

def initial(kind):
 root=O/('initial-'+kind);root.mkdir();dep=root/'dep.prm';main=root/'main.prm';bad=root/'bad.prm'
 dep.write_text('module dep;fn value()->I64{return 5;}');source='module main;import dep;task main()->I64 effects[]{return dep::value();}';main.write_text(source)
 if kind=='directory':bad.mkdir()
 s=Session('initial-'+kind,root)
 try:
  s.open(main,source);r,_=s.hover(main,source,'dep::value');p.eq(kind+'_before',value(r),'I64')
  s.open(bad,'module bad;task main()->I64 effects[]{return 1;}');r,ms=s.hover(main,source,'dep::value');p.eq(kind+'_after',value(r),'I64');p.eq(kind+'_rejection_count',len(logs(ms)),1);p.eq(kind+'_regular_file_error','Document must be an existing regular file' in logs(ms)[0],True);p.eq(kind+'_no_collateral_diagnostic',[m for m in ms if m.get('method')=='textDocument/publishDiagnostics'],[])
  # Rejected admission has not reserved the URI or version.
  if kind=='directory':bad.rmdir()
  bad.write_text('module bad;task main()->I64 effects[]{return 1;}');s.open(bad,bad.read_text(),1);r,ms=s.hover(bad,bad.read_text(),'1');p.eq(kind+'_later_open_same_version',value(r),'I64');p.eq(kind+'_later_open_no_log',logs(ms),[])
 finally:s.finish()

def lifecycle(kind):
 root=O/('lifecycle-'+kind);root.mkdir();other=root/'other.prm';main=root/'main.prm';dep=root/'dep.prm'
 independent='module other;task main()->I64 effects[]{return 17;}';importer='module main;import dep;task main()->I64 effects[]{return dep::f();}';disk='module dep;fn f()->I64{return 7;}';overlay='module dep;fn f()->I64{return 13;}';textdisk='module dep;fn f()->Text{return "disk";}'
 other.write_text(independent);main.write_text(importer);dep.write_text(disk);s=Session('lifecycle-'+kind,root)
 try:
  s.open(other,independent);s.open(main,importer);s.open(dep,overlay);r,_=s.hover(main,importer,'dep::f');p.eq(kind+'_dependent_initial',value(r),'I64')
  dep.unlink()
  if kind=='directory':dep.mkdir()
  s.action('replace-file-with-'+kind,dep);s.change(other,independent,2);r,ms=s.hover(other,independent,'17');p.eq(kind+'_unrelated_after_invalidation',value(r),'I64');p.eq(kind+'_unrelated_clean',codes(ms,other),[]);p.eq(kind+'_invalidated_own_code',codes(ms,dep),['E_IMPORT']);p.eq(kind+'_true_importer_code',codes(ms,main),['E_IMPORT']);r,_=s.hover(main,importer,'dep::f');p.eq(kind+'_true_importer_no_help',value(r),None)
  # Restoration must reactivate retained overlay even though restored disk is incompatible.
  if kind=='directory':dep.rmdir()
  dep.write_text(textdisk);s.action('restore-incompatible-disk',dep);s.change(other,independent,3);r,ms=s.hover(main,importer,'dep::f');p.eq(kind+'_restored_uses_retained_overlay',value(r),'I64');p.eq(kind+'_restored_importer_clean',codes(ms,main),[]);p.eq(kind+'_disk_not_overwritten',dep.read_text(),textdisk)
  s.close_doc(dep);r,ms=s.hover(main,importer,'dep::f');p.eq(kind+'_close_restores_disk_type_error',codes(ms,main),['E_TYPE']);p.eq(kind+'_close_discards_typed_help',value(r),None);p.eq(kind+'_close_unrelated_clean',codes(ms,other),[])
  dep.write_text(disk);s.change(other,independent,4);r,ms=s.hover(main,importer,'dep::f');p.eq(kind+'_disk_repaired',value(r),'I64');p.eq(kind+'_disk_repaired_no_errors',codes(ms,main),[])
  # Close must also succeed directly after invalidation, clearing only that buffer.
  s.open(dep,overlay,1);s.hover(main,importer,'dep::f');dep.unlink();s.action('delete-before-close',dep);s.close_doc(dep);r,ms=s.hover(other,independent,'17');p.eq(kind+'_close_invalidated_unrelated_help',value(r),'I64');p.eq(kind+'_close_invalidated_clears_own',codes(ms,dep),[]);p.eq(kind+'_close_invalidated_importer_still_missing',codes(ms,main),['E_IMPORT'])
 finally:s.finish()

def no_root():
 folder=O/'no-root';folder.mkdir();a=folder/'a';b=folder/'b';a.mkdir();b.mkdir();pa=a/'main.prm';pb=b/'main.prm';src='module main;task main()->I64 effects[]{return 17;}';pa.write_text(src);pb.write_text(src)
 s=Session('separate-packages-no-root',None)
 try:
  s.open(pa,src);s.hover(pa,src,'17');s.open(pb,src);r,ms=s.hover(pa,src,'17');p.eq('no_root_a_help',value(r),'I64');p.eq('no_root_a_clean',codes(ms,pa),[]);p.eq('no_root_b_clean',codes(ms,pb),[]);r,_=s.hover(pb,src,'17');p.eq('no_root_b_help',value(r),'I64')
  r,_=s.request('textDocument/formatting',{'textDocument':{'uri':pa.as_uri()},'options':{}});p.eq('no_root_format',r['result'][0]['newText'],'module main;\ntask main() -> I64 effects [] {\n    return 17;\n}\n')
  pb.unlink();s.action('delete-other-package',pb);s.change(pa,src,2);r,ms=s.hover(pa,src,'17');p.eq('no_root_a_survives_other_deletion',value(r),'I64');p.eq('no_root_a_stays_clean',codes(ms,pa),[]);p.eq('no_root_b_own_error',codes(ms,pb),['E_IMPORT'])
 finally:s.finish()

def payload(kind):
 root=O/('payload-'+kind);root.mkdir();stable=root/'stable.prm';candidate=root/'candidate.prm';base='module stable;task main()->I64 effects[]{return 17;}';good='module candidate;task main()->I64 effects[]{return 23;}';stable.write_text(base);candidate.write_text(good)
 invalid='x'*1048577 if kind=='size' else good+'#\ud800' if kind=='unicode' else good
 s=Session('payload-'+kind,root)
 try:
  s.open(stable,base);s.hover(stable,base,'17');s.open(candidate,invalid,True if kind=='version' else 9);r,ms=s.hover(stable,base,'17');p.eq(kind+'_bad_open_isolated',value(r),'I64');p.eq(kind+'_bad_open_logged',len(logs(ms)),1);p.eq(kind+'_bad_open_no_publication',[x for x in ms if x.get('method')=='textDocument/publishDiagnostics'],[])
  s.open(candidate,good,1);r,ms=s.hover(candidate,good,'23');p.eq(kind+'_valid_open_version1',value(r),'I64');p.eq(kind+'_valid_open_clean',codes(ms,candidate),[])
  s.change(candidate,invalid,True if kind=='version' else 2);r,ms=s.hover(candidate,good,'23');p.eq(kind+'_bad_change_keeps_help',value(r),'I64');p.eq(kind+'_bad_change_logged',len(logs(ms)),1)
  s.change(candidate,good,2);r,ms=s.hover(candidate,good,'23');p.eq(kind+'_valid_change_version2',value(r),'I64');p.eq(kind+'_valid_change_no_log',logs(ms),[]);p.eq(kind+'_unrelated_still_clean',codes(ms,stable),[]);p.eq(kind+'_disk_preserved',candidate.read_text(),good)
 finally:s.finish()

for label,fn in [('initial-missing',lambda:initial('missing')),('initial-directory',lambda:initial('directory')),('lifecycle-delete',lambda:lifecycle('delete')),('lifecycle-directory',lambda:lifecycle('directory')),('no-root',no_root),('size',lambda:payload('size')),('unicode',lambda:payload('unicode')),('version',lambda:payload('version'))]:
 try:fn()
 except Exception as e:p.checks.append(dict(label=label+'_harness_exception',passed=False,error=repr(e),trace=traceback.format_exc()));p.save()
print(json.dumps({'count':len(p.checks),'passed':sum(x['passed'] for x in p.checks),'failed':[x for x in p.checks if not x['passed']]},indent=2))
