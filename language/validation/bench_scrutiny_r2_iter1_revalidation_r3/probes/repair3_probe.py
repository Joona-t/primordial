# SPDX-License-Identifier: Apache-2.0
"""bench_scrutiny_r2_iter1_revalidation_r3: the repair-3 statements under adversarial inputs, both engines through the
shipped CLI. (a) N3 on a three-module package (main -> util -> data): every static module-entry statement lock.rs now
makes (escape spellings, wrong paths, bytes range and type, entry renamed, module renamed, two faults in sorted order),
plus the statements a binary cannot or does not make (module sha/bytes-vs-file, a phantom module, a dropped module).
(b) N2 budget order: every permutation of two and three bad host budgets on the durable path (no store on either engine).
(c) N1: every one of the 25 White_Space code points around a counter completes on both; the 4 C0 separators refuse on both.
Expected outcomes are computed from lockfile.py / host_options.py reading, written beside each case before the run.

Usage: python3 repair3_probe.py <results.json>"""
import itertools, json, pathlib, sys
from common import *
sys.path.insert(0, str(LANG))
from primordial.lockfile import canonical, sha256  # read-only helpers, the same the product uses to write a lock
out = sys.argv[1]; records = []; notes = {}
PKG = PROGRAMS / "pkg3"; PKG.mkdir(parents=True, exist_ok=True)
(PKG / "main.prm").write_text("module main;\nimport util;\n\ntask main(x: I64) -> I64 effects [] { return util::twice(x); }\n", encoding="utf-8")
(PKG / "util.prm").write_text("module util;\nimport data;\n\nfn twice(x: I64) -> I64 { return x + x + data::zero(); }\n", encoding="utf-8")
(PKG / "data.prm").write_text("module data;\n\nfn zero() -> I64 { return 0; }\n", encoding="utf-8")
main = PKG / "main.prm"
binary, receipt, rc = compile_native(main, "pkg3-main"); lockfile, lockdoc = lock(main, "pkg3-main")
notes["compile"] = {"exit": rc, "entry_path": (receipt or {}).get("entry_path"), "binary": (receipt or {}).get("binary_sha256")}
notes["lock_modules"] = sorted(json.loads(lockfile.read_text())["modules"])
IN = ["--inputs", '{"x": 5}']
def tampered(name, mutate):
    doc = json.loads(lockfile.read_text(encoding="utf-8")); mutate(doc)
    body = {k: v for k, v in doc.items() if k != "lock_hash"}; doc["lock_hash"] = sha256(canonical(body).encode("utf-8"))
    p = SCRATCH / "locks" / ("pkg3-" + name + ".lock"); p.write_text(canonical(doc) + "\n", encoding="utf-8"); return p
def setmod(mod, field, val):
    def m(d): d["modules"][mod][field] = val
    return m
def many(*fs):
    def m(d):
        for f in fs: f(d)
    return m
def settop(key, val):
    def m(d): d[key] = val
    return m
def rename(old, new):
    def m(d): d["modules"][new] = d["modules"].pop(old)
    return m
def phantom(d): d["modules"]["zzz"] = {"path": "zzz.prm", "sha256": "0" * 64, "bytes": 0, "imports": []}
def drop(mod):
    def m(d): del d["modules"][mod]
    return m
