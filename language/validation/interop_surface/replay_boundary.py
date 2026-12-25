"""Independent foreign-uncertainty and replay schema boundaries, actual CLI."""
import json,pathlib,sqlite3,subprocess,sys,os,hashlib,shutil
OUT=pathlib.Path(__file__).resolve().parent;ROOT=OUT.parents[2];TMP=pathlib.Path(json.loads((OUT/'manifest.json').read_text())['tmp']);ENV={'PATH':os.environ['PATH'],'PYTHONPATH':str(ROOT/'language')};results=[]
def call(args):
 p=subprocess.run([sys.executable,'-m','primordial',*map(str,args),'--json'],cwd=TMP,env=ENV,text=True,capture_output=True,timeout=10)
 return {'args':list(map(str,args)),'rc':p.returncode,'body':json.loads(p.stdout),'stderr':p.stderr}
def dump(path):
 with sqlite3.connect(path) as c:return '\n'.join(c.iterdump())
for t in ['python','rust','mcp','http']:
 db=TMP/(t+'-crash-after-response.db')
 with sqlite3.connect(db) as c:intent=json.loads(c.execute('select identity from g_intents').fetchone()[0])
 text='operator cannot turn foreign data into a model artifact';receipt={'receipt_id':'independent-'+t,'intent':intent,'text':text,'evidence':{'kind':'operator-observation','authority':'local auditor','statement':'synthetic observation','observed_output_sha256':hashlib.sha256(text.encode()).hexdigest()}}
 path=TMP/(t+'-foreign-receipt.json');path.write_text(json.dumps(receipt));before=dump(db)
 r=call(['reconcile','--store',db,'--run-id','same','--address',intent['address'],'--receipt',path,'--attest'])
 assert r['rc']==1 and r['body']['diagnostic']['code']=='E_RECONCILE_UNSUPPORTED' and dump(db)==before,r
 results.append({'transport':t,'check':'foreign-attestation-cannot-promote-or-clear-uncertainty','passed':True,'response':r})
 original=TMP/(t+'-success.db');corrupt=TMP/(t+'-corrupt-replay.db');shutil.copy2(original,corrupt)
 with sqlite3.connect(corrupt) as c:c.execute("update g_events set result=? where op='foreign_apply'",(json.dumps({'$opaque':'Artifact<Text>','id':'sha256:'+'0'*64}),))
 before=dump(corrupt);r=call(['run',TMP/'main.prm','--store',corrupt,'--run-id','same','--foreign-registry',TMP/(t+'-success.registry.json'),'--capabilities',TMP/'caps.json','--inputs','{"x":21}'])
 assert r['rc']==1 and r['body']['diagnostic']['code']=='E_FOREIGN_VALUE' and dump(corrupt)==before,r
 results.append({'transport':t,'check':'forged-cached-value-rejected','passed':True,'response':r})
(OUT/'replay-boundary-results.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
