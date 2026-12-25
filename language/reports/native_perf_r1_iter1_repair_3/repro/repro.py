# SPDX-License-Identifier: Apache-2.0
"""native_perf_r1_iter1_repair_3: reproduce N0–N4 of validation/bench_scrutiny_r2_iter1_revalidation_r2 on both engines.

Usage (repository root, PYTHONPATH=language, PRIMORDIAL_CARGO_TARGET_DIR set):
    python3.11 language/reports/native_perf_r1_iter1_repair_3/repro/repro.py before|after
Every case runs on the reference CLI and on a binary compiled with the shipped `compile`; the last JSON line is compared
after one normalization (diagnostic.source set aside, keys sorted), as the validator compared them. Nothing is dropped.
"""
import json, os, pathlib, shutil, subprocess, sys
from primordial.lockfile import canonical, sha256

PHASE = sys.argv[1]
REPO = pathlib.Path(__file__).resolve().parents[4]
LANG = REPO / "language"
SCRATCH = pathlib.Path("/private/tmp/native_perf_r1_repair_3") / PHASE
PY = sys.executable
HOME = str(pathlib.Path.home())
shutil.rmtree(SCRATCH, ignore_errors=True)
(SCRATCH / "programs").mkdir(parents=True)
(SCRATCH / "bin").mkdir(); (SCRATCH / "locks").mkdir(); (SCRATCH / "stores").mkdir()
ENV = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "PYTHONHOME"}}
ENV["PYTHONPATH"] = str(LANG)
records, notes = [], {}


def tilde(text):
    return text.replace(HOME, "~")


def cli(*args, cwd=None):
    return subprocess.run([PY, "-m", "primordial", *args], cwd=cwd or LANG, env=ENV, capture_output=True, text=True, timeout=600)


def last_json(text):
    lines = [l for l in text.splitlines() if l.strip()]
    try:
        return json.loads(lines[-1]) if lines else None
    except ValueError:
        return None


def normalize(body):
    if isinstance(body, dict) and isinstance(body.get("diagnostic"), dict):
        body = dict(body); body["diagnostic"] = {k: v for k, v in body["diagnostic"].items() if k != "source"}
    return json.dumps(body, sort_keys=True) if body is not None else None


def write(name, text):
    p = SCRATCH / "programs" / name; p.write_text(text, encoding="utf-8"); return p


def compile_native(src, name, extra=()):
    out = SCRATCH / "bin" / name
    done = cli("compile", str(src), "--json", "--output", str(out), "--no-notices", *extra)
    return out, last_json(done.stdout), done.returncode


def lock(src, name, extra=()):
    out = SCRATCH / "locks" / (name + ".lock")
    done = cli("lock", str(src), "--json", "--output", str(out), *extra)
    return out, last_json(done.stdout)


def compare(cid, src, binary, args, note=None, durable=False):
    ref_args, nat_args = list(args), list(args)
    stores = []
    if durable:
        stores = [SCRATCH / "stores" / (cid + "-ref.sqlite"), SCRATCH / "stores" / (cid + "-nat.sqlite")]
        ref_args += ["--store", str(stores[0])]; nat_args += ["--store", str(stores[1])]
    ref = cli("run", str(src), "--json", *ref_args)
    nat = subprocess.run([str(binary), "--json", *nat_args], capture_output=True, text=True, timeout=600)
    rn, nn = normalize(last_json(ref.stdout)), normalize(last_json(nat.stdout))
    rec = {"id": cid, "args": [tilde(a) for a in args],
           "reference": {"exit": ref.returncode, "normalized": tilde(rn or ""), "stderr_tail": tilde(ref.stderr[-300:])},
           "native": {"exit": nat.returncode, "normalized": tilde(nn or ""), "stderr_tail": tilde(nat.stderr[-300:])},
           "equal": rn == nn and ref.returncode == nat.returncode}
    if durable:
        rec["reference"]["store_exists"] = stores[0].exists(); rec["native"]["store_exists"] = stores[1].exists()
        rec["equal"] = rec["equal"] and stores[0].exists() == stores[1].exists()
    if note:
        rec["note"] = note
    records.append(rec)
    return rec


