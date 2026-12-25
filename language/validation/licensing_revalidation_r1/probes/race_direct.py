"""Validator probe: force the exact race (rival creates the output between exists() and mkdir) against the installed package."""
import json, sys
from pathlib import Path
from unittest.mock import patch
import primordial.notices as n
from primordial.frontend import Diagnostic
out = Path(sys.argv[1])
seen = {}
real_graph = n.resolved_graph
def rival(root, target):
    seen['existed_before_graph'] = out.exists()
    out.mkdir(); (out / 'THIRD-PARTY-NOTICES.md').write_text('rival\n')
    return real_graph(root, target)   # real cargo metadata, so the race happens after the real graph work
try:
    with patch.object(n, 'resolved_graph', side_effect=rival):
        n.build_bundle(out)
    print(json.dumps({'result': 'no diagnostic raised (unexpected)'}))
except Diagnostic as d:
    print(json.dumps({'code': d.code, 'message': d.message, 'errno_in_message': 'Errno' in d.message,
                      'existed_before_graph': seen, 'rival_dir_contents': sorted(p.name for p in out.iterdir()),
                      'rival_text_intact': (out / 'THIRD-PARTY-NOTICES.md').read_text() == 'rival\n'}))
