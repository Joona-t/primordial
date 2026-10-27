"""Real foreign (python-transport) calls through the runtime: run 'f-ok' completes; run 'f-lost' loses its
observation after the endpoint answered (fault after_response) and is left as an uncertain foreign intent.
The endpoint argv deliberately carries a token-like argument so the default trace view can be checked for it.
Usage: python build_foreign_store.py <store> <marker-file>"""
import sys
from pathlib import Path
from primordial.general import check_source
from primordial.general_runtime import execute_general, runtime_intrinsics, Capabilities
from primordial.interop import Registry
from primordial.frontend import Diagnostic

store, marker = sys.argv[1], sys.argv[2]
FIXTURE = Path(__file__).resolve().parents[4] / 'language/tests/fixtures/interop'
SOURCE = 'module main; task main(input: Text) -> Text effects [foreign.call] { return foreign_echo(input); }'
registry = Registry([{'name': 'foreign_echo', 'params': ['Text'], 'result': 'Text', 'revision': 'scrutiny-v1', 'transport': 'python',
                      'argv': [sys.executable, str(FIXTURE / 'python_endpoint.py'), marker, '--token=ARGV-ENDPOINT-SECRET-3141']}])
program = check_source(SOURCE, intrinsics=runtime_intrinsics(registry))
caps = Capabilities({'foreign.call': ['foreign_echo']})
print('f-ok:', execute_general(program, {'input': 'FOREIGN-OK-INPUT'}, store, 'f-ok', caps, foreign_registry=registry)['status'])
def lose(phase, address):
    if phase == 'after_response': raise RuntimeError('scrutiny: observation lost after response')
try:
    execute_general(program, {'input': 'FOREIGN-LOST-INPUT'}, store, 'f-lost', caps, foreign_registry=registry, fault=lose)
    print('UNEXPECTED'); sys.exit(2)
except Diagnostic as exc:
    print('f-lost:', exc.code, exc.message)
