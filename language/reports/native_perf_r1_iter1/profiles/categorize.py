"""Categorizer used for the design record's profile table: reads a `sample` file's "Sort by top of stack" section,
groups symbols by regex category, reports shares of the samples outside the main thread's join wait."""
import re, sys
CATS = [
 ('main-thread join wait (not kernel work)', r'__ulock_wait|_pthread_join|thread_join'),
 ('malloc/free/realloc', r'malloc|free|realloc|_rdl_alloc|no_alloc_shim|xzm_|RawVecInner|finish_grow|purgable'),
 ('fmt/format (address strings, hex)', r'core3fmt|format_inner|write_str|write_char|Display3fmt|pad_integral|LowerHex|pad'),
 ('hashing (SipHash for HashMap, hashbrown)', r'3sip|RandomState|hashbrown|rustc_entry|reserve_rehash|hash_one'),
 ('sha256', r'sha2'),
 ('codec quote/canonical', r'codec5quote|codec9canonical|codec6digest'),
 ('serde_json parse/serialize', r'serde_json'),
 ('sqlite', r'sqlite|Vdbe|vdbe|Btree|yy_reduce|purgeableCache'),
 ('fsync/pwrite/open/unlink (syscalls)', r'fsync|pwrite|guarded_open|__unlink|__open|__close|__fcntl'),
 ('memmove/memcpy/memcmp', r'memmove|memcpy|memcmp'),
 ('Context::spend/enter', r'Context5spend|Context5enter'),
 ('execution::binary/unary/index', r'execution6binary|execution5unary|execution5index'),
 ('execution::address', r'execution7address'),
 ('LazyLock force (SPANS)', r'LazyLock|call_once_force'),
 ('value::validate', r'value8validate'),
 ('Type::substitute/new/clone/drop', r'types4Type|drop_glue.*Type'),
 ('Arc drop_slow / Value drop', r'drop_slow|drop_in_place'),
 ('generated f_N bodies', r'prof_(ints|lists|text|durable)\d*f_\d|prof_\w+3f_\d'),
 ('intrinsic (text/list ops, split/search)', r'intrinsic|StrSearcher|SplitRe|from_utf8|5value4text|extend_trusted|chars|count'),
 ('artifacts::load', r'artifacts4load'),
 ('dyld / process start', r'dyld|mach_msg'),
 ('mach_absolute_time', r'mach_absolute_time'),
]
for name in sys.argv[1:]:
    lines = open(name).read().split('Sort by top of stack')[1].splitlines()[1:]
    rows = []
    for ln in lines:
        m = re.match(r'\s+(.*?)\s+\(in (.*?)\)\s+(\d+)$', ln)
        if m: rows.append((m.group(1), m.group(2), int(m.group(3))))
    total = sum(r[2] for r in rows)
    worker = total - sum(r[2] for r in rows if re.search(CATS[0][1], r[0]))
    print(f'### {name}: {total} samples total (1 ms interval), {worker} outside the join wait')
    counted = 0
    for label, pat in CATS:
        s = sum(r[2] for r in rows if re.search(pat, r[0]))
        if s:
            counted += s
            if label.startswith('main-thread'): continue
            print(f'  {label:45s} {s:6d}  {100*s/worker:5.1f}%')
    other = total - counted
    print(f'  {"other (below 5-sample collapse threshold and unmatched)":45s} {other:6d}  {100*other/worker:5.1f}%')
