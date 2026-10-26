"""Trusted host registry loading; never callable from Primordial source."""
from .frontend import Diagnostic
from .runtime_cli import read_json
from .interop import Registry


def registry_from_args(args):
    path = getattr(args, "foreign_registry", None)
    if path is None: return None
    body = read_json(path)
    if type(body) is not dict or set(body) != {"abi", "entries"} or body["abi"] != "primordial-foreign-1":
        raise Diagnostic("E_FOREIGN_CONFIG", "Registry requires primordial-foreign-1 abi and entries")
    return Registry(body["entries"])
