# Owner decision: language distribution terms

Status: proposal only; no license applied and no release authorized. The roadmap
explicitly reserves a licensing decision for the owner. This proposal concerns the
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

The selected license text and packaging metadata will be prepared locally after the
owner chooses. Dependency notices and inherited rights remain separately tracked.
An owner choice here is not permission to publish or push a release. No answer means
this acceptance gate stays pending while implementation continues.
