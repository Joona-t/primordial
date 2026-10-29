# SPDX-License-Identifier: Apache-2.0
"""bench_scrutiny_r2_iter1_revalidation_r3 (copied from validation/bench_scrutiny_r2_iter1_revalidation_r2/probes/host_grammar_probe.py, unchanged logic; only this docstring line differs): O3 (one host-option grammar) on both engines through the shipped CLI: the
repair's pinned shapes plus spellings the pins do not cover (C0 control and Unicode whitespace around counters, signs,
radix/exponent forms, u64 saturation, --timeout float grammar), duplicates in every position and with/without --json,
double faults, and the durable path (refused budgets must leave no store on either engine).

Usage: python3 host_grammar_probe.py <results.json>"""
import json, pathlib, subprocess, sys
from common import *
out = sys.argv[1]; records = []; notes = {}
src = PROGRAMS / "hg.prm"
src.write_text("module hg;\n\ntask main(n: I64) -> I64 effects [] { return n + 1; }\n", encoding="utf-8")
binary, receipt, rc = compile_native(src, "hg"); lockfile, _ = lock(src, "hg")
notes["compile_exit"] = rc
IN = ["--inputs", '{"n": 1}']
def cmp(cid, args, note=None): records.append(compare(cid, src, binary, args, note=note))
# pure path: counters and integers
for val in ["NaN", "1.5", "-5", "1_0", "５", "", "0", "+100000", " 100000 ", "99999999999999999999999", "18446744073709551616",
            "\x1f5", "\x1c5", "\x1d5", "\x1e5", "\t5\n", " 5", "　5", " 5", "\u00855", "5​", "+ 5", "++5", "+-5", "-0", "0x10", "1e3",
            "٥", "00000", "0x", "+", " ", "٠٥"] :
    cmp("fuel:" + repr(val), [*IN, "--fuel", val])
for val in ["ten", "1_0", " 5", "5 ", "99999999999999999999999", "0", "257", "-1", "+5", "+256", "-0", "00005", "+0", "1.0", "\x1f5", "５", "", "+", "-", "256", "1", "9223372036854775808", "-9223372036854775808"]:
    cmp("depth:" + repr(val), [*IN, "--depth-limit", val])
# duplicates and positions (compare() always puts --json first)
cmp("dup-fuel", [*IN, "--fuel", "5", "--fuel", "6"]); cmp("dup-depth", [*IN, "--depth-limit", "5", "--depth-limit", "6"])
cmp("dup-json", [*IN, "--json"]); cmp("dup-entry", [*IN, "--entry", "main", "--entry", "main"]); cmp("dup-allow", [*IN, "--allow", "", "--allow", ""])
cmp("dup-lock", [*IN, "--lock", str(lockfile), "--lock", str(lockfile)]); cmp("dup-inputs", [*IN, "--inputs", "{}"])
cmp("dup-fuel-bad-then-good", [*IN, "--fuel", "NaN", "--fuel", "6"], "which fault wins: the spelling or the repeat"); cmp("dup-fuel-good-then-bad", [*IN, "--fuel", "6", "--fuel", "NaN"])
cmp("inputs-and-input-file", [*IN, "--input-file", str(src)], "argparse mutual exclusion vs the binary")
# --json last / absent
def raw_pair(cid, ref_args, nat_args, note=None):
    r = cli("run", str(src), *ref_args); n = subprocess.run([str(binary), *nat_args], cwd=LANG, env=ENV, capture_output=True, text=True, timeout=600)
    rn, _ = normalize(r.stdout); nn, _ = normalize(n.stdout)
    rec = {"id": cid, "reference": {"exit": r.returncode, "normalized": rn, "stderr": tilde(r.stderr[-300:])}, "native": {"exit": n.returncode, "normalized": nn, "stderr": tilde(n.stderr[-300:])},
           "equal": r.returncode == n.returncode and rn == nn and (rn is not None or r.stderr.strip() == n.stderr.strip())}
    if note: rec["note"] = note
    records.append(rec)
