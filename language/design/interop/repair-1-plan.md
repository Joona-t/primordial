# Interop repair 1 — path binding plan, before implementation

Both independent audit reports were read. Executable matrices passed; scrutiny
withheld Python/MCP acceptance on a source-inferred discrepancy: hashes bound
resolved scripts while argv retained their original aliases. No pre-repair alias
invocation was observed. The interruption remains a limitation of that audit.

Repair is configuration consistency, not OS sandboxing. Normalize recognized direct
script arguments to the same absolute resolved path that is hashed, anchored at
registration cwd. Bind explicit dependency aliases by recording their absolute
lexical path -> resolved target, check that resolution before invocation/replay,
and normalize argv references to declared dependencies. Also require every hashed
canonical path still resolve to itself before hashing bytes. A loaded direct-script
registration keeps invoking its canonical registered target; reloading a changed
alias produces a different identity. Changed dependency aliases fail before call.

Compatibility policy: preserve descriptor bytes and digest for already-canonical
absolute script/dependency registrations. Canonicalizing an old relative/alias
script changes argv identity deliberately. Dependency alias bindings are an additive
identity field only when nonempty. Such old runs reject E_RUN_MISMATCH; no journal
migration/rewrite/fresh-run workaround. ABI value format stays foreign-1, and no
runtime/store/CLI semantics or native descriptor portability changes are needed.

Regression plan: harmless temporary Python/MCP fixtures with independently labeled
A/B output; unchanged aliases and relative registrations; retargeted direct alias
keeps a loaded registration on A while reloaded config cannot resume old identity;
explicit dependency alias changes reject with no new call/intents, including a
relative path; canonical file path changed into an alias rejects; frozen descriptor
normalization compatibility assertions. Run all current language + new tests and
122 legacy tests with ordinary loopback permission. Preserve existing evidence.

Remaining limit: a trusted filesystem owner can still race changes between the
preflight checks and exec/open. There is no atomic executable/dependency snapshot.
