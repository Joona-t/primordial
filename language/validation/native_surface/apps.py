from common import *
import re
apps=ROOT/'language/apps'; caps=apps/'fixtures/capabilities.json'
bs={n:build(apps/(n+'.prm'),n) for n in ['indexer','inventory','worker']}
def app(n,i,e='native',entry='main',db=None,rid='x'):
 return run(apps/(n+'.prm'),bs[n],entry,i,e,(['--store',db,'--run-id',rid,'--capabilities',caps] if db else [])+['--fuel','5000000'])
def doc(id,text):return rec('indexer::Document',id=id,text=text)
def indexgold(ds,qs):
 terms=[]; postings={}
 for d in ds:
  f=d['fields']
  for t in re.split('[ \t\n\r\v\f]+',f['text']):
   if not t:continue
   if t not in postings:terms.append(t);postings[t]=[]
   if f['id'] not in postings[t]:postings[t].append(f['id'])
 return union('Outcome<indexer::Index>','Ok',rec('indexer::Index',documents=ds,postings=[rec('indexer::Posting',term=t,documents=postings[t]) for t in terms],queries=[rec('indexer::QueryResult',term=t,documents=postings.get(t,[])) for t in qs]))
ds=[doc('x','a a é'),doc('y','b a')];qs=['a','b','🜂','x\u00a0y','missing'];final=[doc('x','🜂 a'),doc('z','x\u00a0y b'),doc('y','é')]
edits=[union('indexer::Edit','Upsert',final[0]),union('indexer::Edit','Delete','y'),union('indexer::Edit','Upsert',final[1]),union('indexer::Edit','Upsert',final[2])]
for i,(inp,want) in enumerate([({'documents':ds,'edits':edits,'queries':qs},indexgold(final,qs)),({'documents':[],'edits':[],'queries':['']},indexgold([],[''])),({'documents':[doc('a','')],'edits':[union('indexer::Edit','Delete','missing')],'queries':[]},union('Outcome<indexer::Index>','Err','missing document id')),({'documents':[doc('a',''),doc('a','x')],'edits':[],'queries':[]},union('Outcome<indexer::Index>','Err','document ids must be nonempty and unique'))]):
 for e in ['native','reference']:check('index_'+str(i)+e,val(app('indexer',inp,e)),want)
def inv(amount,expected,tag):return {'key':'warehouse','expected':expected,'request':union('inventory::Request',tag,*([] if tag=='Read' else [amount]))}
def snap(stock,version,op):return union('Outcome<inventory::Snapshot>','Ok',rec('inventory::Snapshot',key='warehouse',stock=stock,version=version,operation=op))
for first,second in [('native','reference'),('reference','native')]:
 db=TMP/(first+'-inventory.db')
 for rid,inp,want in [('add',inv(23,0,'Add'),snap(23,1,'add')),('reserve',inv(8,1,'Reserve'),snap(15,2,'reserve'))]:
  check(first+rid+'pause',app('inventory',inp,first,db=db,rid=rid).get('status'),'paused')
  check(first+rid+'resume',val(app('inventory',inp,second,db=db,rid=rid)),want)
  check(first+rid+'replay',val(app('inventory',inp,first,db=db,rid=rid)),want)
 check(first+'inventory_no_duplicate',rows(db,'select version,value from g_state'),[(2,'15')])
 for j,(inp,reason) in enumerate([(inv(100,2,'Reserve'),'insufficient stock'),(inv(0,2,'Add'),'quantity must be positive'),(inv(1,1,'Add'),'version conflict')]):check(first+'inv_domain'+str(j),val(app('inventory',inp,first,db=db,rid='bad'+str(j))),union('Outcome<inventory::Snapshot>','Err',reason))
 check(first+'input_changed',val(app('inventory',inv(24,0,'Add'),first,db=db,rid='add')),'E_RUN_MISMATCH')
for first,second in [('native','reference'),('reference','native')]:
 db=TMP/(first+'-worker.db')
 inp={'queue':'jobs','id':'trial','operation':'sum','payload':'-17,8,4','expected':0}
 check(first+'enqueue',val(app('worker',inp,first,'enqueue',db,'enq')),union('Outcome<I64>','Ok',0))
 check(first+'duplicate',val(app('worker',dict(inp,expected=99),second,'enqueue',db,'dup')),union('Outcome<I64>','Ok',0))
 work={'queue':'jobs','expected':1}
 check(first+'consume_pause',app('worker',work,first,db=db,rid='work').get('status'),'paused')
 check(first+'publish_pause',app('worker',work,second,db=db,rid='work').get('status'),'paused')
 result=app('worker',work,first,db=db,rid='work');receipt=val(result)['values'][0]['fields'];check(first+'work_status',receipt['status'],'complete')
 check(first+'work_replay',val(app('worker',work,second,db=db,rid='work')),val(result))
 check(first+'one_outbox',rows(db,'select count(*) from g_outbox'),[(1,)])
 check(first+'queue_version',rows(db,'select version from g_mailboxes'),[(2,)])
 check(first+'empty',val(app('worker',{'queue':'jobs','expected':2},first,db=db,rid='empty')),union('Outcome<worker::WorkReceipt>','Err','E_MAILBOX_EMPTY'))
 check(first+'message_conflict',val(app('worker',dict(inp,payload='4'),first,'enqueue',db,'conflict')),'E_MESSAGE_CONFLICT')
 check(first+'after_consume_duplicate',val(app('worker',dict(inp,expected=99),second,'enqueue',db,'dupafter')),union('Outcome<I64>','Ok',0))
 (OUT/(first+'-work-receipt.json')).write_text(json.dumps(result,indent=2))
save('app-checks')
