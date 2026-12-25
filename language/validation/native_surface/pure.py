from common import *
import itertools,copy
src=OUT/'main.prm'
src.write_text('''module main;
import boxes;
record Pair { a:I64,b:I64 }
fn sum(xs:List<I64>)->I64{return match xs{[]=>0,[h,..t]=>h+sum(t)};}
fn expand<T>(x:T)->I64{return expand<List<T>>([x]);}
fn first(a:I64,b:I64)->I64{return a;}
task main(xs:List<I64>)->I64 effects[]{return sum(xs);}
task math(a:I64,b:I64)->List<I64> effects[]{return [a+b,a-b,a*b,a/b,a%b];}
task div(a:I64,b:I64)->I64 effects[]{return a/b;}
task rem(a:I64,b:I64)->I64 effects[]{return a%b;}
task neg(a:I64)->I64 effects[]{return -a;}
task fields()->Pair effects[]{return Pair{b:1/0,a:9223372036854775807+1};}
task arguments()->I64 effects[]{return first(9223372036854775807+1,1/0);}
task nested(x:I64,choose:Bool)->I64 effects[]{let v=boxes::Wrap<I64>(boxes::Box<I64>{item:x});return match v{boxes::Wrap(b)=>if choose{return b.item;}else{return 0;},boxes::None()=>1};}
task text(s:Text)->List<Text> effects[]{return [i64_text(text_len(s)),text_join(text_split(s,"|"),":"),text_concat(s,"🜂")];}
task ordertext(a:Text,b:Text)->Bool effects[]{return a<b;}
task short(flag:Bool)->Bool effects[]{return flag && (true || 1/0==0);}
task bounds(xs:List<I64>,n:I64)->I64 effects[]{return xs[n];}
task ops(xs:List<I64>)->Outcome<I64> effects[]{return list_get<I64>(list_concat<I64>(xs,list_push<I64>([],19)),list_len<I64>(xs));}
task parse(s:Text)->Outcome<I64> effects[]{return parse_i64(s);}
task grow()->I64 effects[]{return expand<I64>(3);}
task unicode()->I64 effects[]{let s="🜂é";return 4/0;}
task join(a:State,b:State)->State effects[]{return state_join(a,b);}
task available(a:State)->Bool effects[]{return state_available(a);}
task opaque(a:List<Artifact<Text>>)->I64 effects[]{return 1;}
''')
(OUT/'boxes.prm').write_text('module boxes;record Box<T>{item:T} union Choice<T>{Wrap(Box<T>),None()}')
bin=build(src,'pure')
for args in [['/usr/bin/file',bin],['/usr/bin/otool','-L',bin]]:command(args)
generated=(OUT/'pure.rs').read_text();check('generated_direct_functions','fn f_' in generated,True);check('no_python_launcher','python' in generated.lower(),False);check('no_ast_eval','eval_node' in generated,False)
cases=[('main',{'xs':x},sum(x)) for x in [[],[37,-5,8],[-9,-11],list(range(30))]]
cases += [('math',{'a':a,'b':b},[a+b,a-b,a*b,(-1 if (a<0)!=(b<0) else 1)*(abs(a)//abs(b)),a-((-1 if (a<0)!=(b<0) else 1)*(abs(a)//abs(b)))*b]) for a,b in [(-17,5),(17,-5),(-17,-5),(0,8),(123,11)]]
cases += [('nested',{'x':x,'choose':b},x if b else 0) for x in [-81,0,917] for b in [True,False]]
cases += [('text',{'s':s},[str(len(s)),s.replace('|',':'),s+'🜂']) for s in ['', 'é|🜂|A','a\u0301|é']]
cases += [('short',{'flag':b},b) for b in [True,False]]+[('ordertext',{'a':'🜂','b':'𐀀'},True),('ops',{'xs':[4,9]},union('Outcome<I64>','Ok',19))]
cases += [('parse',{'s':s},union('Outcome<I64>','Ok',int(s))) for s in ['-0','-182','9223372036854775807','-9223372036854775808']]
for i,(entry,inputs,want) in enumerate(cases):
 for engine in ['native','reference']:check(f'golden_{i}_{engine}',val(run(src,bin,entry,inputs,engine)),want)
for entry,inputs,code in [('div',{'a':1,'b':0},'E_DIV_ZERO'),('div',{'a':-2**63,'b':-1},'E_OVERFLOW'),('rem',{'a':-2**63,'b':-1},'E_OVERFLOW'),('neg',{'a':-2**63},'E_OVERFLOW'),('fields',{},'E_DIV_ZERO'),('arguments',{},'E_OVERFLOW'),('bounds',{'xs':[2],'n':-1},'E_BOUNDS'),('bounds',{'xs':[2],'n':1},'E_BOUNDS'),('opaque',{'a':[{'$opaque':'Artifact<Text>','id':'fake'}]},'E_INPUT_OPAQUE'),('nested',{'x':True,'choose':True},'E_INPUT_TYPE')]:
 for engine in ['native','reference']:check(entry+code+engine,val(run(src,bin,entry,inputs,engine)),code)
r=run(src,bin,'unicode',{});offset=src.read_text().index('4/0')+1;check('unicode_scalar_offset',r['diagnostic']['span']['start']['offset'],offset)
check('logical_source',r['diagnostic']['source'].split('/')[-1],'main.prm')
for fuel in [1,2,5,11,19,40,90]:
 n=run(src,bin,'main',{'xs':[5,6]},extra=['--fuel',str(fuel)]);p=run(src,bin,'main',{'xs':[5,6]},'reference',['--fuel',str(fuel)]);check('fuel_'+str(fuel),val(n),val(p))
check('expanding_depth',val(run(src,bin,'grow',{},extra=['--depth-limit','7'])),'E_RECURSION');check('expanding_fuel',val(run(src,bin,'grow',{},extra=['--fuel','10'])),'E_BUDGET')
axes=[('knowledge','Knowledge',['Known','Unknown','Invalid']),('storage','Storage',['Resident','Recoverable','Missing']),('access','Access',['Allowed','Withheld'])]
states=[(r,rec('State',**{name:union(ty,ts[i]) for (name,ty,ts),i in zip(axes,r)})) for r in itertools.product(range(3),range(3),range(2))]
for ar,a in states:
 check('available'+str(ar),val(run(src,bin,'available',{'a':a})),ar==(0,0,0))
 for br,b in states:
  want=rec('State',**{name:union(ty,ts[max(i,j)]) for (name,ty,ts),i,j in zip(axes,ar,br)})
  check('join'+str(ar)+str(br),val(run(src,bin,'join',{'a':a,'b':b})),want)
for raw in ['{"x":NaN,"choose":true}','{"x":Infinity,"choose":true}',r'{"x":"\ud800","choose":true}']:
 db=TMP/('invalid-'+str(len(checks))+'.db');r=command([bin,'--entry','nested','--inputs',raw,'--store',db,'--run-id','bad'],native=True);check('invalid_scalar_code'+str(len(checks)),val(r),'E_INPUT');check('invalid_no_store'+str(len(checks)),db.exists(),False)
check('duplicate_last_wins',val(command([bin,'--entry','nested','--inputs','{"x":3,"x":21,"choose":true}'],native=True)),21)
for bound in ['-1','x']:
 check('bad_budget'+bound,val(run(src,bin,'main',{'xs':[]},extra=['--fuel',bound])),'E_BUDGET')
check('huge_counter',val(run(src,bin,'main',{'xs':[3,8]},extra=['--fuel',str(2**100)])),11)
save('pure-checks')
