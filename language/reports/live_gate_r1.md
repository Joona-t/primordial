# live_gate_r1 — VAL-E-LIVE, owner-authorised run (2026-10-31)

Goal reset step 1 (owner, 2026-10-31, in chat): "I authorize VAL-E-LIVE now: set `PRIMORDIAL_LIVE_TRIAL=1`
and run `test_provider_live` and whatever the gate specifies, using my local `claude` and `codex`
subprocesses only. No paid API. Record every call made, its cost in minutes, and the verdict."
Run by the integrating session (Claude) solo, on the branch `claude/primordial-language-continue` at
`1e9b0f1`. **Self-run evidence; not independently validated.**

## Verdict

**VAL-E-LIVE: PASS on attempt 1 of 3.** The opt-in test ran the live harness through the production
reference runtime against the installed Claude CLI with first-party subscription authentication:
23 of 23 assertions passed, two real provider calls, both returned exactly `PRIMORDIAL_LIVE_OK: 7`,
both forced-crash windows behaved as designed (committed receipt survives and replays without a second
call; uncommitted response leaves one uncertain intent and refuses automatic retry). Wall time 7.9 s.

## What the gate specifies and what ran

The gate is `language/design/live.md` (plan steps 1–5) and `language/live-trials/README.md`; the test is
`language/tests/test_provider_live.py`, which runs `live-trials/run_trial.py --live --output <new dir>`
with a 240 s ceiling. Command, from the repository root:

```
PRIMORDIAL_LIVE_TRIAL=1 PRIMORDIAL_LIVE_OUTPUT=language/live-trials/evidence/run-003 PYTHONPATH=language \
  ~/.local/bin/python3.11 -m unittest discover -s language/tests -p test_provider_live.py -v
```

Log `reports/live_gate_r1/attempt-1-py311.log` (`Ran 1 test in 7.879s`, `OK`, `rc=0`); load before and
after in `attempt-1-load.txt` (1-minute averages 4.14 → 4.21; four Blender processes were running, the
machine was not quiet, which does not bear on this gate). Evidence `language/live-trials/evidence/run-003/`
(`trial.json` 23 assertions, `committed/`, `uncertain/`, `corrupt/`, `zero-budget/`; the SQLite journals
stay local by `.gitignore` as in runs 001 and 002). Home paths in `trial.json` step `argv` were scrubbed
to `~` before commit (text substitution only; the record is otherwise as written by the harness).

Interpreter: Python 3.11.17. Provider: `/opt/homebrew/Caskroom/claude-code/2.1.308/claude`
(`claude --version` 2.1.308), executable sha256 `ca923c86ac84b305…` bound into the adapter identity
`claude-subscription-cli-v1:…`, argv `--safe-mode --restricted --tools "" --strict-mcp-config --mcp-config
{"mcpServers":{}} --no-session-persistence --output-format json -p` (every flag confirmed present in the
installed CLI's help before the run). Preflight `claude auth status --json` retained only
`{"apiProvider": "firstParty", "authMethod": "claude.ai", "loggedIn": true, "subscriptionType": "max"}`.
No API key, no paid API, no Codex: the product has no Codex provider adapter and the gate names the Claude
CLI only (owner told in the brief before the run; a Codex adapter would be new code, not added).

## Every call made

| # | Run | Invoke (UTC) | Response (UTC) | Wall | Model (reported) | Usage (input / output / cache write / cache read tokens) | Result |
|---|---|---|---|---|---|---|---|
| 1 | `committed` (exit 73 after the receipt commits) | 09:42:43.35 | 09:42:46.66 | 3.3 s | `claude-opus-5-5` | 2 / 22 / 1395 / 649 | `PRIMORDIAL_LIVE_OK: 7` |
| 2 | `uncertain` (exit 74 after the response, before commit) | 09:42:47.84 | 09:42:50.33 | 2.5 s | `claude-opus-5-5` | 2 / 22 / 338 / 1705 | `PRIMORDIAL_LIVE_OK: 7` |

Cost in minutes: 0.10 min of provider wall time for both calls together, 0.13 min for the whole gate
(09:42:42.68 → 09:42:50.52). Subscription usage is the token counts above as reported by the CLI
(`receipt.usage`, session ids retained in the evidence); no dollar figure is present in these receipts and
none is claimed. The seven other steps (revoked restart, resume, recover-and-publish, completed replay,
corrupt ancestor, zero-call budget, uncertain restart) each took 0.14–0.17 s and made **no** provider call
(assertions "Recovery/replays do not invoke provider again or duplicate publication", "Uncertain restart
leaves journal unchanged and invokes no second call").

## Assertions (23/23)

Version command; non-secret auth status; response commits before exit 73; one committed intent, no
uncertain outcome; crash before publication; revoked grant rejects replay; restart reaches checkpoint;
recovery completes; provider returned the requested text exactly; completed replay identical; no second
invocation and no duplicate publication; evidence keeps the observed text and input edge; two canonical
artifact hashes verify (`sha256:78bdbf80…`, `sha256:0166fa22…`); root evidence is the synthetic input;
session/usage observation retained; corrupt ancestor blocks replay before invocation; zero-call budget
rejects before invocation; second response observed before exit 74; pre-commit crash leaves one uncertain
intent and no receipt or publication; uncertain restart refuses automatic retry; journal unchanged, no
second call; the uncommitted response is the real observed output.

## Limits (unchanged from `design/live.md`)

Two precise interruption windows after the provider child has returned; not arbitrary network-time kills,
not provider exactly-once, not model truth. One synthetic arithmetic prompt, not a real agent task; the
real-task question is step 3 (VAL-X-EVAL). One interpreter (3.11.17); runs 001/002 were on 3.15.0 with CLI
2.1.310 and `claude-opus-5-5` as well. Self-run by the integrator: the gate's independent validation is
still open. Load about 4 during the run (irrelevant to correctness, recorded for completeness).

## Attempts

One. The owner's cap was three with a report on failure; no failure occurred, no cause to fix.
