"""Retain actual compiled CLI/process evidence; synthetic local workloads only."""
import hashlib,json,os,platform,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
REPORT=Path(__file__).parent
OUT=ROOT/'language/out/native_r1'
OUT.mkdir(parents=True,exist_ok=True)
ENV=dict(os.environ,PYTHONPATH=str(ROOT/'language'))
STAMP=sys.argv[1] if len(sys.argv)>1 else 'final'
records=[]
def command(argv,native=False):
    proc=subprocess.run(list(map(str,argv)),cwd=ROOT,env=dict(ENV,PATH='/nonexistent') if native else ENV,capture_output=True,text=True,timeout=180)
    records.append({'argv':list(map(str,argv)),'python_unavailable_on_path':native,'returncode':proc.returncode,'stdout':proc.stdout,'stderr':proc.stderr})
    if proc.returncode:raise AssertionError(records[-1])
    return proc.stdout
source=ROOT/'language/apps/worker.prm';binary=OUT/('worker-'+STAMP)
command([sys.executable,'-m','primordial','compile',source,'--output',binary,'--emit-ir',REPORT/('worker-'+STAMP+'.pir.json'),'--emit-rust',REPORT/('worker-'+STAMP+'.rs'),'--json'])
command([sys.executable,'-m','primordial','verify',REPORT/('worker-'+STAMP+'.pir.json'),'--json'])
command(['file',binary]);command(['otool','-L',binary])
db=OUT/('worker-'+STAMP+'.sqlite');caps=ROOT/'language/apps/fixtures/capabilities.json'
def native(entry,fixture,run):return json.loads(command([binary,'--entry',entry,'--input-file',ROOT/'language/apps/fixtures'/fixture,'--store',db,'--run-id',run,'--capabilities',caps,'--json'],True))
assert native('enqueue','enqueue.json','enqueue')['status']=='complete'
assert native('main','worker.json','worker')['status']=='paused'
assert native('main','worker.json','worker')['status']=='paused'
assert native('main','worker.json','worker')['status']=='complete'
assert native('main','worker.json','worker')['status']=='complete'
inspection=json.loads(command([binary,'runtime-inspect','--store',db,'--run-id','worker','--json'],True))
from primordial.general import check_source,evaluate
from primordial.frontend import Diagnostic
try:evaluate(check_source('module main;fn f(x:I64)->I64{return f(x);} task main()->I64 effects[]{return f(0);}'))
except Diagnostic as error:reference_recursion={'code':error.code,'message':error.message,'line':error.line,'column':error.column}
report={'kind':'actual-native-final-surfaces','platform':platform.platform(),'python':platform.python_version(),'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'reference_default_recursion':reference_recursion,'records':records,'limits':['No native performance claim','System libraries remain dependencies','Registered Python foreign endpoints are explicit external dependencies','Source/IR/native correspondence remains unproved']}
(REPORT/('surface-evidence-'+STAMP+'.json')).write_text(json.dumps(report,indent=2))
print(json.dumps({'status':'passed','records':len(records),'binary':str(binary),'sha256':report['binary_sha256']}))
