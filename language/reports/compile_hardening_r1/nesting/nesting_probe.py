import json, subprocess, sys, tempfile, os
from pathlib import Path
REPO=Path('~/Documents/primordial')
def program(shape,n):
    if shape=='paren': body='('*n+'1'+')'*n
    elif shape=='list': body='['*n+'1'+']'*n+''.join('[0]' for _ in range(n))
    elif shape=='neg': body='-('*n+'1'+')'*n
    elif shape=='not': body='!'*n+'true'
    elif shape=='call': body='f('*n+'1'+')'*n
    elif shape=='if': body=''.join('if true {return ' for _ in range(n))+'1'+''.join(';} else {return 0;}' for _ in range(n))
    typ='Bool' if shape=='not' else 'I64'
    return 'module main;\nfn f(x:I64)->I64{return x;}\ntask main()->'+typ+' effects[]{return '+body+';}\n'
def check(py,shape,n,cmd='check'):
    with tempfile.TemporaryDirectory(dir='/private/tmp/compile_hardening_r1') as td:
        p=Path(td)/'main.prm';p.write_text(program(shape,n))
        env={k:v for k,v in os.environ.items() if k not in {'PYTHONPATH'}};env['PYTHONPATH']=str(REPO/'language')
        args=[py,'-m','primordial',cmd,str(p),'--json']
        if cmd=='run': args+=['--fuel','10000000']
        if cmd=='compile': args+=['--output',str(Path(td)/'bin')]
        if cmd in {'verify_ir'}:
            args=[py,'-m','primordial','compile',str(p),'--json','--output',str(Path(td)/'bin'),'--emit-ir',str(Path(td)/'ir.json')]
        r=subprocess.run(args,capture_output=True,text=True,cwd=REPO,env=env)
        try: out=json.loads(r.stdout)
        except Exception: return ('CRASH',r.stderr[-300:])
        if 'diagnostic' in out: return (out['diagnostic']['code'],out['diagnostic']['message'])
        return ('ok',out.get('status'))
pys=['~/.local/bin/python3.11',str(REPO/'.venv/bin/python')]
shapes=sys.argv[1].split(',') if len(sys.argv)>1 else ['paren','list','neg','not','call','if']
depths=[int(x) for x in sys.argv[2].split(',')] if len(sys.argv)>2 else [100,200,256,257,300,400,480,490,500,600]
cmd=sys.argv[3] if len(sys.argv)>3 else 'check'
for shape in shapes:
    for py in (pys[:1] if cmd=='compile' else pys):
        row=[]
        for n in depths:
            row.append((n,check(py,shape,n,cmd)))
        print(shape,py.split('/')[-3] if '.venv' in py else '3.11',row,flush=True)
