# Owner decision: language distribution terms

> **Superseded 2026-12-26:** On 2026-12-26, the owner (Joona Mitro Miikael Tyrninoksa) superseded the October 2026 private Apache-2.0 draft below and publicly released `Joona-t/primordial` (including `language/`) under **GNU AGPL-3.0 + Commercial Dual License** (`LICENSE`, `language/LICENSE`, `COMMERCIAL_LICENSE.md`). The original October 2026 note is preserved below for historical provenance only.

Status: owner selected Apache-2.0 on 2026-10-26 in an explicit answer to the
licensing question. License text/metadata will be applied and validated during the
distribution/licensing stage; no public release is authorized. This decision concerns the
new `language/` implementation and its packaging; it does not silently relicense
pre-existing research code or third-party dependencies.

Recommended starting choice: **Apache-2.0**, for broad reuse with an explicit
contributor patent grant and notice requirements. It permits proprietary derivatives,
so it does not force improvements to remain public. [Official terms](https://www.apache.org/licenses/LICENSE-2.0)

Alternatives:

| Choice | Main tradeoff |
|---|---|
| MIT | Short permissive terms requiring preservation of the copyright/license notice; permits closed derivatives. [Terms](https://opensource.org/license/mit) |
| GPL-3.0-only | Distributed covered derivatives carry copyleft/source obligations, supporting shared improvements. Private use is different from distribution; network-only interaction is not itself conveying under GPLv3. Runtime code copied or linked into generated applications needs an explicit licensing analysis before promising unrestricted generated applications. [Terms](https://opensource.org/license/gpl-3.0) |

The selected Apache-2.0 license text and matching package metadata will be prepared
locally during distribution/licensing work. Dependency notices and inherited rights remain separately tracked.
An owner choice here is not permission to publish or push a release. Owner answer: “Apache-2.0 (Recommended): permissive reuse with explicit patent terms;
closed derivatives allowed.” The acceptance gate still requires implementation and
validation of the matching text, metadata and notices.
