import json,pathlib,subprocess,os,sys,sqlite3
OUT=pathlib.Path(__file__).resolve().parent;ROOT=OUT.parents[2];TMP=pathlib.Path(json.loads((OUT/'results.json').read_text())['temp'])
env={'PATH':str(TMP/'bin-parallel')+os.pathsep+os.environ['PATH'],'PYTHONPATH':str(ROOT/'language')};effects=['store.read','store.write','model.call','task.spawn','task.join']
source=TMP/'single-child.prm';log=TMP/'parallel.provider.jsonl';results=[]
def launch(name,grants,calls):
 cfg={'source':str(source),'db':str(TMP/(name+'.db')),'effects':effects,'calls':calls}
 if grants is not None:cfg['child_grants']=grants
 path=TMP/('impact-'+name+'.json');path.write_text(json.dumps(cfg))
 p=subprocess.run([sys.executable,str(TMP/'crash_driver.py'),str(path)],cwd=TMP,env=env,text=True,capture_output=True,timeout=10)
 return {'rc':p.returncode,'body':json.loads(p.stdout),'stderr':p.stderr}
for name,grants,calls,code in [('failed-permission',{'store.read':['default'],'store.write':['default']},100,'E_PERMISSION'),('failed-budget',None,0,'E_BUDGET')]:
 before=len(log.read_text().splitlines());first=launch(name,grants,calls);replay=launch(name,None,100);after=len(log.read_text().splitlines())
 assert first['rc']==replay['rc']==0 and first['body']['result']['values']==replay['body']['result']['values']==[code],(first,replay)
 assert before==after,(before,after)
 with sqlite3.connect(TMP/(name+'.db')) as c:assert c.execute('select count(*) from g_intents').fetchone()[0]==0
 results.append({'case':name,'first':first,'replay_with_full_grants_and_budget':replay,'new_provider_launches':after-before,'passed':True})
single=TMP/'double-await.prm';single.write_text('module consumption; task main() -> Outcome<Artifact<Text>> effects ['+','.join(effects)+'] {let a=remember("single consumption");let x=spawn_derive(a);let first=await_derive(x);return await_derive(x);}')
db=TMP/'double-await.db';args=[sys.executable,'-m','primordial','run',str(single),'--store',str(db),'--run-id','same','--allow',','.join(effects),'--provider','claude','--json'];before=len(log.read_text().splitlines());attempts=[]
for _ in range(2):
 p=subprocess.run(args,cwd=TMP,env=env,text=True,capture_output=True,timeout=10);body=json.loads(p.stdout);assert p.returncode==1 and body['diagnostic']['code']=='E_CHILD_CONSUMED',body;attempts.append(body)
after=len(log.read_text().splitlines());assert after-before==1
results.append({'case':'double-await-on-initial-and-replay','attempts':attempts,'provider_launches':after-before,'passed':True})
observation=json.loads((OUT/'child-replay-observation.json').read_text());r=observation['replay_narrowed'];assert r[0]==1 and r[1]['diagnostic']['code']=='E_PERMISSION',r
results.append({'case':'exact-R1-replay-rejection','replay':r,'passed':True})
(OUT/'repair-impact-results.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