INV = "E_LOCK_INVALID"; ESC = "E_LOCK_ESCAPE"; MAL = "Malformed lock entry for data"
cases = [
    ("control-own-lock", lambda d: None, ("complete", 10)),
    ("util-path-points-at-data", setmod("util", "path", "data.prm"), (INV, "Lock entry for util points at data.prm instead of util.prm")),
    ("data-path-dot-slash", setmod("data", "path", "./data.prm"), (ESC, "Lock entry for data is not a safe relative path")),
    ("data-path-backslash", setmod("data", "path", "data\\.prm"), (ESC, "Lock entry for data is not a safe relative path")),
    ("data-path-empty", setmod("data", "path", ""), (ESC, "Lock entry for data is not a safe relative path")),
    ("data-path-absolute", setmod("data", "path", "/data.prm"), (ESC, "Lock entry for data is not a safe relative path")),
    ("data-path-trailing-slash", setmod("data", "path", "data.prm/"), (ESC, "Lock entry for data is not a safe relative path")),
    ("data-path-double-slash", setmod("data", "path", "sub//data.prm"), (ESC, "Lock entry for data is not a safe relative path")),
    ("data-path-parent", setmod("data", "path", "x/../data.prm"), (ESC, "Lock entry for data is not a safe relative path")),
    ("data-path-subdir", setmod("data", "path", "sub/data.prm"), (INV, "Lock entry for data points at sub/data.prm instead of data.prm")),
    ("data-path-nonascii", setmod("data", "path", "dätä.prm"), (INV, "Lock entry for data points at dätä.prm instead of data.prm")),
    ("data-path-int", setmod("data", "path", 5), (INV, MAL)),
    ("data-path-null", setmod("data", "path", None), (INV, MAL)),
    ("data-bytes-true", setmod("data", "bytes", True), (INV, MAL)),
    ("data-bytes-float", setmod("data", "bytes", 5.0), (INV, MAL)),
    ("data-bytes-text", setmod("data", "bytes", "5"), (INV, MAL)),
    ("data-bytes-2e63", setmod("data", "bytes", 2 ** 63), (INV, MAL)),
    ("data-bytes-u64max", setmod("data", "bytes", 2 ** 64 - 1), (INV, MAL)),
    ("data-bytes-neg-2e63", setmod("data", "bytes", -(2 ** 63)), (INV, MAL)),
    ("data-bytes-2e64", setmod("data", "bytes", 2 ** 64), ("documented: beyond u64 parses as float; reference Malformed, binary hash statement", None)),
    ("data-bytes-neg-2e63-minus-1", setmod("data", "bytes", -(2 ** 63) - 1), ("documented: beyond i64 parses as float; reference Malformed, binary hash statement", None)),
    ("data-bytes-0-static-ok", setmod("data", "bytes", 0), ("documented native limit: reference E_LOCK_MISMATCH 'Locked module data has changed', binary complete", None)),
    ("data-bytes-limit-static-ok", setmod("data", "bytes", 1048576), ("documented native limit: reference E_LOCK_MISMATCH, binary complete", None)),
    ("data-imports-int", setmod("data", "imports", 5), ("neither engine types `imports`: complete on both expected", 10)),
    ("data-imports-text", setmod("data", "imports", "util"), ("neither engine types `imports`: complete on both expected", 10)),
    ("entry-renamed-to-util", settop("entry", "util"), (INV, "Lock entry for util points at util.prm instead of main.prm")),
    ("module-renamed-dotted", rename("data", "d.ata"), (INV, "Lock entry for d.ata points at data.prm instead of d/ata.prm")),
    ("module-renamed-sorted-last", rename("data", "zdata"), (INV, "Lock entry for zdata points at data.prm instead of zdata.prm")),
    ("two-faults-sha-then-path", many(setmod("data", "sha256", "0" * 64), setmod("util", "path", "x.prm")), ("documented: reference E_LOCK_MISMATCH data (reads file first), binary E_LOCK_INVALID util", None)),
    ("two-faults-escape-then-path", many(setmod("data", "path", "../data.prm"), setmod("util", "path", "x.prm")), (ESC, "Lock entry for data is not a safe relative path")),
    ("two-faults-path-then-bytes", many(setmod("main", "path", "x.prm"), setmod("data", "bytes", -1)), (INV, MAL)),
    ("two-faults-entry-path-then-escape", many(settop("entry_path", "x.prm"), setmod("data", "path", "../data.prm")), ("E_LOCK_ENTRY", "Lockfile was created for entry x.prm, not main.prm")),
    ("phantom-module-listed", phantom, ("STATIC SET STATEMENT: reference E_LOCK_MISSING 'Locked module zzz is missing at zzz.prm'; does the binary notice a module its closure does not have?", None)),
    ("module-dropped-data", drop("data"), ("STATIC SET STATEMENT: reference E_LOCK_MISMATCH 'Closure differs from lock; unlocked: ['data'], unused: []'; does the binary notice?", None)),
    ("module-dropped-util", drop("util"), ("STATIC SET STATEMENT: reference E_LOCK_MISMATCH unlocked ['util']", None)),
]
for cid, mutate, expect in cases:
    lk = tampered(cid, mutate)
    rec = compare("lock3-" + cid, main, binary, [*IN, "--lock", str(lk)], note={"expected": expect}); records.append(rec)
