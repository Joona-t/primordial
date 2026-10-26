import probe as p
import json,shutil,subprocess,pathlib
O=p.O
p.save=lambda: ((O/'boundary-commands.json').write_text(json.dumps(p.commands,indent=2)),(O/'boundary-results.json').write_text(json.dumps(p.checks,indent=2)))
# Missing evidence must fail at actual receive before consuming the message.
db=p.fresh('worker_missing');p.enqueue('missing_enqueue',db,'missing','4,9');ref=p.query(db,'select artifact from g_messages')[0][0];p.mutate(db,'delete from artifacts where id=?',(ref,))
p.cli('missing_receive','worker',{'queue':'jobs','expected':1},db,'work',code='E_SOURCE_MISSING');p.eq('missing_unconsumed',p.query(db,'select consumed from g_messages'),[[0]]);p.eq('missing_no_outbox',p.outbox(db),[])
# Exact same application and imported helper bytes, but a copied host-selected root.
pkg=O/'copied_apps';pkg.mkdir();shutil.copytree(p.AP/'fixtures',pkg/'fixtures')
for f in p.AP.glob('*.prm'):shutil.copy2(f,pkg/f.name)
db=p.fresh('inventory_source_change');source=pkg/'inventory.prm';inputs={'key':'warehouse','expected':0,'request':p.req('Add',6)}
p.cli('source_initial',source,inputs,db,'app');helper=pkg/'apputil.prm';original=helper.read_bytes();helper.write_bytes(original+b'\n# independently edited dependency\n')
p.cli('source_changed',source,inputs,db,'app',code='E_RUN_MISMATCH');p.eq('source_changed_no_write',p.snap(db),[['6',1]])
helper.write_bytes(original);x,_=p.finish('source_restored',source,inputs,db,'app');p.eq('source_restored_result',x,p.ok('inventory::Snapshot',p.rec('inventory::Snapshot',key='warehouse',stock=6,version=1,operation='add')));p.eq('source_restored_once',p.query(db,"select count(*) from g_events where op='state_put'"),[[1]])
# Revalidate baseline compatibility on a preserved independently produced 5e709ec fixture.
old=p.R/'language/validation/runtime_surface_r2';db=p.fresh('baseline_current');shutil.copy2(old/'baseline-prechange.sqlite',db)
run=p.query(db,'select id from runs')[0][0] if p.query(db,"select name from sqlite_master where type='table' and name='runs'") else None
source=old/'baseline-source.prm'
args=[p.sys.executable,'-m','primordial','run',str(source),'--store',str(db),'--run-id',run,'--allow','store.write,store.read,outbox.write','--json']
for i in range(2):
 r=subprocess.run(args,cwd=p.R,env=p.ENV,capture_output=True,text=True);p.commands.append(dict(label='baseline_current_'+str(i),args=args,exit=r.returncode,stdout=r.stdout,stderr=r.stderr));p.eq('baseline_current_exit_'+str(i),r.returncode,0)
p.eq('baseline_one_publication',p.query(db,'select count(*) from outbox'),[[1]])
p.save();print(json.dumps({'checks':len(p.checks),'passed':sum(x['passed'] for x in p.checks),'failed':[x for x in p.checks if not x['passed']]},indent=2))