# --- programs, binaries, locks -------------------------------------------------------------------------------------
hg = write("hg.prm", "module hg;\n\ntask main(n: I64) -> I64 effects [] { return n + 1; }\n")
lk1 = write("lk1.prm", "module lk1;\n\ntask main() -> I64 effects [] { return 1; }\n")
lk2 = write("lk2.prm", "module lk2;\n\ntask main() -> I64 effects [] { return 2; }\n")
hg_bin, hg_receipt, rc = compile_native(hg, "hg"); notes["compile_hg_exit"] = rc
lk1_bin, lk1_receipt, rc = compile_native(lk1, "lk1"); notes["compile_lk1_exit"] = rc
hg_lock, _ = lock(hg, "hg"); lk1_lock, _ = lock(lk1, "lk1"); lk2_lock, _ = lock(lk2, "lk2")
IN = ["--inputs", '{"n": 1}']

# --- N1: C0 separators before a counter -----------------------------------------------------------------------------
for c in ("\x1c", "\x1d", "\x1e", "\x1f"):
    compare("N1-fuel-%s5" % repr(c)[1:-1], hg, hg_bin, [*IN, "--fuel", c + "5"])
compare("N1-fuel-5-trailing-x1f", hg, hg_bin, [*IN, "--fuel", "5\x1f"])
compare("N1-durable-max-calls-x1f7", hg, hg_bin, [*IN, "--lock", str(hg_lock), "--run-id", "r1", "--max-calls", "\x1f7"], durable=True)
compare("N1-durable-max-output-bytes-x1f1", hg, hg_bin, [*IN, "--lock", str(hg_lock), "--run-id", "r1", "--max-output-bytes", "\x1f1"], durable=True)
# controls: Unicode White_Space both engines trim
for name, c in (("nbsp", " "), ("u3000", "　"), ("u0085", "\u0085"), ("tab", "\t")):
    compare("N1-control-fuel-%s5" % name, hg, hg_bin, [*IN, "--fuel", c + "5"])

# --- N2: two bad host budgets -----------------------------------------------------------------------------------------
DUR = [*IN, "--lock", str(hg_lock), "--run-id", "r1"]
compare("N2-max-calls-abc-and-timeout-abc", hg, hg_bin, [*DUR, "--max-calls", "abc", "--timeout", "abc"], durable=True)
compare("N2-timeout-abc-and-max-calls-abc", hg, hg_bin, [*DUR, "--timeout", "abc", "--max-calls", "abc"], durable=True)
compare("N2-max-calls-abc-and-max-output-bytes-x", hg, hg_bin, [*DUR, "--max-calls", "abc", "--max-output-bytes", "x"], durable=True)
compare("N2-timeout-minus1-and-max-calls-abc", hg, hg_bin, [*DUR, "--timeout", "-1", "--max-calls", "abc"], durable=True)
compare("N2-timeout-nan-and-max-output-bytes-x", hg, hg_bin, [*DUR, "--timeout", "nan", "--max-output-bytes", "x"], durable=True)
compare("N2-control-all-good", hg, hg_bin, [*DUR, "--timeout", "5", "--max-calls", "3", "--max-output-bytes", "100"], durable=True)


# --- N3: tampered module entries with a recomputed lock_hash -------------------------------------------------------
def tampered(name, mutate):
    doc = json.loads(lk1_lock.read_text(encoding="utf-8")); mutate(doc)
    body = {k: v for k, v in doc.items() if k != "lock_hash"}; doc["lock_hash"] = sha256(canonical(body).encode("utf-8"))
    p = SCRATCH / "locks" / (name + ".lock"); p.write_text(canonical(doc) + "\n", encoding="utf-8"); return p


def setmod(field, val):
    def m(d): d["modules"]["lk1"][field] = val
    return m


def escape_path(d):
    d["modules"]["lk1"]["path"] = "../lk1.prm"


