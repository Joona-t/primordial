# SPDX-License-Identifier: AGPL-3.0-or-later
"""Serializable general-core syntax and structural types (semantics 1)."""
from dataclasses import dataclass
from ..frontend import Diagnostic

SEMANTICS = 'primordial-general-1'
I64_MIN, I64_MAX = -(1 << 63), (1 << 63) - 1

@dataclass(frozen=True)
class Type:
    name: str
    args: tuple = ()
    def __str__(self):
        return self.name + ('<' + ','.join(map(str,self.args)) + '>' if self.args else '')
    def substitute(self, mapping):
        return mapping.get(self.name, self) if not self.args else Type(self.name, tuple(x.substitute(mapping) for x in self.args))

I64, BOOL, TEXT, UNIT = (Type(x) for x in ('I64','Bool','Text','Unit'))

@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int
    column: int
    module: str = ''
    offset: int = 0

@dataclass(frozen=True)
class Pattern:
    kind: str
    name: str
    bindings: tuple
    token: Token

@dataclass
class Expr:
    kind: str
    value: object
    args: list
    token: Token
    typ: Type | None = None
    resolved: object = None

@dataclass
class Decl:
    kind: str
    name: str
    type_params: tuple
    members: list
    token: Token
    result: Type | None = None
    effects: frozenset = frozenset()
    body: Expr | None = None
    module: str = ''

@dataclass
class Module:
    name: str
    imports: list
    declarations: list
    source: str

@dataclass(frozen=True)
class Intrinsic:
    name: str
    params: tuple
    result: Type
    effects: frozenset = frozenset()
    type_params: tuple = ()

@dataclass
class Program:
    entry_module: str
    modules: dict
    functions: dict
    types: dict
    constructors: dict
    intrinsics: dict
    closure_hash: str
    semantics: str = SEMANTICS
    @property
    def source_hash(self): return self.closure_hash

class GeneralDiagnostic(Diagnostic):
    def as_dict(self):
        result = super().as_dict()
        if getattr(self, "module", ""): result["module"] = self.module
        return result

def fail(code, message, token=None):
    e=GeneralDiagnostic(code,message,token.line if token else 0,token.column if token else 0)
    if token:
        e.module=token.module
        e.offset=token.offset
    raise e
