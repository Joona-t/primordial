# Explicit transport identity for native/reference replay

Design decision, 2026-10-26. Implementation and independent evidence remain pending.

The current default registry1 binds installed Python broker/interpreter bytes for
HTTP/MCP. Native cannot truthfully execute those bytes while claiming Python-free
transport. Preserve the default and old reference journals exactly; introduce an
explicit host-configured registry2 opt-in, never a source-program override.

Registry2 names `primordial-transport-1` semantics shared by trusted reference/native
transport implementations. Its descriptor omits only the implementation-added
Python broker/interpreter identity for HTTP/MCP. User-selected executable/script,
dependency alias and canonical target, content hashes, argv, endpoint/tool, ABI
schemas, declared effects/scopes/revision and bounds all remain pinned. This is a
semantic compatibility commitment within the trusted computing base; it is not a
claim that transport implementation bytes are frozen. A future incompatible
transport change requires a new version.

Both engines must independently derive the same registry2 identity. Registry1
remains the reference default and retains byte-identical descriptors. Native rejects
registry1 explicitly before opening/mutating a store and explains the versioned
compatibility boundary. Changing registry version changes run identity; existing
journals reject mismatched resumption. No journal rewriting, clearing uncertainty,
receipt fabrication or automatic external retries are authorized by this decision.
Installed package relocation can remove only installation-owned broker paths from
registry2 identity; user resource/executable paths retain their meaning.

Ownership: native helperB may edit interop.py/interop_cli.py and scoped tests/docs
for this policy; native owner integrates compiler/runtime. Required evidence:
unchanged registry1 reference corpus, explicit native rejection without mutation,
registry1/2 mismatch without mutation, canonical registry2 cross-engine vectors,
actual paused-journal replay both directions, and native HTTP/MCP execution without
a Python broker. Current interop gate documents registry1 before this additive
change; native validators must exercise the changed shared reference surface too.
No acceptance claim or scope cut is made here.
