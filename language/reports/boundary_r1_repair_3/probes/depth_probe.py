import json, sys, time
print(sys.version.split()[0], 'recursionlimit', sys.getrecursionlimit())
for depth in (500, 990, 1000, 1500, 2048, 2049, 4096, 100000):
    text = '{"x":' + '[' * depth + ']' * depth + '}'
    try:
        json.loads(text); r = 'parsed'
    except RecursionError as e: r = 'RecursionError'
    except ValueError as e: r = 'ValueError: %s' % str(e)[:60]
    print('depth', depth, '->', r)
for t in ('{"x":NaN}', '{"x":Infinity}', '{"x":-Infinity}', '{"x":1e999}', '{"x":"\\ud800"}', '{"x":1.5}', '{"x":"\\ud83d\\ude00"}'):
    try: v = json.loads(t); r = repr(v)
    except ValueError as e: r = 'ValueError: %s' % e
    print(t, '->', r)
# cost of a bracket-depth scan over 16 MiB adversarial and benign inputs
import re
STRING = re.compile(r'"[^"\\]*(?:\\.[^"\\]*)*"')
BRACKET = re.compile(r'[\[\]{}]')
def max_depth(text, bound=2048):
    depth = 0
    for m in BRACKET.finditer(STRING.sub('', text)):
        if m.group() in '[{':
            depth += 1
            if depth > bound: return depth
        else:
            depth -= 1
    return 0
benign = '{"x":"' + 'a' * (16 * 1048576 - 8) + '"}'
pairs = '{"x":[' + '[]' * ((16 * 1048576 - 10) // 2) + ']}'
deep = '{"x":' + '[' * 1000000 + ']' * 1000000 + '}'
for name, text in (('benign16', benign), ('pairs16', pairs), ('deep1m', deep)):
    t0 = time.perf_counter(); d = max_depth(text); t1 = time.perf_counter()
    print(name, len(text), 'scan', round(t1 - t0, 3), 's ->', d)
    t0 = time.perf_counter()
    try: json.loads(text)
    except Exception as e: pass
    print(name, 'json.loads', round(time.perf_counter() - t0, 3), 's')
    t0 = time.perf_counter(); json.dumps(text[:1]) ; 
