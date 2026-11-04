# Typed model results: `derive<T>` — research and plan (2026-11-04)

Research and plan for B1 of `design/rsi-2026-11-04.md`. Not implementing yet; awaiting the owner's
annotations. Sources are this repository and the installed CLI; nothing below was taken from
memory of vendor documentation without being marked.

## 1. The loss this addresses

Every model answer enters a program as `Text`, and the program parses it with `text_contains` and
`parse_i64` (`eval/tasks/T1,T3,T5/primordial.prm`). In the live comparison (`reports/eval_r1.md`
§4.4) one answer out of 342, a worked sum where digits were asked, became a silent 0 in every arm;
the arms did exactly what their shared rule said, and the rule was wrong because it had to guess.
The authoring record lists the same cost on every task: match on substrings, no trim, no case
folding, nested concatenation to build the prompt.

## 2. What already exists (primary: the code)

- **A typed value boundary, twice.** Host inputs are validated against the program's types by
  `validate_inputs` / `validate_value` (`general/evaluator.py:44-60, 185-200`), with the JSON
  encoding of records and unions fixed by SPEC-v1 (§ "Composition tables and boundary encodings":
  `{"$type": "module::Record", "fields": {...}}`, `{"$type": "module::Union", "tag": ..., "values":
  [...]}`, bounded depth, exact scalar typing). Foreign results are validated against the registry's
  declared result type by `validate_plain` (`interop.py:37-60`; `foreign.rs:53` on the binary),
  which already covers Text, I64, Bool, Unit, List and Outcome. The model is the one external
  party whose results skip both.
- **A receipted external call with a retry policy.** `_derive` journals an intent, calls the
  adapter, commits the artifact and receipt together, and since 2026-11-04 retries at restart
  (`general_runtime.py`, `_derive`); the fault-window matrix (`design/fault-windows.md`) asserts
  every window of it on both engines.
- **Structured output at the provider.** The installed CLI (2.1.308) accepts `--json-schema
  <schema>` ("JSON Schema for structured output", `claude --help`). Primordial's adapter pins a
  fixed argv (`providers.py:144-146`) and passes the prompt on stdin; a per-call schema would be an
  argv argument, which the adapter can carry without touching the environment allowlist.
- **What the proofs cover.** `proofs/Core.lean` models the pure core and authority; no theorem
  mentions intents, receipts or replay, so a typed model boundary is outside the current proof
  scope either way.

## 3. Frontier reference (verified 2026-11-04 against the vendor page)

Anthropic's structured outputs "guarantee schema-compliant responses through constrained decoding",
qualified by: a refusal "might not match your schema", a `max_tokens` cutoff "might be incomplete
and not match your schema", and "Structured outputs don't guarantee the capitalization of string
`enum` and `const` values" (https://platform.claude.com/docs/en/docs/build-with-claude/structured-outputs).
None of the API-side mechanisms journals the validation, replays a typed value on restart, or ties
the schema to the calling program's own type system; those three are what Primordial adds.
Acceptance against the frontier is therefore not "validates JSON" but: the schema is derived from
the program's type, the validated value is the receipted artifact, an invalid answer is a receipted
error with its raw text kept, and replay returns the typed value without a call. The case-insensitive
match on enumerations in `derive_choice` follows the vendor's own caveat.

## 3c. Status (2026-11-04 night): provider-side half built

Typed calls hand the adapter a JSON schema (`shape_schema`: one object with an `answer` member; integer, boolean or an enum of the
options); the Claude adapter passes it as `--json-schema` per call on both engines, and `shape_value` accepts the structured JSON
object or plain text, so offline stubs and other providers keep working. One exploratory live call (2026-11-04) confirmed the CLI
returns the JSON text in `result` and the parsed object in `structured_output`.

## 4. Design

`derive<T>(prompt: Artifact<Text>) → Outcome<Artifact<T>>` for `T` in the plain types the
foreign boundary already validates (Text, I64, Bool, Unit, List of those, Outcome of those) plus the
program's own records and unions with plain fields; `derive` without a type parameter stays
`derive<Text>` with today's signature, so no program changes.

1. **Schema from the type.** The runtime renders `T` to the SPEC-v1 encoding as a JSON schema (the
   same mapping `validate_value` checks) and appends one fixed sentence to the prompt tail naming
   the expected shape, so the provider sees the schema twice: in the prompt and, where the adapter
   supports it, as `--json-schema`. The schema text is part of the intent's `input_hash`.
