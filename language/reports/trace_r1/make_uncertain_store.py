"""Build a store with one uncertain derive run and one complete derive run whose receipt carries argv/env-like fields.
Fault injection as in tests/test_runtime_v1.py; no provider, no network."""
import sys
from primordial.general import check_source
from primordial.general_runtime import execute_general, runtime_intrinsics, Capabilities
from primordial.providers import OfflineProvider, ProviderResult
from primordial.frontend import Diagnostic
db = sys.argv[1]
SRC = 'module main; task main(x: Text) -> Text effects [store.write,store.read,model.call] { let a=remember(x); let b=derive(a); return artifact_text(b); }'
class Fixture(OfflineProvider):
    identity = 'trace-test-fixture-v1'
    def derive(self, text, **kw):
        return ProviderResult(text.upper(), {'fixture': True, 'argv': ['/usr/bin/fake-provider', '--flag'], 'env': {'HOME': '/Users/someone', 'SECRET_TOKEN': 'should-not-print'}, 'usage': {'tokens': 3}})
program = check_source(SRC, intrinsics=runtime_intrinsics())
caps = Capabilities.unrestricted_names(['store.write', 'store.read', 'model.call'])
def lose_receipt(phase, address):
    if phase == 'after_response': raise RuntimeError('simulated receipt loss')
try:
    execute_general(program, {'x': 'hello uncertain'}, db, 'lost', caps, adapter=Fixture(), fault=lose_receipt)
    print('UNEXPECTED: no diagnostic'); sys.exit(2)
except Diagnostic as exc:
    print('lost:', exc.code)
print('ok:', execute_general(program, {'x': 'hello receipt'}, db, 'ok', caps, adapter=Fixture())['status'])