for cid, lk in (("N3-own-lock", lk1_lock), ("N3-other-programs-lock", lk2_lock),
                ("N3-module-path-mismatch", tampered("mp", setmod("path", "lk2.prm"))),
                ("N3-module-path-escape", tampered("me", escape_path)),
                ("N3-module-bytes-negative", tampered("mb-neg", setmod("bytes", -1))),
                ("N3-module-bytes-over-source-limit", tampered("mb-over", setmod("bytes", 2 ** 40))),
                ("N3-module-bytes-at-source-limit-plus-one", tampered("mb-edge", setmod("bytes", 1048577))),
                ("N3-module-bytes-huge-2e70", tampered("mb-huge", setmod("bytes", 2 ** 70))),
                ("N3-module-sha-wrong", tampered("ms", setmod("sha256", "0" * 64)))):
    compare(cid, lk1, lk1_bin, ["--inputs", "{}", "--lock", str(lk)])

# --- N4: the compile receipt and the entry path -------------------------------------------------------------------
rooted_bin, rooted_receipt, rc = compile_native(lk1, "lk1-rooted", extra=["--root", str(SCRATCH)])
notes["N4"] = {"default_root_receipt_keys": sorted(hg_receipt or {}), "lk1_entry_path": (lk1_receipt or {}).get("entry_path", "<absent>"),
               "lk1_rooted_entry_path": (rooted_receipt or {}).get("entry_path", "<absent>"),
               "lk1_binary": (lk1_receipt or {}).get("binary_sha256"), "lk1_rooted_binary": (rooted_receipt or {}).get("binary_sha256"),
               "binaries_differ": (lk1_receipt or {}).get("binary_sha256") != (rooted_receipt or {}).get("binary_sha256")}

# --- N0: published identities against what this tree builds (shared target, same compile as run.py uses) ------------
published = json.loads((LANG / "benchmarks" / "report.json").read_text(encoding="utf-8"))
prim = published["candidates"]["primordial"]
checks = []
for fam in ("ints", "lists", "text", "durable"):
    out, receipt, rc = compile_native(LANG / "benchmarks" / "workloads" / (fam + ".prm"), "bench-" + fam)
    w = prim["workloads"][fam]
    for key in ("binary_sha256", "generated_source_sha256", "ir_sha256", "closure_hash"):
        checks.append({"check": fam + ": " + key, "published": w.get(key), "now": (receipt or {}).get(key), "equal": w.get(key) == (receipt or {}).get(key)})
    checks.append({"check": fam + ": runtime_sources_sha256", "published": prim.get("runtime_sources_sha256"), "now": (receipt or {}).get("runtime_sources_sha256"),
                   "equal": prim.get("runtime_sources_sha256") == (receipt or {}).get("runtime_sources_sha256")})
    checks.append({"check": fam + ": entry_path recorded in published candidate", "published": w.get("entry_path", "<absent>"), "now": (receipt or {}).get("entry_path", "<absent>"),
                   "equal": w.get("entry_path", "<absent>") == (receipt or {}).get("entry_path", "<absent>")})
notes["N0"] = {"report_json_mtime": tilde(subprocess.run(["stat", "-f", "%Sm", str(LANG / "benchmarks" / "report.json")], capture_output=True, text=True).stdout.strip()),
               "checks": checks, "equal": sum(c["equal"] for c in checks), "total": len(checks)}

summary = {"phase": PHASE, "cases": len(records), "equal": sum(r["equal"] for r in records), "unequal": [r["id"] for r in records if not r["equal"]]}
out = pathlib.Path(__file__).resolve().parent / (PHASE + ".json")
out.write_text(json.dumps({"summary": summary, "notes": notes, "records": records}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False))
print(json.dumps(notes["N4"], ensure_ascii=False))
print("N0 identity checks equal %d/%d" % (notes["N0"]["equal"], notes["N0"]["total"]))
for r in records:
    if not r["equal"]:
        print("UNEQUAL", repr(r["id"]), "| ref", r["reference"]["exit"], r["reference"]["normalized"][:160], "| nat", r["native"]["exit"], r["native"]["normalized"][:160])
