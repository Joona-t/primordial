# General core integration API

Import from `primordial.general`. Semantic identity is `primordial-general-1`.

- `load(path, root=None, intrinsics=None) -> Program`: bounded UTF-8 module closure,
  lexical imports, nominal resolution and type/effect check. Default root is entry
  directory; supplied root is host-selected. `check_source(source, module='main',
  intrinsics=None)` checks one source without imports; source module declaration is
  authoritative. `intrinsics` is a trusted mapping of name to Intrinsic, merged over
  standard signatures. A source cannot register a host function.
- `Type(name, args=())`: frozen structural type; `str(type)` is canonical rendering;
  `type.substitute(mapping)` substitutes first-order type variables.
- `Intrinsic(name, params, result, effects=frozenset(), type_params=())`: signature.
  Runtime extension manifest is `general_runtime.runtime_intrinsics()`.
- `evaluate(program, entry='main', inputs=None, host=None, budget=100000,
  depth_limit=256) -> JSON-compatible value`: inputs is an object keyed exactly by
  entry parameter names. Entry cannot be generic. `host(op, args, address, effects)`
  receives copied values and returns a checked value. Effects are callee-declared
  requirements, not authority. Host policy must independently admit each operation.
  `depth_limit` is reached before any host stack bound: `evaluate` raises the CPython
  recursion limit for its own duration by `host_recursion_frames(program, depth_limit)`
  (8 host frames per language frame plus 3 per nested expression, measured on 3.11 and
  3.15, plus slack for values and host callbacks) and restores it afterwards, so
  `E_RECURSION` carries the callee's declaration span and `Function recursion limit
  exceeded` on every supported interpreter. The host-stack fallback message remains
  only for an unaccounted host path and is covered by no shipped program.
- `validate_value(value, type, program, token=None, depth=0, allow_opaque=True)`:
  recursive exact schema check. Entry inputs pass `allow_opaque=False` transitively;
  host returns pass true and still require host integrity validation.

`Program`: entry_module, modules, functions, types, constructors, intrinsics,
closure_hash, semantics. `.source_hash` aliases closure_hash for tooling, not legacy
source-byte identity. Function/type names are module-qualified except builtins.
Closure hash uses SHA256 of compact ASCII-escaped JSON sorted `(module, exact source)`
pairs. It does not hash generated binaries or claim compiler correctness.

AST dataclasses (model.py) retain source tokens (module, offset, line, column);
offset and column count Unicode scalars, not bytes/UTF-16. Expr.kind discriminates
literal/name/block/list/call/record/field/index/unary/binary/if/match. Checker fills
Expr.typ and Expr.resolved. Call resolved is `(intrinsic|function|constructor, name)`;
call.value is `(source_name, concrete_or_bound_type_args)`. Block.value contains
`(name, optional_annotation, expression, name_token)` and args[0] is return expression.
Match.value contains `(Pattern, expression)` arms. Frozen Pattern has `kind`
(`list`, `bool`, `constructor`), `name`, `bindings`, and `token`. Kind is preserved
through checking: list nil/cons names are internal and cannot alias nominal union
constructors named nil/cons.
args[0] is scrutinee. Record.args is ordered `(field, expression)` pairs. Decl.members
contains `(parameter_or_field, type)` or `(variant, payload_types)`. These Python
objects are trusted checked AST, not independently verified serialized IR. The C
roadmap owner must supply the separate trust-boundary representation/checker.

Dynamic address: `entry:<qualified entry>/<module>:<call offset>:<occurrence>/...`.
Each function invocation gets fresh per-call-site counters; nested invocation path
separates recursion and repeated calls. Invocation arguments evaluate left-to-right
before the enclosing call occurrence is assigned. Replay safety additionally needs
host-pinned input/module/semantics/adapter identity and recorded observations.

JSON values: scalar/list; records `{'$type': canonical_type, 'fields': {...}}`;
unions `{'$type': canonical_type, 'tag': variant, 'values': [...]}`; host handles
`{'$opaque': canonical_type, 'id': string}`. All schemas exact. Nominal type identities
survive generic substitution. No source construction of opaque types. General compact
is non-consuming handle construction; alias lifetime is not linear. Runtime Child
handles enforce single terminal await/cancel independently of this reusable shape.
