from common import *
import random,math,struct
checker=Path(ENV['PRIMORDIAL_CARGO_TARGET_DIR'])/'debug/primordial-native-checker';rng=random.Random(9017);floats=[0.0,-0.0,2.2250738585072014e-308,1.7976931348623157e308,5e-324,1e-7,1e16]
while len(floats)<300:
 f=struct.unpack('>d',rng.getrandbits(64).to_bytes(8,'big'))[0]
 if math.isfinite(f):floats.append(f)
obj={'🜂':floats,'a':['é','e\u0301','\u0000',{'z':1,'b':2}]};text=json.dumps(obj,sort_keys=True,ensure_ascii=True,separators=(',',':'));p=OUT/'codec-independent.json';p.write_text(text);r=command([checker,p,'--canonical'],native=True);check('canonical_independent_bytes',r.get('canonical'),text);check('canonical_independent_digest',r.get('sha256'),hashlib.sha256(text.encode()).hexdigest())
# Cancellation remains terminal and does not launch an additional model call on replay.
db=TMP/'cancel-confirm.db';count=rows(db,'select count(*) from g_intents');r=run(OUT/'durable.prm',TMP/'durable','cancel',{'text':'cancel'},extra=['--store',db,'--run-id','same','--capabilities',OUT/'durable-caps.json']);check('cancel_replay_consumed',val(r),'E_CHILD_CONSUMED');check('cancel_terminal',rows(db,'select state from g_children'),[('cancelled',)]);check('cancel_no_relaunch',rows(db,'select count(*) from g_intents'),count)
# Snapshot is a product freeze check; caches excluded.
before=json.loads((OUT/'snapshot.json').read_text());after={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'language/primordial').rglob('*') if p.is_file() and '__pycache__' not in str(p)};(OUT/'snapshot-after.json').write_text(json.dumps(after,indent=2));check('product_snapshot_unchanged',after,before);check('disk_reserve',__import__('shutil').disk_usage('/private/tmp').free>=1024**3,True)
# Bind native outputs and public build receipts to actual bytes, then preserve manifest.
manifest={}
for p in TMP.iterdir():
 if p.is_file() and p.stat().st_mode&0o111:
  manifest[p.name]={'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
(OUT/'binary-manifest.json').write_text(json.dumps(manifest,indent=2));save('closing-checks')
