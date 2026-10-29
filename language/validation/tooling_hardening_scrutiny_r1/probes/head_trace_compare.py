"""Independent 'before' picture: the HEAD (pre-hardening) trace.py, loaded from a scratch copy as primordial.trace_head,
run as a library over the validator's own stores built by trace_probe.py. Confirms what the receipt's repro-before logs
claim, from this session's observations only. Usage: head_trace_compare.py <python-label-of-trace-probe>"""
import importlib.util, json, re, sqlite3, sys, os
from pathlib import Path
HOME = os.path.expanduser('~')
LANG = Path(HOME) / 'Documents/primordial/language'
sys.path.insert(0, str(LANG))
import primordial  # noqa
spec = importlib.util.spec_from_file_location('primordial.trace_head', '/private/tmp/tooling_hardening_scrutiny_r1/headgen/trace_head.py')
head = importlib.util.module_from_spec(spec); sys.modules['primordial.trace_head'] = head; spec.loader.exec_module(head)
from primordial import trace as cur
from primordial.frontend import Diagnostic
W = Path('/private/tmp/tooling_hardening_scrutiny_r1/trace') / sys.argv[1]
MARK = re.compile(r'SCR-[A-Z]+-\d+')
out = {}
def run(mod, store, run_id, **kw):
    try:
        return 'ok', mod.trace(store, run_id, **kw)
    except Diagnostic as e:
        return 'diag:' + e.code, None
    except Exception as e:  # noqa
        return 'exception:' + type(e).__name__, None
for label in ('g_runs-string', 'g_runs-list', 'g_runs-int', 'g_intents-string', 'g_intents-list', 'g_intents-int'):
    store = W / 'tamper' / (label + '.sqlite'); run_id = 'add-1' if label.startswith('g_runs') else 'lost'
    out[label] = {'HEAD': run(head, store, run_id)[0], 'tree': run(cur, store, run_id)[0]}
unc = W / 'stores' / 'uncertain.sqlite'
for name, mod in (('HEAD', head), ('tree', cur)):
    status, t = run(mod, unc, 'vend')
    text = json.dumps(t)
    out.setdefault('vendor_markers_visible_default', {})[name] = sorted(set(MARK.findall(text)))
recon = W / 'recon' / 'uncertain.sqlite'
# the reconciled store was resumed at the end of trace_probe; rebuild the pre-resume picture from the variant copy whose derive event is intact:
pre = W / 'tamper' / 'recon-extra-checkpoint.sqlite'
db = sqlite3.connect(str(pre)); db.execute("DELETE FROM g_events WHERE run='lost' AND address='entry:main/main:999:0'"); db.commit(); db.close()
for name, mod in (('HEAD', head), ('tree', cur)):
    status, t = run(mod, pre, 'lost')
    out.setdefault('reconciled_not_resumed_status', {})[name] = (t or {}).get('status') if status == 'ok' else status
print(json.dumps(out, indent=1))
Path(LANG / 'validation/tooling_hardening_scrutiny_r1/results/head-vs-tree-trace.json').write_text(json.dumps(out, indent=1))
