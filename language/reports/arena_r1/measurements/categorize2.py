"""Merged categorizer (arena_r1): sums the 'Sort by top of stack' sections of several sample files; finer list-related categories."""
import re, sys
CATS = [
 ('main-thread join wait (not kernel work)', r'__ulock_wait|_pthread_join|thread_join'),
 ('dyld / process start / sample attach', r'dyld|mach_msg|_dyld_start'),
 ('malloc/free/realloc (xzone)', r'malloc|free|realloc|_rdl_alloc|no_alloc_shim|xzm_|RawVecInner|finish_grow|purgable'),
 ('Value drop_glue / Arc drop_slow', r'drop_glue|drop_slow|drop_in_place'),
 ('Value::clone (Arc increments)', r'5Value.*5Clone5clone|Clone5clone'),
 ('list copy (Vec::extend / Cloned slice iter / fold)', r'extend|Cloned|fold|for_each|from_iter'),
 ('memmove/memcpy/memcmp', r'memmove|memcpy|memcmp'),
 ('split search / UTF-8 (StrSearcher, from_utf8, chars)', r'StrSearcher|SplitRe|from_utf8|chars|count|TwoWay'),
 ('execution::binary/unary/index', r'execution6binary|execution5unary|execution5index'),
 ('Context::intrinsic (dispatch body)', r'Context9intrinsic'),
 ('value::validate / scalar_list_valid', r'value8validate|scalar_list_valid'),
 ('Context::spend/enter', r'Context5spend|Context5enter'),
 ('generated f_N bodies', r'primordial_program\d*f_\d|primordial_program3f_\d'),
 ('codec parse/encode (inputs, output)', r'codec|serde_json'),
 ('mach_absolute_time', r'mach_absolute_time'),
]
rows = {}
files = sys.argv[1:]
for name in files:
    lines = open(name).read().split('Sort by top of stack')[1].splitlines()[1:]
    for ln in lines:
        m = re.match(r'\s+(.*?)\s+\(in (.*?)\)\s+(\d+)$', ln)
        if m: rows[m.group(1)] = rows.get(m.group(1), 0) + int(m.group(3))
total = sum(rows.values())
worker = total - sum(c for s, c in rows.items() if re.search(CATS[0][1], s)) - sum(c for s, c in rows.items() if re.search(CATS[1][1], s) and not re.search(CATS[0][1], s))
print(f'### merged {len(files)} files: {total} samples total, {worker} on the execution thread outside process start/attach')
seen = set(); counted = 0
for label, pat in CATS:
    hits = [(s, c) for s, c in rows.items() if re.search(pat, s) and s not in seen]
    for s, _ in hits: seen.add(s)
    c = sum(x[1] for x in hits)
    if label.startswith(('main-thread', 'dyld')): continue
    counted += c
    print(f'  {label:52s} {c:6d}  {100*c/worker:5.1f}%')
other = worker - counted
print(f'  {"other (unmatched, below the 5-sample collapse)":52s} {other:6d}  {100*other/worker:5.1f}%')
print('--- unmatched symbols with >= 5 samples:')
for s, c in sorted(rows.items(), key=lambda x: -x[1]):
    if s not in seen and not re.search(CATS[0][1]+'|'+CATS[1][1], s) and c >= 5: print(f'  {c:5d} {s[:110]}')
