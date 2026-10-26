import json,pathlib,subprocess,sys,os,sqlite3
OUT=pathlib.Path(__file__).resolve().parent;ROOT=OUT.parents[2];TMP=pathlib.Path(json.loads((OUT/'results.json').read_text())['temp'])
src=TMP/'branched-model.prm';src.write_text('''module branched;
task step(n: I64) -> I64 effects [store.read,store.write,model.call,outbox.write] {
 return if n == 0 {return 0;} else {
 let a=remember(if n == 2 {return "middle";} else {return "edge";});
 let b=derive(a);let r=publish(b);return 1+step(n-1);};
}
task main() -> I64 effects [store.read,store.write,model.call,outbox.write] {return step(3);}
''')
env={'PATH':str(TMP/'bin-parallel')+os.pathsep+os.environ['PATH'],'PYTHONPATH':str(ROOT/'language')};out=[]
for label,phase,op,pending,launched in [('before-intent','after_commit','remember',False,0),('after-intent','after_intent','derive',True,0),('before-commit','before_commit','derive',True,1),('after-commit','after_commit','derive',False,1)]:
 db=TMP/('branched-'+label+'.db');log=TMP/'parallel.provider.jsonl';base=len(log.read_text().splitlines())
 cfg={'source':str(src),'db':str(db),'effects':['store.read','store.write','model.call','outbox.write'],'phase':phase,'offset':src.read_text().index(op+'(')}
 cp=TMP/('branch-cfg-'+label+'.json');cp.write_text(json.dumps(cfg))
 first=subprocess.run([sys.executable,str(TMP/'crash_driver.py'),str(cp)],env=env,cwd=TMP,capture_output=True,text=True,timeout=12)
 assert first.returncode==77,(label,first.stdout,first.stderr)
 assert len(log.read_text().splitlines())-base==launched
 resumed=subprocess.run([sys.executable,'-m','primordial','run',str(src),'--store',str(db),'--run-id','audit','--allow',','.join(cfg['effects']),'--provider','claude','--json'],env=env,cwd=TMP,text=True,capture_output=True,timeout=12)
 body=json.loads(resumed.stdout);count=len(log.read_text().splitlines())-base
 if pending:assert resumed.returncode==1 and body['diagnostic']['code']=='E_EFFECT_UNCERTAIN' and count==launched,body
 else:
  assert resumed.returncode==0 and body['result']==3 and count==3,(body,count)
  with sqlite3.connect(db) as c:
   assert c.execute('select count(*),count(distinct address) from g_outbox').fetchone()==(3,3)
  texts=[json.loads(x)['payload'] for x in log.read_text().splitlines()[base:]];assert texts==['edge','middle','edge'],texts
 out.append({'window':label,'exit':77,'resume':body,'provider_launches':count,'passed':True})
(OUT/'branched-crash-results.json').write_text(json.dumps(out,indent=2));(OUT/'branched-model.prm').write_text(src.read_text())
print(json.dumps(out,indent=2))
