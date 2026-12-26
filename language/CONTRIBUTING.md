# Contributing to the Primordial language implementation

These terms apply to the `language/` tree of this repository: the Python reference
compiler, runtime and CLI (package `primordial`), the Rust native runtime and IR checker
(`primordial/native_src`), the Lean 4 metatheory proofs (`proofs/`) and contract model
(`primordial/proof_resources`), and their specifications, examples, tests and documentation.
Primordial is publicly released under a unified **GNU AGPL-3.0 + Commercial dual-licensing**
model ([`../LICENSE`](../LICENSE), [`LICENSE`](LICENSE), [`../COMMERCIAL_LICENSE.md`](../COMMERCIAL_LICENSE.md)).

## 1. License of contributions: GNU AGPL-3.0 + Commercial dual-licensing

The implementation is dual-licensed under the **GNU Affero General Public License, Version 3
or later (`AGPL-3.0-or-later`)** ([`LICENSE`](LICENSE), [`NOTICE`](NOTICE)) for open-source
and academic use, with commercial licensing available directly from LoveSpark / Joona Mitro
Miikael Tyrninoksa ([`../COMMERCIAL_LICENSE.md`](../COMMERCIAL_LICENSE.md)).

- **Inbound license.** Unless you explicitly state otherwise, any Contribution you
  intentionally submit for inclusion in the repository is licensed under
  `AGPL-3.0-or-later` (and, where you expressly agree for dual-licensed inclusion, under the
  project's commercial dual-licensing terms).
- **No copyright assignment.** You keep the copyright in your Contribution. The
  `Copyright 2026 Joona Tyrninoksa` line in `NOTICE` names the project's copyright holder for
  the implementation as a whole and is not changed by a contribution; it does not claim your
  work as the owner's.

## 2. Attestation: Developer Certificate of Origin 1.1

Every commit must carry a sign-off trailer:

```
Signed-off-by: Your Name <you@example.com>
```

`git commit -s` adds it from your Git identity. The trailer means that you certify the
**Developer Certificate of Origin, Version 1.1**, published at
<https://developercertificate.org/>. In short, you certify that you have the right to
submit the contribution under the project's open source license: either you wrote it, or it
is based on prior work under a compatible open source license, or it was provided to you by
someone who certified one of those, and you understand that the contribution and your
sign-off are public and kept with the project indefinitely. Read the certificate itself
before your first sign-off; this paragraph is a summary, not the text.

Rules that follow from it:

- Use a real name and a working address. Anonymous or pseudonymous sign-offs are not
  accepted, because the sign-off is the provenance record.
- A commit without `Signed-off-by:` is not merged. There is no retroactive bulk sign-off;
  amend or rewrite the commits.
- The sign-off is an attestation of your right to submit, not a transfer: see section 1.

## 3. Agent-assisted work

Much of this implementation was written by coding agents acting for the owner, and that is
expected to continue. The terms do not change for it:

- **The human submitter signs off.** If you used an agent (or any other tool) to produce
  part or all of a change, you review it, you submit it, and your `Signed-off-by:` certifies
  the DCO for it. The agent is not a party to the contribution and cannot certify anything.
  You are responsible for the provenance of what the agent produced, including that it did
  not reproduce third-party code under incompatible terms (section 4).
- **No `Co-Authored-By:` lines.** This is the owner's standing rule in
  [AGENTS.md](AGENTS.md): commits name the human submitter only. Which agent did what is
  recorded descriptively in the implementation records (`REMEMBRANCE.md`, lane receipts under
  `reports/`); that record is history, not a rights claim.
- **Agents working in this repository follow `AGENTS.md`** and any lane instructions they are
  given, and never commit or push on their own initiative; the owner or the human running
  them does, with their own sign-off.

## 4. Third-party material in a contribution

- Any copied file or excerpt keeps its original copyright and license notice, is listed in
  `NOTICE` (for Apache-style attribution) or in the relevant resource directory with a
  `SOURCE.json`-style provenance record (URL, reference, SHA-256), as the notice resources
  under `primordial/notice_resources/` are. Say in the commit message where it came from.
- Code under a license that is incompatible with `AGPL-3.0-or-later` redistribution
  (proprietary or license-conflicting code, for example) is not accepted into `language/`.
- A new Rust dependency changes the third-party notice bundle that compiled programs must
  ship. Run `primordial notices --output DIR` and make sure the bundle stays `complete`
  (or record the unresolved item honestly); `tests/test_distribution.py` checks this.
- Captured provider responses, screenshots and other material of mixed provenance belong
  under `reports/`, `validation/` or `live-trials/`, which the package excludes.

## 5. Repository rules a contribution must meet

These are the working rules of [AGENTS.md](AGENTS.md); a change that ignores them is not
ready, whatever its license state.

1. **Read first.** `REMEMBRANCE.md`, `SPEC.md`, `ROADMAP.md` and `VALIDATION.md` before
   changing anything; the design notes under `design/` for the area you touch.
2. **Design before code.** Nontrivial work gets a dated section in the relevant
   `design/<area>.md` (research, decisions, plan and tests) before product code, and
   `research.md`/`plan.md` are kept current.
3. **One canonical way, no ambient authority.** New syntax needs a real blocked program,
   semantics, negative tests and a simplicity review. Source programs cannot evaluate Python,
   import host code, choose database paths or grant themselves effects. Keep the core small.
4. **Tests are run, not described.** `python3 -m unittest discover -s language/tests -v`
   with Rust installed; native conformance skips are not passes. Never weaken an assertion,
   oracle, fixture or benchmark protocol to obtain a pass. New diagnostic codes are
   registered in `design/editor/diagnostic-codes.json`. Every Python, Rust, and Lean source
   file under `language/` begins with `SPDX-License-Identifier: AGPL-3.0-or-later` (after the
   shebang line, if any); `tests/test_spdx_headers.py` enforces it and
   `python3 language/tools/spdx_headers.py --apply` adds it to new files. Do not add
   copyright lines to source files; `NOTICE` carries the copyright.
5. **Records.** Update `REMEMBRANCE.md`, `VALIDATION.md` and the root
   `BUGS_AND_ITERATIONS.md` with decisions, actual results and remaining limits, or, when
   working as a parallel lane, put the text for them in your receipt under
   `reports/<lane>.md` (Summary, Implemented, Left Undone, Files Changed, Verification,
   Guidance Suggestions, Shared record snippets) with evidence under `reports/<lane>/`.
   Preserve failed attempts. Never claim a test, render, build or review happened without
   evidence from this session.
6. **Honest boundaries.** Native checker is not native execution; tests are not proofs;
   provenance is not truth; a passing suite is not a release. No paid API or live external
   action is needed for the core suite, and none is run without the owner's explicit
   instruction.
7. **Hygiene.** Inspect the diff for state databases, generated binaries, credentials and
   unrelated research changes before submitting. Write home directories as `~` in anything
   saved under the repository.

## 6. How to submit

Open a pull request against `https://github.com/Joona-t/primordial` with clean, signed-off
commits (`git commit -s`), passing tests across both Python and Rust AOT engines, and passing
Lean 4 proof verification (`python3 language/proofs/check.py --lean <path-to-lean>`).
