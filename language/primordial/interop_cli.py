# SPDX-License-Identifier: AGPL-3.0-or-later
"""Trusted host registry loading; never callable from Primordial source."""
from .frontend import Diagnostic
from .runtime_cli import read_json
from .interop import Registry, REGISTRY_V2


def registry_from_args(args):
    path = getattr(args, "foreign_registry", None)
    if path is None: return None
    body = read_json(path)
    if (type(body) is not dict or set(body) not in ({"abi", "entries"}, {"abi", "entries", "registry"})
            or body.get("abi") != "primordial-foreign-1"):
        raise Diagnostic("E_FOREIGN_CONFIG", "Registry requires primordial-foreign-1 abi and entries")
    if "registry" in body and body["registry"] != REGISTRY_V2:
        raise Diagnostic("E_FOREIGN_VERSION", "Unsupported registry version; retain the original configuration for existing journals")
    return Registry(body["entries"], version=2 if "registry" in body else 1)