raw_pair("json-last-dup-fuel", [*IN, "--fuel", "1", "--fuel", "2", "--json"], [*IN, "--fuel", "1", "--fuel", "2", "--json"])
raw_pair("json-last-fuel-nan", [*IN, "--fuel", "NaN", "--json"], [*IN, "--fuel", "NaN", "--json"])
raw_pair("text-mode-dup-fuel", [*IN, "--fuel", "1", "--fuel", "2"], [*IN, "--fuel", "1", "--fuel", "2"], "no --json: stderr text and exit status compared")
raw_pair("text-mode-fuel-nan", [*IN, "--fuel", "NaN"], [*IN, "--fuel", "NaN"])
raw_pair("text-mode-depth-ten", [*IN, "--depth-limit", "ten"], [*IN, "--depth-limit", "ten"])
# double faults (documented not fixed): recorded, not hidden
cmp("double-fuel-nan-unknown-entry", [*IN, "--fuel", "NaN", "--entry", "nope"], "receipt: not fixed, order differs")
cmp("double-fuel-nan-bad-input", ["--inputs", '{"n": "x"}', "--fuel", "NaN"], "receipt: not fixed, order differs")
cmp("double-fuel-0-bad-input", ["--inputs", '{"n": "x"}', "--fuel", "0"])
cmp("double-depth-ten-unknown-entry", [*IN, "--depth-limit", "ten", "--entry", "nope"])
cmp("double-fuel-nan-depth-ten", [*IN, "--fuel", "NaN", "--depth-limit", "ten"], "two bad budgets: which is named first")
cmp("double-depth-ten-fuel-nan", [*IN, "--depth-limit", "ten", "--fuel", "NaN"])
cmp("double-fuel-0-depth-0", [*IN, "--fuel", "0", "--depth-limit", "0"])
# durable path: refused budgets leave no store
def durable(cid, flags, note=None):
    rs, ns = SCRATCH / "stores" / (cid.replace(":", "_").replace("/", "_") + "-ref.sqlite"), SCRATCH / "stores" / (cid.replace(":", "_").replace("/", "_") + "-nat.sqlite")
    rs.parent.mkdir(exist_ok=True)
    for s in (rs, ns):
        if s.exists(): s.unlink()
    common = [*IN, "--lock", str(lockfile), "--run-id", "r1", *flags]
    ref = run_ref(src, [*common, "--store", str(rs)]); nat = run_native(binary, [*common, "--store", str(ns)])
    rn, _ = normalize(ref["stdout"]); nn, _ = normalize(nat["stdout"])
    rec = {"id": "durable-" + cid, "args": [tilde(a) for a in flags], "reference": {"exit": ref["exit"], "normalized": rn, "store_exists": rs.exists()}, "native": {"exit": nat["exit"], "normalized": nn, "store_exists": ns.exists()},
           "equal": rn == nn and ref["exit"] == nat["exit"] and rs.exists() == ns.exists()}
    if note: rec["note"] = note
    records.append(rec)
durable("control", [])
for val in ["abc", "1.5", "-1", "1", "2", "18446744073709551616", " 7 ", "\x1f7", "+7", "1_0", "７", "0"]:
    durable("max-calls:" + repr(val), ["--max-calls", val])
for val in ["x", "+0", "0", "1", "\x1f1", "1e3"]:
    durable("max-output-bytes:" + repr(val), ["--max-output-bytes", val])
for val in ["abc", "1_0", "nan", "-nan", "NaN", "0", "-0", "1e400", "1e-400", ".5e1", "5.", "5", "INF", "inf", "-inf", "Infinity", "0x1p3", " 5", "+5", "1e3", "1E3", "1.", ".5", "5e", "5e+", "0.0001", "1,5", "60"]:
    durable("timeout:" + repr(val), ["--timeout", val])
durable("dup-max-calls", ["--max-calls", "1", "--max-calls", "2"]); durable("dup-timeout", ["--timeout", "1", "--timeout", "2"]); durable("dup-store-flag-ref-only", [], None)
durable("fuel-nan", ["--fuel", "NaN"], "pure-path grammar on the durable path"); durable("depth-ten", ["--depth-limit", "ten"]); durable("fuel-0", ["--fuel", "0"])
durable("fuel-nan-and-max-calls-abc", ["--fuel", "NaN", "--max-calls", "abc"], "two budgets: which is named"); durable("max-calls-abc-and-timeout-abc", ["--max-calls", "abc", "--timeout", "abc"])
durable("bad-caps-file-and-max-calls-abc", ["--capabilities", str(SCRATCH / "no-such-caps.json"), "--max-calls", "abc"], "receipt: E_HOST_IO OS text differs by design")
summary = write_results(out, records, notes)
print(json.dumps(summary, indent=1, ensure_ascii=False).replace(HOME, "~"))
for r in records:
    if not r["equal"]:
        print("UNEQUAL", r["id"], "| ref", r["reference"]["exit"], (r["reference"]["normalized"] or r["reference"].get("stderr") or "")[:200].replace(HOME, "~"), "| nat", r["native"]["exit"], (r["native"]["normalized"] or r["native"].get("stderr") or "")[:200].replace(HOME, "~"))
