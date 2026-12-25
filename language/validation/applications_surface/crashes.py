import json,os,sys,subprocess,time,traceback,pathlib
import probe as p
O=p.O
# Separate output files, preserving the public-CLI primary audit records.
def save():
 (O/'crash-commands.json').write_text(json.dumps(p.commands,indent=2));(O/'crash-results.json').write_text(json.dumps(p.checks,indent=2))
p.save=save

def child(label,app,db,run,inputs,mode,op='',phase='',gate=''):
 args=[sys.executable,str(O/'fault_runner.py'),str(p.AP/(app+'.prm')),str(db),run,json.dumps(inputs),mode,op,phase,str(gate)]
 proc=subprocess.Popen(args,cwd=p.R,env=p.ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 return label,args,proc

def collect(item,expected=None):
 label,args,proc=item
 try:stdout,stderr=proc.communicate(timeout=25)
 except subprocess.TimeoutExpired:proc.kill();stdout,stderr=proc.communicate()
 p.commands.append(dict(label=label,args=args,pid=proc.pid,exit=proc.returncode,stdout=stdout,stderr=stderr));save()
 if expected is not None:p.eq(label+'_exit',proc.returncode,expected)
 try:return json.loads(stdout)
 except Exception:return {}

def waitfiles(folder,n):
 deadline=time.monotonic()+15
 while len(list(folder.glob('*.ready')))<n:
  if time.monotonic()>deadline:raise RuntimeError('missing process barrier')
  time.sleep(.01)

def crash_cases():
 for app,op in [('inventory','state_put'),('worker','mailbox_receive'),('worker','publish')]:
  for phase,exitcode in [('before_commit',71),('after_commit',72)]:
   label=op+'_'+phase;db=p.fresh('crash_'+label);gate=O/(label+'.death.json')
   if app=='inventory':inputs={'key':'warehouse','expected':0,'request':p.req('Add',23)}
   else:
    p.enqueue('crash_enqueue_'+label,db,'crash-job','17,-4,8')
    inputs={'queue':'jobs','expected':1}
    if op=='publish':p.cli('crash_preconsume_'+label,'worker',inputs,db,'work')
   collect(child(label,app,db,'work',inputs,'crash',op,phase,gate),exitcode)
   p.eq(label+'_death_marker',gate.exists(),True)
   if op=='state_put':p.eq(label+'_durability',p.snap(db),[] if phase=='before_commit' else [['23',1]])
   elif op=='mailbox_receive':p.eq(label+'_durability',p.query(db,'select consumed from g_messages'),[[0 if phase=='before_commit' else 1]])
   else:p.eq(label+'_durability',p.outbox(db),[] if phase=='before_commit' else [['crash-job:21']])
   result,_=p.finish('resume_'+label,app,inputs,db,'work');again,_=p.finish('replay_'+label,app,inputs,db,'work');p.eq(label+'_same_result',again,result)
   p.eq(label+'_committed_once',p.query(db,'select count(*) from g_events where op=?',(op,)),[[1]])
   if app=='inventory':p.eq(label+'_final',p.snap(db),[['23',1]])
   else:
    p.eq(label+'_outbox_once',p.outbox(db),[['crash-job:21']]);p.eq(label+'_receive_once',p.query(db,"select count(*) from g_events where op='mailbox_receive'"),[[1]])

def races():
 db=p.fresh('inventory_cas');gate=O/'cas-gates';gate.mkdir()
 # Establish schema before launching independent contenders, with a read-only request.
 p.finish('cas_initial','inventory',{'key':'warehouse','expected':0,'request':p.req('Read')},db,'initial')
 items=[child('cas_'+str(n),'inventory',db,'racer'+str(n),{'key':'warehouse','expected':0,'request':p.req('Add',n)},'cas',gate=gate) for n in (11,29)]
 try:
  waitfiles(gate,2);gate.joinpath('release').write_text('go');outs=[collect(x) for x in items]
 finally:
  for _,_,proc in items:
   if proc.poll() is None:proc.kill();proc.wait()
 p.eq('cas_one_paused',sum(x.get('status')=='paused' for x in outs),1);p.eq('cas_one_conflict',sum(x.get('diagnostic',{}).get('code')=='E_VERSION_CONFLICT' for x in outs),1)
 p.eq('cas_version_once',[r[1] for r in p.snap(db)],[1]);p.eq('cas_one_write',p.query(db,"select count(*) from g_events where op='state_put'"),[[1]])
 winner=next(n for n,x in zip((11,29),outs) if x.get('status')=='paused');p.eq('cas_winner_value',p.snap(db),[[str(winner),1]])
 p.finish('cas_finish','inventory',{'key':'warehouse','expected':0,'request':p.req('Add',winner)},db,'racer'+str(winner))
 db=p.fresh('inventory_read_race');gate=O/'read-gates';gate.mkdir()
 item=child('version_before_data','inventory',db,'reader',{'key':'warehouse','expected':0,'request':p.req('Read')},'read_race',gate=gate)
 try:
  waitfiles(gate,1);p.finish('race_write','inventory',{'key':'warehouse','expected':0,'request':p.req('Add',31)},db,'writer');gate.joinpath('release').write_text('go');out=collect(item,0)
 finally:
  if item[2].poll() is None:item[2].kill();item[2].wait()
 p.eq('read_race_explicit',out.get('result'),p.err('inventory::Snapshot','state changed while reading'));p.eq('read_race_state',p.snap(db),[['31',1]])

if __name__=='__main__':
 for name,fn in [('deaths',crash_cases),('races',races)]:
  try:fn()
  except Exception as e:p.checks.append(dict(label=name+'_harness_exception',passed=False,error=repr(e),trace=traceback.format_exc()));save()
 print(json.dumps({'checks':len(p.checks),'passed':sum(x['passed'] for x in p.checks),'failures':[x for x in p.checks if not x['passed']]},indent=2))