# (b) budget order on the durable path (hg program from the grammar probe; store must not be created on either engine)
hg = PROGRAMS / "hg.prm"
hg.write_text("module hg;\n\ntask main(n: I64) -> I64 effects [] { return n + 1; }\n", encoding="utf-8")
hgbin, _, _ = compile_native(hg, "hg-r3"); hglock, _ = lock(hg, "hg-r3")
def durable(cid, flags, expect):
    rs, ns = SCRATCH / "stores" / (cid + "-ref.sqlite"), SCRATCH / "stores" / (cid + "-nat.sqlite"); rs.parent.mkdir(exist_ok=True)
    for s in (rs, ns):
        if s.exists(): s.unlink()
    common = ["--inputs", '{"n": 1}', "--lock", str(hglock), "--run-id", "r1", *flags]
    ref = run_ref(hg, [*common, "--store", str(rs)]); nat = run_native(hgbin, [*common, "--store", str(ns)])
    rn, _ = normalize(ref["stdout"]); nn, _ = normalize(nat["stdout"])
    records.append({"id": "budget-" + cid, "args": flags, "note": {"expected": expect}, "reference": {"exit": ref["exit"], "normalized": rn, "store_exists": rs.exists()},
                    "native": {"exit": nat["exit"], "normalized": nn, "store_exists": ns.exists()}, "equal": rn == nn and ref["exit"] == nat["exit"] and rs.exists() == ns.exists()})
BAD = {"--timeout": "abc", "--max-output-bytes": "x", "--max-calls": "abc"}
for n in (2, 3):
    for combo in itertools.permutations(BAD, n):
        flags = [f for k in combo for f in (k, BAD[k])]
        durable("perm-" + "-".join(k.strip("-") for k in combo), flags, "Positive deadline required" if "--timeout" in combo else "Nonnegative integer budgets required")
durable("timeout-0-max-calls-abc", ["--timeout", "0", "--max-calls", "abc"], "Positive deadline required")
durable("max-calls-abc-timeout-0", ["--max-calls", "abc", "--timeout", "0"], "Positive deadline required")
durable("timeout-1e400-max-output-x", ["--timeout", "1e400", "--max-output-bytes", "x"], "Positive deadline required")
durable("max-calls-c0-timeout-abc", ["--max-calls", "\x1c5", "--timeout", "abc"], "Positive deadline required")
durable("max-calls-c0-only", ["--max-calls", "\x1c5"], "Nonnegative integer budgets required")
durable("timeout-neg-zero", ["--timeout", "-0.0"], "Positive deadline required")
durable("timeout-1e-400", ["--timeout", "1e-400"], "Positive deadline required (underflows to 0)")
durable("timeout-1.e1", ["--timeout", "1.e1"], "complete")
durable("timeout-plus-dot-5", ["--timeout", "+.5"], "complete")
durable("timeout-dot", ["--timeout", "."], "Positive deadline required")
durable("timeout-INFINITY-upper", ["--timeout", "INFINITY"], "Positive deadline required")
durable("timeout-1e5-upper-E", ["--timeout", "1E5"], "complete")
durable("fuel-nan-timeout-abc", ["--fuel", "NaN", "--timeout", "abc"], "documented double-fault class: recorded, not judged")
# (c) White_Space around a counter
WS = ['\t', '\n', '\x0b', '\x0c', '\r', ' ', '\x85', '\xa0', ' ', ' ', ' ', ' ', ' ', ' ', ' ', ' ', ' ', ' ', ' ', ' ', ' ', ' ', ' ', ' ', '　']
for ch in WS:
    records.append(compare("ws-fuel-U+%04X" % ord(ch), hg, hgbin, ["--inputs", '{"n": 1}', "--fuel", ch + "5" + ch], note={"expected": "complete 2 on both (White_Space trimmed)"}))
for ch in ['\x1c', '\x1d', '\x1e', '\x1f']:
    records.append(compare("c0-fuel-U+%04X" % ord(ch), hg, hgbin, ["--inputs", '{"n": 1}', "--fuel", ch + "5"], note={"expected": "E_BUDGET on both (not White_Space)"}))
    records.append(compare("c0-fuel-trailing-U+%04X" % ord(ch), hg, hgbin, ["--inputs", '{"n": 1}', "--fuel", "5" + ch], note={"expected": "E_BUDGET on both"}))
for ch in ['​', '᠎', '﻿', '⁠']:  # not White_Space in Unicode (ZWSP, MVS, BOM, WJ)
    records.append(compare("nonws-fuel-U+%04X" % ord(ch), hg, hgbin, ["--inputs", '{"n": 1}', "--fuel", ch + "5"], note={"expected": "E_BUDGET on both"}))
summary = write_results(out, records, notes)
print(json.dumps(summary, indent=1, ensure_ascii=False).replace(HOME, "~"))
for r in records:
    print(r["id"], "EQUAL" if r["equal"] else "UNEQUAL", "| ref", r["reference"]["exit"], (r["reference"]["normalized"] or "")[:150].replace(HOME, "~"), "| nat", r["native"]["exit"], (r["native"]["normalized"] or "")[:150].replace(HOME, "~"))
