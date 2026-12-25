import os,sys,json,pathlib,subprocess,tempfile,sqlite3,re
OUT=pathlib.Path(__file__).parent;ROOT=OUT.parents[2];os.environ['PYTHONPATH']=str(ROOT/'language');os.environ['PRIMORDIAL_CARGO_TARGET_DIR']='/private/tmp/primordial-native-readiness/target'
scratch=pathlib.Path(tempfile.mkdtemp(prefix='native-scrutiny-apps-',dir='/private/tmp'));(OUT/'apps-scratch.txt').write_text(str(scratch));C=[];R=[]
def save():(OUT/'apps-results.json').write_text(json.dumps({'checks':C,'commands':R},indent=2))
def ck(n,g,w):C.append({'name':n,'passed':g==w,'got':g,'expected':w});save()
def cmd(a,native=False):
 p=subprocess.run(list(map(str,a)),text=True,capture_output=True,timeout=180,env={**os.environ,**({'PATH':'/nonexistent'} if native else {})});R.append({'argv':list(map(str,a)),'rc':p.returncode,'stdout':p.stdout,'stderr':p.stderr});save();return json.loads(p.stdout)
for name in ['indexer','inventory','worker']:cmd([sys.executable,'-m','primordial','compile',ROOT/f'language/apps/{name}.prm','--root',ROOT/'language/apps','--output',scratch/name,'--json'])
def rec(t,**fields):return {'$type':t,'fields':fields}
def tag(t,n,*v):return {'$type':t,'tag':n,'values':list(v)}
def run(name,en,inputs,entry='main',db=None,rid='r'):
 args=([scratch/name] if en=='native' else [sys.executable,'-m','primordial','run',ROOT/f'language/apps/{name}.prm','--root',ROOT/'language/apps'])+['--entry',entry,'--inputs',json.dumps(inputs),'--fuel','1000000','--json']
 if db:args+=['--store',db,'--run-id',rid,'--capabilities',scratch/'caps.json']
 return cmd(args,en=='native')
for docs,edits,queries in [([],[],['x','']),([('a','red red\tblue'),('b','blue\u00a0green 🜂'),('c','é red')],[('up','a','new blue'),('del','c',''),('up','d','new\r\n🜂')],['new','blue','blue\u00a0green','🜂','RED']),([('d'+str(i),'x '+str(i)) for i in range(33)],[],['0','32','x'])]:
 ds=[rec('indexer::Document',id=i,text=t) for i,t in docs];es=[tag('indexer::Edit','Upsert',rec('indexer::Document',id=i,text=t)) if k=='up' else tag('indexer::Edit','Delete',i) for k,i,t in edits]
 changed=dict(docs)
 for k,i,t in edits:
  if k=='del':del changed[i]
  else:changed[i]=t
 postings={}
 for i,t in changed.items():
  for word in dict.fromkeys(w for w in re.split('[ \t\r\n\v\f]+',t) if w):postings.setdefault(word,[]).append(i)
 expected=tag('Outcome<indexer::Index>','Ok',rec('indexer::Index',documents=[rec('indexer::Document',id=i,text=t) for i,t in changed.items()],postings=[rec('indexer::Posting',term=t,documents=ids) for t,ids in postings.items()],queries=[rec('indexer::QueryResult',term=q,documents=postings.get(q,[])) for q in queries]))
 for en in ['native','reference']:ck('indexer/'+en+'/'+str(len(docs)),run('indexer',en,{'documents':ds,'edits':es,'queries':queries}).get('value'),expected)
for ds,es,reason in [([rec('indexer::Document',id='',text='')],[],'document ids must be nonempty and unique'),([],[tag('indexer::Edit','Delete','absent')],'missing document id')]:
 for en in ['native','reference']:ck('indexer-negative/'+en+reason,run('indexer',en,{'documents':ds,'edits':es,'queries':[]}).get('value'),tag('Outcome<indexer::Index>','Err',reason))
effects=['state.read','state.write','store.read','store.write','mailbox.send','mailbox.receive','mailbox.read','outbox.write'];(scratch/'caps.json').write_text(json.dumps({'grants':{e:['*'] for e in effects},'mailboxes':{'jobs':2}}))
for first,second in [('native','reference'),('reference','native')]:
 db=scratch/f'inventory-{first}.sqlite'
 for rid,op,n,v,stock in [('add','Add',11,0,11),('reserve','Reserve',4,1,7)]:
  inp={'key':'sku🜂','expected':v,'request':tag('inventory::Request',op,n)};ck(first+rid+'/pause',run('inventory',first,inp,db=db,rid=rid).get('status'),'paused');ck(first+rid+'/result',run('inventory',second,inp,db=db,rid=rid).get('result'),tag('Outcome<inventory::Snapshot>','Ok',rec('inventory::Snapshot',key='sku🜂',stock=stock,version=v+1,operation=op.lower())))
 with sqlite3.connect(db) as c:ck(first+'/inventory-state',c.execute('select value,version from g_state').fetchall(),[('7',2)])
 inp={'key':'sku🜂','expected':2,'request':tag('inventory::Request','Reserve',8)};ck(first+'/insufficient',run('inventory',first,inp,db=db,rid='fail').get('result'),tag('Outcome<inventory::Snapshot>','Err','insufficient stock'))
 db=scratch/f'worker-{first}.sqlite';inp={'queue':'jobs','id':'j🜂','operation':'sum','payload':'-7 3 20','expected':0};ck(first+'/enqueue',run('worker',first,inp,'enqueue',db,'enqueue').get('result'),tag('Outcome<I64>','Ok',0));inp={'queue':'jobs','expected':1}
 ck(first+'/receivepause',run('worker',first,inp,db=db).get('status'),'paused');ck(first+'/publishpause',run('worker',second,inp,db=db).get('status'),'paused');r=run('worker',first,inp,db=db).get('result');ck(first+'/jobstatus',(r['tag'],r['values'][0]['fields']['job'],r['values'][0]['fields']['status']),('Ok','j🜂','complete'))
 ck(first+'/replay',run('worker',second,inp,db=db).get('result'),r)
 with sqlite3.connect(db) as c:
  ck(first+'/published',c.execute('select text from g_outbox').fetchall(),[('j🜂:16',)]);ck(first+'/oneconsume',c.execute('select consumed from g_messages').fetchall(),[(1,)])
print(json.dumps({'checks':len(C),'failed':[c for c in C if not c['passed']]}))
