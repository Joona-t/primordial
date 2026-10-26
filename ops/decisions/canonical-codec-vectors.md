# Canonical codec readiness vectors

`canonical-codec-vectors.json` contains **39 cases: 34 positive and 5 boundary-negative**.
This prepares native implementation and validation. It does not establish native
parity, independent cryptographic proof, artifact availability, or completion of C.

Expected canonical strings were explicitly authored, then cross-checked with Python
3.15.0 stdlib `json`. Every positive string matched. Expected SHA256 values use stdlib
`hashlib.sha256` over those exact expected UTF-8 bytes, with no newline or BOM. The
stdlib is the canonical-format/hash oracle here; native output supplied no answers.
The JSON records reference-file hashes and the executed versus inspected checks.
All15 boundary-rejection checks also matched their specified diagnostic codes using
pure local schema/parser calls. No process transport, provider or network call ran.

## Consuming the corpus

For each positive case, parse `input_json` preserving integer versus binary64 float,
encode canonically, compare bytes to `expected_canonical`, and hash those bytes for
comparison with `expected_sha256_utf8`. Emit one verdict per case. Do not rewrite the
expected strings or skip troublesome floats. JSON escaping in this corpus file is
one enclosing layer: compare the decoded expected string, not its file spelling.

All hashes are plain lowercase hex. Only an actual artifact reference adds the
`sha256:` prefix. The synthetic source-list references have the right shape but do
not name verified stored artifacts. Their cases prove ordering and duplicate
preservation in serialization, not valid provenance or recovery.

## Covered hazards

- Signed64 endpoints, booleans distinct from integers, empty/null/container kinds.
- Slash, quote/backslash, short control escapes, DEL, BMP and non-BMP Unicode.
- Combining sequences remain distinct from precomposed characters; no normalization.
- Object keys sort recursively by Unicode scalar order; source arrays retain order
  and duplicates. The U+E000/U+10000 key case catches UTF-16-based sorting mistakes.
- Host float1.0 differs from integer1; negative zero remains `-0.0`.
- Decimal/scientific boundaries: `0.0001`, `1e-05`, `1e-06`, `1e-07`,
  `1000000000000000.0`, `1e+16`, `1e+20`. Exponent zero-padding and plus signs matter.
- Registry-like timeout fragments preserve the float/integer distinction. These
  fragments are codec values, not complete valid endpoint registrations.

Floats belong to host descriptors/observations only. These vectors do not introduce
a language floating-point type or suggest float1.0 is a valid I64 entry value.

## Negative cases are boundary-specific

The current `canonical()` uses Python's default `allow_nan=True`. It serializes
NaN/Infinity/-Infinity rather than rejecting them; these are not standard JSON.
Foreign `strict_json` rejects those constants with E_FOREIGN_PROTOCOL. General I64
input rejects them with E_INPUT_TYPE; registry timeout validation rejects nonfinite
values with E_FOREIGN_CONFIG. No codec rejection is invented.

Likewise, Python's parser and ASCII-escaping canonical serializer accept lone
surrogate escapes. General Text validation rejects them with E_INPUT_TYPE;
runtime artifact/provider Text validation uses E_ENCODING; foreign typed Text uses
E_FOREIGN_VALUE. Foreign `strict_json` alone does not reject them. The legitimate
surrogate *pair* in a non-BMP string is a positive case.

These five cases include the raw serializer behavior alongside the boundary that
must reject the value. Keep both observations distinct in native tests. This is a
small regression corpus, not an exhaustive binary64 formatting or Unicode suite.
