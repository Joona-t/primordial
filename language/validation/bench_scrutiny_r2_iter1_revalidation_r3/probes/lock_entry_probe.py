# SPDX-License-Identifier: Apache-2.0
"""bench_scrutiny_r2_iter1_revalidation_r3 (copied from validation/bench_scrutiny_r2_iter1_revalidation_r2/probes/lock_entry_probe.py, unchanged logic; only this docstring line differs): O2 (lock entry statement) on both engines through the shipped CLI, plus
tampered locks (non-text / wrong entry_path, module path and bytes tampering with recomputed lock_hash), the compile-time
root versus the lock root, and whether the embedded entry path changes the binary identity (REPRO).

Usage: python3 lock_entry_probe.py <results.json>"""
import json, os, pathlib, shutil, subprocess, sys
from common import *
sys.path.insert(0, str(LANG))
from primordial.lockfile import canonical, sha256  # read-only helpers, the same the product uses to write a lock
out = sys.argv[1]; records = []; notes = {}
PROGRAMS.mkdir(exist_ok=True)
(PROGRAMS / "lk1.prm").write_text("module lk1;\n\ntask main() -> I64 effects [] { return 1; }\n", encoding="utf-8")
(PROGRAMS / "lk2.prm").write_text("module lk2;\n\ntask main() -> I64 effects [] { return 2; }\n", encoding="utf-8")
lk1, lk2 = PROGRAMS / "lk1.prm", PROGRAMS / "lk2.prm"
bin1, r1, rc1 = compile_native(lk1, "lk1"); bin2, r2, rc2 = compile_native(lk2, "lk2")
notes["compile"] = {"lk1": rc1, "lk2": rc2, "lk1_binary": r1.get("binary_sha256") if r1 else None, "receipt_keys": sorted(r1) if r1 else None,
                    "receipt_mentions_entry_path": bool(r1) and any("entry" in k for k in r1)}
lock1, _ = lock(lk1, "lk1"); lock2, _ = lock(lk2, "lk2")
def tampered(name, mutate):
    doc = json.loads(lock1.read_text(encoding="utf-8")); mutate(doc)
    body = {k: v for k, v in doc.items() if k != "lock_hash"}; doc["lock_hash"] = sha256(canonical(body).encode("utf-8"))
    p = SCRATCH / "locks" / (name + ".lock"); p.write_text(canonical(doc) + "\n", encoding="utf-8"); return p
def setp(key, val):
    def m(d): d[key] = val
    return m
def setmod(field, val):
    def m(d): d["modules"]["lk1"][field] = val
    return m
cases = [("own-lock", lock1), ("other-programs-lock", lock2),
         ("entry-path-int", tampered("ep-int", setp("entry_path", 7))), ("entry-path-null", tampered("ep-null", setp("entry_path", None))),
         ("entry-path-list", tampered("ep-list", setp("entry_path", ["lk1.prm"]))), ("entry-path-bool", tampered("ep-bool", setp("entry_path", True))),
         ("entry-path-other-text", tampered("ep-other", setp("entry_path", "elsewhere/lk1.prm"))),
         ("entry-path-empty-text", tampered("ep-empty", setp("entry_path", ""))),
         ("entry-path-nonascii", tampered("ep-nonascii", setp("entry_path", "lk1é.prm"))),
         ("module-path-mismatch", tampered("mp", setmod("path", "lk2.prm"))),
         ("module-bytes-negative", tampered("mb-neg", setmod("bytes", -1))),
         ("module-bytes-huge-2e70", tampered("mb-huge", setmod("bytes", 2 ** 70))),
         ("module-bytes-over-source-limit", tampered("mb-over", setmod("bytes", 2 ** 40))),
         ("module-sha-wrong", tampered("ms", setmod("sha256", "0" * 64))),
         ("entry-module-missing", tampered("em", setp("entry", "lk9"))),
         ("closure-wrong", tampered("cw", setp("closure_hash", "0" * 64)))]
for cid, lk in cases:
    records.append(compare("lock-" + cid, lk1, bin1, ["--inputs", "{}", "--lock", str(lk)]))
    for eng in ("reference", "native"):
        records[-1][eng]["stdout_tail"] = None
