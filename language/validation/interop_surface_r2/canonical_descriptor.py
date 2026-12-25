"""Additional byte-exact canonical descriptor compatibility for Rust and HTTP."""
import json,sys,pathlib,hashlib
OUT=pathlib.Path(__file__).resolve().parent;ROOT=OUT.parents[2];sys.path.insert(0,str(ROOT/'language'))
from primordial.interop import Registry
manifest=json.loads((OUT/'manifest.json').read_text());tmp=pathlib.Path(manifest['tmp']).resolve();dependency=tmp/'canonical-stable-dependency.txt';dependency.write_text('stable local fixture data')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True)
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
results=[]
for transport in ['rust','http']:
 config={'name':'foreign_canonical','params':['I64'],'result':'I64','revision':'canonical-v1','transport':transport,'dependencies':[str(dependency)]}
 if transport=='rust':config['argv']=[str(tmp/'fixture-rust'),'success',str(tmp/'canonical-rust.log')]
 else:config['url']='http://127.0.0.1:'+str(manifest['http_port'])+'/success'
 expected={k:v for k,v in config.items() if k!='dependencies'}
 expected.update(scopes={'foreign.call':'foreign_canonical'},timeout=10,max_output=65536,abi='primordial-foreign-1')
 paths={str(dependency)}
 if transport=='rust':paths.add(str(tmp/'fixture-rust'))
 else:
  expected['method']='POST';paths.add(str(pathlib.Path(sys.executable).resolve()));paths.add(str((ROOT/'language/primordial/interop_broker.py').resolve()))
 expected['files']={p:sha(p) for p in sorted(paths)}
 reg=Registry([config]);actual=reg.endpoints['foreign_canonical'].encoded;digest=hashlib.sha256(canon({'foreign_canonical':expected}).encode()).hexdigest()
 assert actual==canon(expected) and reg.identity==digest and 'path_bindings' not in json.loads(actual)
 results.append({'transport':transport,'passed':True,'kind':'independent-former-descriptor-construction, no endpoint invocation','expected_encoded':canon(expected),'actual_encoded':actual,'expected_identity':digest,'actual_identity':reg.identity})
(OUT/'canonical-descriptor-results.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
