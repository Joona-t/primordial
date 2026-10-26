from common import *
import copy
s=OUT/'durable.prm';s.write_text('''module durable;
task main(text:Text)->Text effects[store.read,store.write,model.call,outbox.write]{let a=remember(text);let one=checkpoint();let b=derive(a);let c=compact(b);let d=recover(c);let pub=publish(b);let two=checkpoint();return match d{Ok(v)=>artifact_text(v),Err(e)=>e};}
task write(key:Text,text:Text,expected:I64)->I64 effects[state.write]{return state_put(key,text,expected);}
task child(text:Text)->Outcome<Artifact<Text>> effects[store.read,store.write,model.call,task.spawn,task.join]{let a=remember(text);let c=spawn_derive(a);let result=await_derive(c);let pause=checkpoint();return result;}
task cancel(text:Text)->Outcome<Artifact<Text>> effects[store.read,store.write,model.call,task.spawn,task.join,task.cancel]{let a=remember(text);let c=spawn_derive(a);let cancelled=cancel_child(c);return await_derive(c);}
task unjoined(text:Text)->Unit effects[store.read,store.write,model.call,task.spawn]{let a=remember(text);let c=spawn_derive(a);return checkpoint();}
task file(path:Text)->Outcome<Text> effects[file.read]{return read_text(path);}
''')
b=build(s,'durable'); effects=['store.read','store.write','model.call','outbox.write','state.read','state.write','task.spawn','task.join','task.cancel','file.read']
caps=OUT/'durable-caps.json'; grants={e:['*'] for e in effects};caps.write_text(json.dumps({'grants':grants,'root':str(TMP),'files':{'local':'data.txt'}}));(TMP/'data.txt').write_text('safe é🜂')
def call(db,entry='main',inp=None,engine='native',rid='same',extra=()):return run(s,b,entry,{'text':'ab🜂'*100} if inp is None else inp,engine,['--store',db,'--run-id',rid,'--capabilities',caps]+list(extra))
for first,second in [('native','reference'),('reference','native')]:
 db=TMP/('durable-'+first+'.db');check(first+'start',call(db,engine=first).get('status'),'paused');check(first+'effect',call(db,engine=second).get('status'),'paused');check(first+'finish',val(call(db,engine=first)),('ab🜂'*100)[:240]);check(first+'replay',val(call(db,engine=second)),('ab🜂'*100)[:240]);check(first+'once',rows(db,'select count(*) from g_intents'),[(1,)]);check(first+'publication',rows(db,'select count(*) from g_outbox'),[(1,)])
 before=rows(db,'select * from g_events');check(first+'identity_change',val(call(db,inp={'text':'changed'})),'E_RUN_MISMATCH');check(first+'unchanged_events',rows(db,'select * from g_events'),before)
 caps.write_text(json.dumps({'grants':{e:['*'] for e in effects if e!='store.read'}}));check(first+'revoked_cached',val(call(db)),'E_PERMISSION');check(first+'revoked_no_events',rows(db,'select * from g_events'),before);caps.write_text(json.dumps({'grants':grants,'root':str(TMP),'files':{'local':'data.txt'}}))
# Actual native process exits at before/after atomic local publish, then opposite-engine recovery.
def address(op):return 'entry:durable::main/durable:'+str(s.read_text().index(op+'('))+':0'
for phase in ['before_commit','after_commit']:
 db=TMP/('atomic-'+phase+'.db');check(phase+'initial',call(db).get('status'),'paused');f=OUT/(phase+'.json');f.write_text(json.dumps({'phase':phase,'address':address('publish'),'exit_code':77}));crash=call(db,extra=['--fault-config',f]);check(phase+'actual_exit',crash.get('rc'),77);check(phase+'outbox_before_recovery',rows(db,'select count(*) from g_outbox'),[(0 if phase=='before_commit' else 1,)])
 check(phase+'resume_pause',call(db,engine='reference').get('status'),'paused');check(phase+'resume_result',val(call(db)),('ab🜂'*100)[:240]);check(phase+'one_final_outbox',rows(db,'select count(*) from g_outbox'),[(1,)])
for phase in ['after_intent','after_response']:
 db=TMP/('uncertain-'+phase+'.db');call(db);f=OUT/(phase+'.json');f.write_text(json.dumps({'phase':phase,'address':address('derive'),'exit_code':78}));check(phase+'exit',call(db,extra=['--fault-config',f]).get('rc'),78)
 for engine in ['native','reference']:check(phase+engine+'uncertain',val(call(db,engine=engine)),'E_EFFECT_UNCERTAIN')
 check(phase+'one_intent',rows(db,'select count(*) from g_intents'),[(1,)]);check(phase+'no_outbox',rows(db,'select count(*) from g_outbox'),[(0,)])
 inspection=command([b,'inspect','--store',db,'--run-id','same'],native=True);(OUT/(phase+'-inspection.json')).write_text(json.dumps(inspection,indent=2))
# Corrupt parent evidence after derived publication: full ancestors must be checked.
db=TMP/'durable-native.db'
with sqlite3.connect(db) as c:
 schema=c.execute('pragma table_info(artifacts)').fetchall();(OUT/'artifact-schema.json').write_text(json.dumps(schema));c.execute("update artifacts set content='corrupt' where kind='source'") if any(x[1]=='kind' for x in schema) else None
# Choose exact original source artifact by bytes after inspecting available row schema below.
check('file_allowed',val(call(TMP/'file.db','file',{'path':'local'},rid='file')),union('Outcome<Text>','Ok','safe é🜂'))
check('file_denied',val(call(TMP/'filedeny.db','file',{'path':'not-registered'},rid='file')), 'E_PERMISSION')
empty=OUT/'empty-child-grants.json';empty.write_text('{}')
db=TMP/'child-success.db';check('child_initial',call(db,'child',{'text':'child-evidence'}).get('status'),'paused');check('child_revoked_cached',val(call(db,'child',{'text':'child-evidence'},extra=['--child-grants',empty])),'E_PERMISSION');check('child_restored',val(call(db,'child',{'text':'child-evidence'},engine='reference'))['tag'],'Ok')
db=TMP/'child-denied.db';check('child_denied_pause',call(db,'child',{'text':'denied'},extra=['--child-grants',empty]).get('status'),'paused');check('child_terminal_denial',val(call(db,'child',{'text':'denied'})),union('Outcome<Artifact<Text>>','Err','E_PERMISSION'));check('child_denied_no_calls',rows(db,'select count(*) from g_intents'),[(0,)])
check('child_cancelled',val(call(TMP/'child-cancel.db','cancel',{'text':'cancel'})),union('Outcome<Artifact<Text>>','Err','E_CANCELLED'))
check('unjoined_cleanup',call(TMP/'unjoined.db','unjoined',{'text':'unused'}).get('status'),'paused')
check('large_cli_budget',call(TMP/'large.db','child',{'text':'large'},extra=['--max-calls',str(2**100),'--max-output-bytes',str(2**100)]).get('status'),'paused');check('large_cross_replay',val(call(TMP/'large.db','child',{'text':'large'},engine='reference'))['tag'],'Ok')
no=TMP/'huge-deadline.db';check('host_deadline',val(call(no,extra=['--timeout','1e300'])),'E_BUDGET');check('host_deadline_no_store',no.exists(),False)
save('durable-checks')
