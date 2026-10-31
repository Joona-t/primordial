import sys, json
from pathlib import Path
sys.path.insert(0, '/private/tmp/arena_r1/tree/language/benchmarks')
import goldens
out = Path('/private/tmp/arena_r1/inputs')
for case in goldens.catalog('protocol'):
    (out / (case['id'] + '.json')).write_bytes(case['input_bytes'])
    (out / (case['id'] + '.golden.json')).write_text(json.dumps(case['golden'], ensure_ascii=False))
    print(case['id'], case['size'], case['input_sha256'][:12])
