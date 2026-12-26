# SPDX-License-Identifier: AGPL-3.0-or-later
"""The four measures of design/eval-protocol.md §5, computed from the shim log, the
supervisor log and the task check. Tokens are the CLI's reported `usage`: input,
output, cache-creation and cache-read tokens summed, with the components kept.
"""


def tokens(usage):
    if not isinstance(usage, dict):
        return 0
    return sum(int(usage.get(k, 0) or 0) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))


def _process_of(call, processes):
    """Index (1-based) of the supervised process a shim call belongs to, by pid then by time."""
    for p in processes:
        if call.get("program_pid") == p["pid"] or call.get("ppid") == p["pid"]:
            return p["n"]
    for p in processes:
        if p["start"] - 0.5 <= call.get("start", 0) <= p["end"] + 0.5:
            return p["n"]
    return None


def measures(calls, processes, check, *, fault_call, crash_call):
    # Start rows (amendment 3) mark calls that reached the CLI; one without a matching final row
    # was killed by its caller and its tokens are unknown.
    starts = {c["seq"] for c in calls if c.get("event") == "start"}
    finished = {c["seq"] for c in calls if c.get("event") != "start"}
    abandoned = sorted(starts - finished)
    calls = [c for c in calls if c.get("event") != "start"]
    successes = [c for c in calls if c.get("event") == "call" and c.get("exit") == 0 and c.get("result") is not None]
    crash = next((c for c in calls if c.get("event") == "crash"), None)
    fault = next((c for c in calls if c.get("event") == "fault"), None)
    for c in calls:
        c["_proc"] = _process_of(c, processes)
    first_proc = processes[0]["n"] if processes else 1
    later = [c for c in successes if c.get("_proc") not in (None, first_proc)]

    # Tokens on recovery: everything beyond the minimum, which is one successful call per
    # item. A second successful call for an item, or a failed call that still reported
    # usage, is recovery spend (amendment 1 of §5: the "later processes" phrasing counted
    # remaining work as recovery).
    first_success = {}
    for c in successes:
        first_success.setdefault(c.get("item"), c["seq"])
    minimum = sum(tokens(c.get("usage")) for c in successes if first_success.get(c.get("item")) == c["seq"])
    total_tokens = sum(tokens(c.get("usage")) for c in calls)
    recovery_tokens = total_tokens - minimum
    unavoidable = set()

    # Work lost: successful calls made by a process that did not complete (killed or failed) whose
    # item had to be called again successfully by a later process, plus committed items absent
    # from the end state. By process, not by log order (amendment 7): a call in flight when its
    # parent is killed logs after the kill row and is lost all the same, which fan-out shows.
    lost_processes = {p["n"] for p in processes if p.get("outcome") != "complete"}
    before = [c for c in successes if c.get("_proc") in lost_processes]
    after_items = {c.get("item") for c in successes if c.get("_proc") not in lost_processes}
    redone = [c for c in before if c.get("item") in after_items]
    present = set(check.get("items_present", []))
    absent = [c for c in before if c.get("item") and c["item"] not in present and check.get("items_expected")]
    work_lost = len(redone) + len({c["item"] for c in absent})

    return {
        "completed": bool(check.get("complete")),
        "failing_check": check.get("failing"),
        "side_effects_duplicated": int(check.get("duplicates", 0)),
        "work_lost": work_lost,
        "work_lost_detail": {"redone_items": sorted({c.get("item") for c in redone}), "absent_items": sorted({c["item"] for c in absent})},
        "tokens_recovery": recovery_tokens,
        "tokens_total": total_tokens,
        "tokens_minimum": minimum,
        "calls_later_processes": len(later),
        "calls_total": len(calls),
        "calls_abandoned": abandoned,
        "tokens_unknown": bool(abandoned),
        "calls_successful": len(successes),
        "calls_model": sum(1 for c in calls if c.get("called_model")),
        "processes": len(processes),
        "restarts": sum(1 for p in processes if p.get("outcome") == "restart"),
        "continuations": sum(1 for p in processes if p.get("outcome") == "paused"),
        "final_exit": processes[-1]["exit"] if processes else None,
        "final_outcome": processes[-1]["outcome"] if processes else None,
        "provider_wall_seconds": round(sum(float(c.get("wall") or 0) for c in calls), 3),
        "harness_wall_seconds": round(sum(p["wall"] for p in processes), 3),
        "crash_seen": crash is not None, "fault_seen": fault is not None,
        "expected_crash_call": crash_call, "expected_fault_call": fault_call,
        "diagnostics": [p.get("stdout_tail", "")[-400:] for p in processes if p.get("exit") not in (0, None)],
    }
