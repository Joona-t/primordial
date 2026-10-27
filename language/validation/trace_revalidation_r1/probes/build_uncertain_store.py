"""Independent fault injection: an uncertain derive run ('lost', receipt lost after the provider answered),
a complete run ('ok') whose adapter receipt carries env/argv-like fields AND fields outside the documented
redaction key set (url with a query token, headers.Authorization, Cookie, api-key, bearer), and a second
complete run ('ok2') with different text so cross-run leakage can be checked. No provider, no network.
Usage: python build_uncertain_store.py <store>"""
import sys
from primordial.general import check_source
from primordial.general_runtime import execute_general, runtime_intrinsics, Capabilities
from primordial.providers import OfflineProvider, ProviderResult
from primordial.frontend import Diagnostic

store = sys.argv[1]
SRC = ('module main; task main(x: Text) -> Text effects [store.write,store.read,model.call] '
       '{ let a=remember(x); let b=derive(a); return artifact_text(b); }')


class ScrutinyAdapter(OfflineProvider):
    identity = 'scrutiny-adapter-v1'

    def derive(self, text, **kw):
        return ProviderResult('DERIVED<' + text + '>', {
            'fixture': True,
            'argv': ['/opt/fake/provider', '--key', 'ARGV-SECRET-7731'],
            'env': {'HOME': '/Users/scrutiny-home', 'PROVIDER_TOKEN': 'ENV-SECRET-4410'},
            'url': 'https://provider.invalid/v1?token=URL-SECRET-9021',
            'headers': {'Authorization': 'Bearer HDR-SECRET-5583', 'Cookie': 'sid=COOKIE-SECRET-6617'},
            'api-key': 'HYPHEN-SECRET-1188',
            'bearer': 'BEARER-SECRET-2299',
            'usage': {'tokens': 11},
        })


program = check_source(SRC, intrinsics=runtime_intrinsics())
caps = Capabilities.unrestricted_names(['store.write', 'store.read', 'model.call'])


def lose_receipt(phase, address):
    if phase == 'after_response':
        raise RuntimeError('scrutiny: receipt lost after response')


try:
    execute_general(program, {'x': 'LOST-INPUT-TEXT alpha'}, store, 'lost', caps, adapter=ScrutinyAdapter(), fault=lose_receipt)
    print('UNEXPECTED: no diagnostic'); sys.exit(2)
except Diagnostic as exc:
    print('lost:', exc.code, exc.message)
print('ok:', execute_general(program, {'x': 'OK-INPUT-TEXT beta'}, store, 'ok', caps, adapter=ScrutinyAdapter())['status'])
print('ok2:', execute_general(program, {'x': 'OK2-INPUT-TEXT gamma'}, store, 'ok2', caps, adapter=ScrutinyAdapter())['status'])