# root scenarios: lock written under the programs' parent root -> entry_path "programs/lk1.prm"
parent = PROGRAMS.parent
rooted_lock = SCRATCH / "locks" / "lk1-rooted.lock"
if rooted_lock.exists(): rooted_lock.unlink()
d = cli("lock", str(lk1), "--json", "--root", str(parent), "--output", str(rooted_lock)); notes["rooted_lock"] = last_json(d.stdout)
# (a) binary compiled with default root (embeds lk1.prm), reference run WITH --root parent: documented divergence by design
ref = run_ref(lk1, ["--inputs", "{}", "--lock", str(rooted_lock), "--root", str(parent)]); nat = run_native(bin1, ["--inputs", "{}", "--lock", str(rooted_lock)])
rn, _ = normalize(ref["stdout"]); nn, _ = normalize(nat["stdout"])
records.append({"id": "root-lock-parent-vs-compile-default", "reference": {"exit": ref["exit"], "normalized": rn}, "native": {"exit": nat["exit"], "normalized": nn},
                "equal": rn == nn and ref["exit"] == nat["exit"], "note": "lockfile.md: the binary states the compile-time (file, root) pair; the reference here runs under the lock's root"})
# (b) reference run WITHOUT --root (default root = file.parent) against the rooted lock: both engines judge the same pair
records.append(compare("root-lock-parent-vs-run-default", lk1, bin1, ["--inputs", "{}", "--lock", str(rooted_lock)]))
# (c) compile WITH --root parent, lock with --root parent, reference run with --root parent: all three agree on the pair
outb = SCRATCH / "bin" / "lk1-rooted"
if outb.exists(): outb.unlink()
d = cli("compile", str(lk1), "--json", "--root", str(parent), "--output", str(outb), "--no-notices", timeout=1800); rr = last_json(d.stdout)
ref = run_ref(lk1, ["--inputs", "{}", "--lock", str(rooted_lock), "--root", str(parent)]); nat = run_native(outb, ["--inputs", "{}", "--lock", str(rooted_lock)])
rn, _ = normalize(ref["stdout"]); nn, _ = normalize(nat["stdout"])
records.append({"id": "root-all-three-parent", "reference": {"exit": ref["exit"], "normalized": rn}, "native": {"exit": nat["exit"], "normalized": nn}, "equal": rn == nn and ref["exit"] == nat["exit"]})
# the rooted binary against the default-root lock: E_LOCK_ENTRY "created for entry lk1.prm, not programs/lk1.prm" on both (reference run with --root parent)
ref = run_ref(lk1, ["--inputs", "{}", "--lock", str(lock1), "--root", str(parent)]); nat = run_native(outb, ["--inputs", "{}", "--lock", str(lock1)])
rn, _ = normalize(ref["stdout"]); nn, _ = normalize(nat["stdout"])
records.append({"id": "root-rooted-binary-vs-default-lock", "reference": {"exit": ref["exit"], "normalized": rn}, "native": {"exit": nat["exit"], "normalized": nn}, "equal": rn == nn and ref["exit"] == nat["exit"]})
# REPRO: the same file compiled from another cwd (same default root) and with --root parent (another embedded path)
outc = SCRATCH / "bin" / "lk1-othercwd"
if outc.exists(): outc.unlink()
d = cli("compile", str(lk1), "--json", "--output", str(outc), "--no-notices", cwd=pathlib.Path("/"), timeout=1800); rc_ = last_json(d.stdout)
def sha(p): import hashlib; return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
notes["repro"] = {"default_root_from_language_cwd": sha(bin1), "default_root_from_slash_cwd": sha(outc), "same_default_root_identical": sha(bin1) == sha(outc),
                  "with_root_parent": sha(outb), "root_changes_binary": sha(bin1) != sha(outb),
                  "rooted_receipt_generated_source_differs": (rr or {}).get("generated_source_sha256") != (r1 or {}).get("generated_source_sha256"),
                  "receipt_records_entry_path": notes["compile"]["receipt_mentions_entry_path"]}
# generated main carries the path: emit the rust of lk1 and grep
gen = SCRATCH / "gen" / "lk1.rs"; gen.parent.mkdir(exist_ok=True)
if gen.exists(): gen.unlink()
outg = SCRATCH / "bin" / "lk1-gen"
if outg.exists(): outg.unlink()
cli("compile", str(lk1), "--json", "--output", str(outg), "--no-notices", "--emit-rust", str(gen), timeout=1800)
txt = gen.read_text(encoding="utf-8") if gen.exists() else ""
notes["generated_main"] = {"has_some_entry": ',Some("lk1.prm"),dispatch)' in txt, "main_line": [l for l in txt.splitlines() if "main_entry" in l][:1]}
summary = write_results(out, records, notes)
print(json.dumps(summary, indent=1, ensure_ascii=False).replace(HOME, "~"))
for r in records:
    print(r["id"], "EQUAL" if r["equal"] else "UNEQUAL", "| ref", r["reference"]["exit"], (r["reference"]["normalized"] or "")[:160].replace(HOME, "~"), "| nat", r["native"]["exit"], (r["native"]["normalized"] or "")[:160].replace(HOME, "~"))