2. **Validation at the boundary.** The provider's `result` text is parsed as JSON and validated
   with `validate_value` against `T` inside the commit transaction, before the artifact is stored.
   A conforming value is stored as the artifact of type `T` (the artifact body is the canonical
   JSON; `artifact_value<T>` reads it back typed; `artifact_text` keeps working for `T = Text`).
3. **Invalid answers are receipted, then retried, then returned as `Err`.** An answer that does not
   validate is journaled as an `invalid-answer` receipt with the raw text and the validation
   diagnostic, counted against the call budget, and the call is re-issued up to `--max-invalid`
   (default 2) within the same run; the last failure returns `Err("E_MODEL_SHAPE")` to the program,
   which can decide. Nothing is coerced, ever.
4. **Replay.** The saved event holds the typed artifact; replay returns it without a call, as
   today. The fault-window matrix gains the rows `derive<T> × invalid_answer` and `derive<T> ×
   after_validation` (an interruption between validation and commit), generated like the others.
5. **Both engines.** The binary has `validate_plain` and the same journal; the port lands with the
   retry port (C5) and one republish, last.

What this removes from programs: `label_of`, `dest_of`, `amount_of` in the eval tasks, and the
`#item:` convention's reliance on free text; what it adds: a type parameter on `derive`, the
`artifact_value<T>` intrinsic, two diagnostics (`E_MODEL_SHAPE` for the program-visible error, a
journal receipt kind for the invalid answer), one CLI option, two matrix rows.

## 5. Plan (awaiting annotation)

1. Checker: `derive<T>` as a generic intrinsic over the plain-type set; `artifact_value<T>`;
   `Artifact<T>` for those `T` (today only `Artifact<Text>` and `Recovery<Text>` exist).
2. Runtime: schema rendering, boundary validation, invalid-answer receipts and the bounded re-issue;
   adapter: optional `--json-schema` argument when the executable is the CLI.
3. Matrix rows and `test_general_core` cases; SPEC-v1 table rows; README paragraph.
4. Rewrite T1, T3, T5's Primordial arms with `derive<T>`; the eval harness reports typed errors as
   a measure; dry-run offline.
5. Binary port together with C5; republish last.

Acceptance: the three rewritten tasks have no parse function; the T5 e01 answer from run-001 is a
journaled `invalid-answer` followed by a successful re-issue or an `Err`, never a 0; the matrix is
green on both engines with the two new rows; no program without a type parameter changes behaviour.

Cost `[estimate]`: two sessions for 1–3, one for 4, one for 5 (shared with C5).

## 6. Open questions for the owner

- Should the plain-type set include the program's records and unions in the first version, or
  scalars and enumerations only? (Enumerations cover T1 and T3; T5 needs only I64.)
- Default `--max-invalid`: 2, or 0 (no re-issue; the program always sees the `Err`)?
- Should the prompt-tail sentence be visible in the journal as part of the prompt artifact, or
  kept as adapter configuration? (Part of the artifact keeps the journal self-describing.)

## 7. Records and unions as shapes (research, 2026-11-05 early; not planned without the owner)

What the boundary already knows: `validate_value` checks a JSON value against any program type,
including nominal records (`{"$type": "mod::R", "fields": {...}}`) and unions (`{"$type": "mod::U",
"tag": "V", "values": [...]}`), with bounded depth and exact scalar typing (SPEC-v1, boundary
encodings). A `derive<T>` for such a `T` therefore needs no new validator; it needs (1) a way to
name `T` at the call site that the checker can see, (2) a JSON schema rendered from `T` for the
provider, (3) a result type `Outcome<T>` in the journal and in `_validate_result`, and (4) the
same on the binary.

The cost is (1): today's three typed calls are plain intrinsics with fixed result types; a generic
`derive<T>` would be the first intrinsic whose result type is a type parameter resolved at the call
site, and the evaluator does not pass type arguments to host operations (`__call__(op, args,
address, declared)`). The honest small step would be `derive_record("mod::R", prompt)` with the
type named as `Text` and checked at runtime against the program's declarations, returning
`Outcome<Text>` holding canonical JSON that the program re-validates; that is a worse language than
having no feature, because the program cannot use the value as a record. The right step is the
generic intrinsic with a type argument reaching the host, which touches the checker (type-argument
inference for intrinsic results), the IR (type arguments on calls), both evaluators and
`_validate_result`'s kind table. Estimate: three sessions; not started.

What it would buy: T1's label and T3's folder are enumerations and are served by `derive_choice`
already; T5's amount is an integer. None of the six eval tasks needs a record from the model. The
case that does is an agent extracting several fields at once (a name, a date, an amount), which
today takes three typed calls or one `derive` plus parsing. That is the use to weigh the three
sessions against.
