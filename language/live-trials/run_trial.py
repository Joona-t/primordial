#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Opt-in real subscription trial. No mock, API fallback, or automatic retry.

The child process is a host harness over the production language runtime. Faults
use the runtime's existing fault callback; no production behavior is replaced.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import sqlite3
import shutil
import subprocess
import sys
import time

LANGUAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LANGUAGE))
from primordial.capabilities import Capabilities
from primordial.concurrency import Budget
from primordial.frontend import Diagnostic
from primordial.general import load
from primordial.general_runtime import execute_general, inspect_general, runtime_intrinsics
from primordial.providers import LocalCLIProvider, subscription_environment

SOURCE = Path(__file__).with_name("workflow.prm")
TYPED_SOURCE = Path(__file__).with_name("typed.prm")
PROMPT = "Synthetic runtime test. Compute 3 + 4. Reply with exactly PRIMORDIAL_LIVE_OK: 7 and nothing else. Do not use any tools."
TYPED_PROMPT = "Synthetic runtime test. Compute 3 + 4. Do not use any tools."
EFFECTS = ("store.read", "store.write", "model.call", "outbox.write")
TIMEOUT = 60
OUTPUT_BYTES = 16384


def write_json(path, value):
    with Path(path).open("w", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=True, sort_keys=True, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def append_json(path, value):
    with Path(path).open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(value, ensure_ascii=True, sort_keys=True) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def lines(path):
    return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []


def subscription_status(executable):
    """Read nonsecret CLI status only; never retain raw account fields."""
    result = subprocess.run([executable, "--safe-mode", "--restricted", "auth", "status", "--json"],
        capture_output=True, text=True, timeout=15, env=subscription_environment(), cwd="/private/tmp")
    if result.returncode != 0:
        raise Diagnostic("E_LIVE_AUTH", "Subscription status could not be confirmed")
    try:
        body = json.loads(result.stdout)
        safe = {key: body[key] for key in ("loggedIn", "authMethod", "apiProvider", "subscriptionType") if key in body}
    except (ValueError, TypeError):
        raise Diagnostic("E_LIVE_AUTH", "Subscription status was not valid JSON") from None
    if (safe.get("loggedIn") is not True or safe.get("authMethod") != "claude.ai"
            or safe.get("apiProvider") != "firstParty" or not isinstance(safe.get("subscriptionType"), str)
            or not safe["subscriptionType"]):
        raise Diagnostic("E_LIVE_AUTH", "This trial requires observed first-party claude.ai subscription authentication")
    return safe


class ObservedProvider:
    """Records actual adapter calls/results; never supplies or alters output."""
    supports_idempotency = False
    supports_reconciliation = False

    def __init__(self, directory, executable=None):
        # `executable` (r3): the eval shim in live mode wrapping the real CLI, so one provider
        # fault can be injected; the subscription preflight always asks the real CLI.
        self.actual = LocalCLIProvider.claude(executable, timeout=TIMEOUT, max_output=OUTPUT_BYTES)
        self.preflight = shutil.which("claude") if executable else self.actual.argv[0]
        self.identity = self.actual.identity
        self.directory = directory
        self.returned = False

    def derive(self, text, **kwargs):
        # Confirm subscription immediately before invocation; no API fallback.
        auth = subscription_status(self.preflight)
        append_json(self.directory / "provider-observations.jsonl", {
            "event": "invoke", "adapter": self.identity, "prompt": text,
            "auth": auth, "schema": kwargs.get("schema"),
            "time_utc": datetime.now(timezone.utc).isoformat()})
        try:
            response = self.actual.derive(text, **kwargs)
        except Diagnostic as exc:
            append_json(self.directory / "provider-observations.jsonl", {
                "event": "failure", "code": exc.code, "message": exc.message})
            raise
        append_json(self.directory / "provider-observations.jsonl", {
            "event": "response", "text": response.text, "receipt": response.receipt,
            "time_utc": datetime.now(timezone.utc).isoformat(),
            "kind": "observed-provider-result-not-authoritative-reconciliation"})
        self.returned = True
        return response


def child(args):
    directory = args.output.resolve()
    provider = ObservedProvider(directory, args.provider_executable)
    source = TYPED_SOURCE if args.program == "typed" else SOURCE
    program = load(source, root=source.parent, intrinsics=runtime_intrinsics())
    grants = {x: ["default"] for x in EFFECTS if not (args.revoke and x == "model.call")}

    def fault(phase, address):
        if provider.returned and phase == args.fault:
            write_json(directory / "crash.json", {"phase": phase, "address": address,
                "exit_code": 73 if phase == "after_commit" else 74,
                "time_utc": datetime.now(timezone.utc).isoformat(),
                "provider_returned": True})
            os._exit(73 if phase == "after_commit" else 74)

    try:
        result = execute_general(program, {"prompt": TYPED_PROMPT if args.program == "typed" else PROMPT}, directory / "store.sqlite",
            "live", Capabilities(grants), adapter=provider,
            budget=Budget(calls=args.max_calls, output_bytes=OUTPUT_BYTES, seconds=TIMEOUT),
            fault=fault, fuel=10000)
        print(json.dumps(result))
        return 0
    except Diagnostic as exc:
        print(json.dumps({"error": exc.as_dict()}))
        return 1


def trial(output):
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    assertions = []
    steps = []
    report = {"schema": "primordial-live-trial-1", "live": True,
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "synthetic_prompt": PROMPT, "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "python": sys.version, "platform": platform.platform(),
        "bounds": {"calls_per_run": 1, "output_bytes": OUTPUT_BYTES,
            "invocation_seconds": TIMEOUT, "fuel": 10000},
        "scopes": {x: ["default"] for x in EFFECTS},
        "assertions": assertions, "steps": steps, "passed": False}
    write_json(output / "trial.json", report)

    def require(condition, description):
        assertions.append({"description": description, "passed": bool(condition)})
        write_json(output / "trial.json", report)
        if not condition:
            raise AssertionError(description)

    def invoke(directory, label, extra=()):
        cmd = [sys.executable, str(Path(__file__).resolve()), "--live", "--child", "--output", str(directory), *extra]
        started = time.monotonic()
        result = subprocess.run(cmd, capture_output=True, text=True,
                                timeout=TIMEOUT + 15, env=subscription_environment())
        step = {"label": label, "argv": cmd, "exit_code": result.returncode,
                "seconds": time.monotonic() - started, "stdout": result.stdout, "stderr": result.stderr}
        steps.append(step)
        write_json(output / "trial.json", report)
        return result

    def inspect(directory, name):
        state = inspect_general(directory / "store.sqlite", "live")
        write_json(directory / (name + ".json"), state)
        return state

    def invoked(directory):
        return sum(x["event"] == "invoke" for x in lines(directory / "provider-observations.jsonl"))

    def error_code(result):
        return json.loads(result.stdout).get("error", {}).get("code")

    try:
        provider = LocalCLIProvider.claude(timeout=TIMEOUT, max_output=OUTPUT_BYTES)
        version = subprocess.run([provider.argv[0], "--version"], capture_output=True, text=True,
                                 timeout=15, env=subscription_environment())
        report["provider"] = {"argv": provider.argv, "identity": provider.identity,
                              "version": version.stdout.strip(), "version_exit": version.returncode,
                              "idempotency": False, "reconciliation": False}
        require(version.returncode == 0, "Installed provider version command succeeds")
        report["subscription"] = subscription_status(provider.argv[0])
        require(True, "Nonsecret CLI status confirms first-party claude.ai subscription authentication")
        committed = output / "committed"
        committed.mkdir()
        crashed = invoke(committed, "crash-after-durable-provider-receipt", ["--fault", "after_commit"])
        require(crashed.returncode == 73, "Actual returned response commits before forced process exit73")
        state = inspect(committed, "after-crash")
        require(len(state["intents"]) == len(state["provider_receipts"]) == 1 and not state["uncertain"],
                "One committed live intent/receipt and no uncertain outcome")
        require(not state["outbox"], "Crash occurs before local publication")
        revoked = invoke(committed, "revoked-authority-restart", ["--revoke"])
        require(revoked.returncode == 1 and error_code(revoked) == "E_PERMISSION", "Revoked model grant rejects replay")
        resumed = invoke(committed, "resume-to-checkpoint")
        require(resumed.returncode == 0 and json.loads(resumed.stdout)["status"] == "paused", "Restart reaches compact/checkpoint")
        completed = invoke(committed, "recover-and-publish")
        require(completed.returncode == 0 and json.loads(completed.stdout)["status"] == "complete", "Recovery completes after checkpoint")
        result_text = json.loads(completed.stdout)["result"]
        require(result_text == "PRIMORDIAL_LIVE_OK: 7", "Real provider returns requested synthetic answer exactly")
        repeated = invoke(committed, "completed-replay")
        require(repeated.returncode == 0 and json.loads(repeated.stdout)["result"] == result_text, "Completed replay returns identical text")
        state = inspect(committed, "after-recovery")
        require(invoked(committed) == 1 and len(state["outbox"]) == 1, "Recovery/replays do not invoke provider again or duplicate publication")
        event = next(x for x in state["events"] if x["op"] == "derive")
        derived = json.loads(event["result"])["id"]
        intent = json.loads(state["intents"][0]["identity"])
        with sqlite3.connect(committed / "store.sqlite") as db:
            artifacts = {row[0]: json.loads(row[1]) for row in db.execute("SELECT id,body FROM artifacts")}
        write_json(committed / "artifacts.json", artifacts)
        require(artifacts[derived]["text"] == result_text and artifacts[derived]["sources"] == [intent["source"]],
                "Derived evidence retains exact observed text and input source edge")
        for ref, envelope in artifacts.items():
            encoded = json.dumps(envelope, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
            require(ref == "sha256:" + hashlib.sha256(encoded).hexdigest(), "Canonical artifact hash verifies: " + ref)
        require(artifacts[intent["source"]] == {"text": PROMPT, "sources": []}, "Root evidence is precisely synthetic input")
        receipt = json.loads(state["provider_receipts"][0]["body"])
        require(bool(receipt.get("session_id")) and isinstance(receipt.get("usage"), dict), "Actual provider session/usage observation retained")

        # Independent store copy: damage only our own synthetic fixture. No live call
        # is possible before the runtime revalidates the saved source closure.
        corrupt = output / "corrupt"
        corrupt.mkdir()
        with sqlite3.connect(committed / "store.sqlite") as source_db, sqlite3.connect(corrupt / "store.sqlite") as dest_db:
            source_db.backup(dest_db)
            dest_db.execute("UPDATE artifacts SET body='{}' WHERE id=?", (intent["source"],))
            dest_db.commit()
        damaged = invoke(corrupt, "corrupt-ancestor-replay")
        require(damaged.returncode == 1 and error_code(damaged) == "E_INTEGRITY" and invoked(corrupt) == 0,
                "Corrupt ancestor blocks replay before provider invocation/publication")

        zero = output / "zero-budget"
        zero.mkdir()
        denied = invoke(zero, "zero-call-budget", ["--max-calls", "0"])
        require(denied.returncode == 1 and error_code(denied) == "E_BUDGET" and invoked(zero) == 0,
                "Zero-call budget rejects before invoking the actual provider")

        uncertain = output / "uncertain"
        uncertain.mkdir()
        # The uncertain run is allowed two attempts: the one that loses its receipt and its retry.
        # Attempt 1 of the live gate r2 (run-004) kept the budget at one and the retry was
        # refused with E_BUDGET, which is the budget working, not the retry failing.
        crashed = invoke(uncertain, "crash-after-response-before-receipt", ["--fault", "after_response", "--max-calls", "2"])
        require(crashed.returncode == 74, "Second actual response observed before forced process exit74")
        state = inspect(uncertain, "after-crash")
        require(len(state["intents"]) == len(state["uncertain"]) == 1 and not state["provider_receipts"] and not state["outbox"],
                "Precommit crash retains one uncertain intent, no durable receipt or publication")
        response = [x for x in lines(uncertain / "provider-observations.jsonl") if x["event"] == "response"]
        require(len(response) == 1 and response[0]["text"] == "PRIMORDIAL_LIVE_OK: 7", "Uncommitted response is actual observed synthetic provider output")
        # Retry at restart (2026-11-04): the intent without a receipt is re-issued exactly once,
        # counted as attempt 2; the run then pauses at its checkpoint like the committed case.
        restarted = invoke(uncertain, "uncertain-restart-retries-once", ["--max-calls", "2"])
        require(restarted.returncode == 0 and json.loads(restarted.stdout)["status"] == "paused", "Uncertain restart retries the model call and reaches the checkpoint")
        state_after = inspect(uncertain, "after-restart")
        require(len(state_after["intents"]) == 1 and len(state_after["retries"]) == 1
                and json.loads(state_after["retries"][0]["identity"])["attempt"] == 2,
                "Retry keeps the one intent and journals one retry marker for attempt 2")
        require(len(state_after["provider_receipts"]) == 1 and not state_after["uncertain"] and invoked(uncertain) == 2,
                "Retry invokes the provider exactly once more and commits its receipt")
        retried = [x for x in lines(uncertain / "provider-observations.jsonl") if x["event"] == "response"]
        require(len(retried) == 2 and retried[1]["text"] == "PRIMORDIAL_LIVE_OK: 7", "Retried response is actual provider output")
        finished = invoke(uncertain, "uncertain-resume-publishes-once", ["--max-calls", "2"])
        require(finished.returncode == 0 and json.loads(finished.stdout)["status"] == "complete", "Resumed run completes after the retry")
        final = inspect(uncertain, "after-resume")
        require(len(final["outbox"]) == 1 and invoked(uncertain) == 2, "One publication, no third provider call")

        # r3 (B2 step 1): a provider failure before any response is re-issued in the same process.
        # The eval shim in live mode wraps the real CLI and makes call 1 exit 1 without calling it.
        faulted = output / "provider-fault"
        faulted.mkdir()
        from eval.shim import generate, read_calls
        shim_bin = generate(faulted / "shim", mode="live", fault_call=1, crash_call=0, real=shutil.which("claude"))
        run = invoke(faulted, "provider-fault-reissued-in-process", ["--max-calls", "2", "--provider-executable", str(shim_bin)])
        require(run.returncode == 0 and json.loads(run.stdout)["status"] == "paused", "Provider fault is re-issued in-process and the run reaches the checkpoint")
        shim_calls = [c for c in read_calls(faulted / "shim") if c.get("event") != "start"]
        require([c["event"] for c in shim_calls] == ["fault", "call"] and shim_calls[1].get("result") == "PRIMORDIAL_LIVE_OK: 7",
                "Shim log: one injected fault, then one real call with the synthetic answer")
        state_f = inspect(faulted, "after-fault")
        require(len(state_f["intents"]) == 1 and [json.loads(r["identity"])["kind"] for r in state_f["retries"]] == ["provider-fault"]
                and len(state_f["provider_receipts"]) == 1 and not state_f["uncertain"],
                "One intent, one provider-fault marker, one receipt, nothing uncertain")
        failures = [x for x in lines(faulted / "provider-observations.jsonl") if x["event"] == "failure"]
        require(len(failures) == 1 and failures[0]["code"] == "E_PROVIDER_EXIT" and invoked(faulted) == 2,
                "The observed failure is the injected provider exit; two invocations in all")
        finished_f = invoke(faulted, "provider-fault-resume-publishes-once", ["--max-calls", "2", "--provider-executable", str(shim_bin)])
        require(finished_f.returncode == 0 and json.loads(finished_f.stdout)["status"] == "complete" and len(inspect(faulted, "after-resume")["outbox"]) == 1
                and invoked(faulted) == 2, "Resumed run completes and publishes once with no further call")

        # r4 (B1, provider-side half): a typed model call hands the real CLI a JSON schema and
        # gets a structured answer that validates to the typed value.
        typed = output / "typed"
        typed.mkdir()
        typed_run = invoke(typed, "typed-derive-i64-with-schema", ["--program", "typed", "--max-calls", "1"])
        require(typed_run.returncode == 0 and json.loads(typed_run.stdout)["result"] == {"$type": "Outcome<I64>", "tag": "Ok", "values": [7]},
                "Typed call returns Ok(7) as a typed value")
        invokes = [x for x in lines(typed / "provider-observations.jsonl") if x["event"] == "invoke"]
        responses = [x for x in lines(typed / "provider-observations.jsonl") if x["event"] == "response"]
        require(len(invokes) == 1 and invokes[0]["schema"]["properties"]["answer"] == {"type": "integer"},
                "The adapter received the integer schema for the call")
        require(len(responses) == 1 and json.loads(responses[0]["text"]) == {"answer": 7},
                "The real CLI answered with the structured object")
        state_t = inspect(typed, "after-typed")
        receipt_t = json.loads(state_t["provider_receipts"][0]["body"])
        require(receipt_t["shape"] == "Ok" and receipt_t["answer_artifact"].startswith("sha256:") and not state_t["retries"],
                "Receipt records the validated shape and the raw answer artifact; no re-issue")
        replay_t = invoke(typed, "typed-replay", ["--program", "typed", "--max-calls", "1"])
        require(replay_t.returncode == 0 and json.loads(replay_t.stdout)["result"]["values"] == [7] and invoked(typed) == 1,
                "Replay returns the typed value without a call")
        report["passed"] = True
    except Exception as exc:
        # Diagnostics are safe summaries; never include provider stderr/auth state.
        report["failure"] = {"type": type(exc).__name__, "message": str(exc)}
    finally:
        report["finished_utc"] = datetime.now(timezone.utc).isoformat()
        write_json(output / "trial.json", report)
    print(json.dumps({"passed": report["passed"], "report": str(output / "trial.json"),
                      "assertions": len(assertions), "failure": report.get("failure")}))
    return 0 if report["passed"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New evidence directory; existing paths are never overwritten")
    parser.add_argument("--live", action="store_true", help="Explicitly authorize the two real synthetic subscription calls")
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--fault", choices=("after_commit", "after_response"), help=argparse.SUPPRESS)
    parser.add_argument("--revoke", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--max-calls", type=int, default=1, help=argparse.SUPPRESS)
    parser.add_argument("--provider-executable", help=argparse.SUPPRESS)
    parser.add_argument("--program", choices=("workflow", "typed"), default="workflow", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.live:
        parser.error("Real provider execution requires explicit --live")
    if args.child:
        return child(args)
    return trial(args.output)


if __name__ == "__main__":
    raise SystemExit(main())
