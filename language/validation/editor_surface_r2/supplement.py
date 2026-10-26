import probe as p
import json
p.save=lambda: ((p.O/'supplement-results.json').write_text(json.dumps(p.checks,indent=2)),(p.O/'supplement-commands.json').write_text(json.dumps(p.commands,indent=2)))
# Explicitly validate imported return-type anchors using both supported views.
main=p.F/'importer.prm';dep=p.F/'maths.prm';bad='module maths;fn f()->I64{return "🜃";}';old=dep.read_text();dep.write_text(bad)
d=p.cli('closed_import_cli','check',main,['--json'],exit=1)['diagnostic'];i=bad.index('{');span={'start':p.scalar(bad,i),'end':p.scalar(bad,i+1)};p.eq('import_cli_exact_code',d['code'],'E_TYPE');p.eq('import_cli_exact_module',d['module'],'maths');p.eq('import_cli_exact_source',d['source'],str(dep));p.eq('import_cli_brace_anchor',d['span'],span)
proc,rs=p.session('import_correspondence',[p.init(),p.opening(main,main.read_text()),*p.end()]);got=p.published(rs)[0]['diagnostics'][0]['data'];p.eq('import_correspondence',got,dict(d,source=dep.as_uri()));dep.write_text(old)
# Malformed syntax cannot be written by fmt.
f=p.F/'truncated.prm';s='module broken; task main()->I64 effects[]{return Box {';f.write_text(s);d=p.cli('fmt_truncated','fmt',f,['--write','--json'],exit=1)['diagnostic'];p.eq('fmt_truncated_code',d['code'],'E_PARSE');p.eq('fmt_truncated_unchanged',f.read_text(),s)
# Legacy grammar has its own exact canonical fixture and real execution before/after.
f=p.F/'legacy.prm';source='task legacy effects[store.write]{let memo=remember("# 🜃");# tail\nreturn memo;}';expected='task legacy effects [store.write] {\n    let memo = remember("# 🜃");\n    # tail\n    return memo;\n}\n';f.write_text(source)
a=p.cli('legacy_before','run',f,['--json','--store',p.O/'legacy-before.sqlite','--run-id','legacy','--allow','store.write'])
p.eq('legacy_format',p.cli('legacy_fmt','fmt',f,['--write','--json'])['source'],expected);p.eq('legacy_format_twice',p.cli('legacy_fmt_twice','fmt',f,['--json'])['source'],expected)
b=p.cli('legacy_after','run',f,['--json','--store',p.O/'legacy-after.sqlite','--run-id','legacy','--allow','store.write']);p.eq('legacy_semantics',a,b)
p.save();print(json.dumps({'count':len(p.checks),'passed':sum(x['passed'] for x in p.checks),'failed':[x for x in p.checks if not x['passed']]},indent=2))
