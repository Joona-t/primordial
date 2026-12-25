# Revalidation round 2, lockfile reader (N3): the r1 probes that failed (module `bytes` = 2**70 / 2**62 made the
# reference traceback), re-run on both engines with a freshly compiled binary, plus every integer edge the
# validator could think of (u64/i64 boundaries, the 1 MiB source limit itself, zero, negatives, non-integers),
# the reference's three-module package, `check`/`compile --lock` paths, two concurrent refusals and the time a
# refusal takes. Expectations are computed from lockfile.py's stated rule (bytes within 0..=MAX_SOURCE_BYTES,
# E_LOCK_INVALID otherwise) and lock.rs's stated rule (any i64/u64 passes integrity; the binary has no sources).
# Results: results_n3.json; log: logs/probe_n3.log.
import hashlib, json, re, shutil, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from problib import *

R = Results("results_n3.json")
S = SCRATCH / "n3"
if S.exists():
    shutil.rmtree(S)
S.mkdir(parents=True)
README = (REPO / "language/README.md").read_text(encoding="utf-8")
notes_src = re.findall(r"```[a-z]*\n(module notes;.*?)```", README, re.S)[0]
MAX = 1024 * 1024  # frontend.MAX_SOURCE_BYTES as SPEC-v1/design state the module source limit

# ---------------------------------------------------------------- fresh binary from the README program
N = S / "notes"
write(N / "notes.prm", notes_src)
rl = cli("lock", "notes.prm", "--json", cwd=N)
R.expect("setup", "lock_created", "created", rl)
t0 = time.time()
rc = cli("compile", "notes.prm", "--output", "notes-native", "--no-notices", "--json", cwd=N)
R.expect("setup", "compile_fresh_binary", "compiled", rc, note=f"{round(time.time() - t0, 1)} s; cli.rs changed after r1's binary was built")
BIN = N / "notes-native"
lock = json.loads((N / "primordial.lock").read_text())
bargs = ["--entry", "persist", "--inputs", '{"title":"groceries","body":"milk"}', "--allow", "store.read,store.write,outbox.write"]
(N / "st").mkdir()

# lock rule sanity on the fresh binary (r1 F3): new identity without lock refused, nothing created
nb = run([str(BIN), *bargs, "--store", "st/nolock.sqlite", "--run-id", "n-1"], cwd=N)
R.expect("F3", "binary_new_identity_without_lock", "E_LOCK_REQUIRED", nb)
R.record("F3", "binary_refusal_creates_no_store", "no file", (N / "st/nolock.sqlite").exists(), "PASS" if not (N / "st/nolock.sqlite").exists() else "FAIL")
nb2 = run([str(BIN), *bargs, "--store", "st/lock.sqlite", "--run-id", "n-1", "--lock", "primordial.lock"], cwd=N)
R.expect("F3", "binary_new_identity_with_lock", "paused", nb2)
nb3 = run([str(BIN), *bargs, "--store", "st/lock.sqlite", "--run-id", "n-1"], cwd=N)
R.expect("F3", "binary_resume_without_lock", "complete", nb3)


def canonical(v):
    return json.dumps(v, sort_keys=True, ensure_ascii=True, separators=(",", ":"))


def relock(doc):
    body = {k: v for k, v in doc.items() if k != "lock_hash"}
    d = dict(body)
    d["lock_hash"] = hashlib.sha256(canonical(body).encode()).hexdigest()
    return d


def with_bytes(value):
    return canonical(relock({**lock, "modules": {k: {**v, "bytes": value} for k, v in lock["modules"].items()}}))


def both(name, doc_text, expect_ref, expect_native, note=""):
    p = write(N / f"{name}.lock", doc_text)
    t = time.time()
    nr = cli("run", "notes.prm", *bargs, "--store", f"st/{name}-ref.sqlite", "--run-id", "l-1", "--lock", str(p), "--json", cwd=N)
    tr = round(time.time() - t, 3)
    nb = run([str(BIN), *bargs, "--store", f"st/{name}.sqlite", "--run-id", "l-1", "--lock", str(p)], cwd=N)
    R.expect("N3", f"{name}_reference", expect_ref, nr, note=note, seconds=tr)
    R.expect("N3", f"{name}_native", expect_native, nb, note=note)
    traceback = "Traceback" in nr["stderr"] or "Error:" in nr["stderr"]
    R.record("N3", f"{name}_reference_no_traceback", "JSON diagnostic or status on stdout, exit 0/1, nothing on stderr",
             {"traceback": traceback, "exit": nr["exit"], "stderr": nr["stderr"][-300:], "json": nr["json"] is not None}, "PASS" if not traceback and nr["json"] is not None and nr["exit"] in (0, 1) else "FAIL")
    stores = sorted(f.name for f in N.glob(f"st/{name}*"))
    expected_files = (1 if expect_ref == "paused" or (isinstance(expect_ref, set) and "paused" in expect_ref) else 0) + (1 if expect_native == "paused" else 0)
    R.record("N3", f"{name}_store_files", f"{expected_files} store file(s): one per engine that ran", stores, "PASS" if len(stores) == expected_files else "FAIL")
    same = summary(nr) == summary(nb)
    R.record("N3", f"{name}_engines_agree", "same code/status on both engines", {"ref": (nr["code"], nr["message"], nr["status"]), "native": (nb["code"], nb["message"], nb["status"])}, "PASS" if same else "INFO", note=note)
    for f in N.glob(f"st/{name}*"):
        f.unlink()
    return nr, nb


true_bytes = lock["modules"]["notes"]["bytes"]
both("control_untampered", canonical(lock), "paused", "paused")
# the r1 failures
both("bytes_2pow70", with_bytes(2 ** 70), "E_LOCK_INVALID", "E_LOCK_INVALID", note="r1: OverflowError traceback on the reference")
both("bytes_2pow62", with_bytes(2 ** 62), "E_LOCK_INVALID", "paused", note="r1: MemoryError traceback on the reference; lock.rs accepts any i64 (receipt: not fixed, disclosed)")
# every integer edge around the two engines' rules
both("bytes_2pow64", with_bytes(2 ** 64), "E_LOCK_INVALID", "E_LOCK_INVALID", note="u64 max + 1: serde parses it as a float")
both("bytes_u64_max", with_bytes(2 ** 64 - 1), "E_LOCK_INVALID", "paused", note="u64 max: is_u64")
both("bytes_2pow63", with_bytes(2 ** 63), "E_LOCK_INVALID", "paused", note="i64 max + 1, still u64")
both("bytes_i64_max", with_bytes(2 ** 63 - 1), "E_LOCK_INVALID", "paused")
both("bytes_2pow40", with_bytes(2 ** 40), "E_LOCK_INVALID", "paused", note="r1: E_LOCK_MISMATCH on the reference; the receipt discloses the change to E_LOCK_INVALID")
both("bytes_max_plus_1", with_bytes(MAX + 1), "E_LOCK_INVALID", "paused", note="one byte over the 1 MiB source limit")
both("bytes_max", with_bytes(MAX), "E_LOCK_MISMATCH", "paused", note="exactly the limit is in range, so it is a content mismatch, not malformed")
both("bytes_zero", with_bytes(0), "E_LOCK_MISMATCH", "paused", note="0 is in range")
both("bytes_true_plus_1", with_bytes(true_bytes + 1), "E_LOCK_MISMATCH", "paused")
both("bytes_true_minus_1", with_bytes(true_bytes - 1), "E_LOCK_MISMATCH", "paused")
both("bytes_neg1", with_bytes(-1), "E_LOCK_INVALID", "paused", note="r1: E_LOCK_MISMATCH on the reference")
both("bytes_i64_min", with_bytes(-(2 ** 63)), "E_LOCK_INVALID", "paused", note="i64 min: is_i64")
both("bytes_i64_min_minus_1", with_bytes(-(2 ** 63) - 1), "E_LOCK_INVALID", "E_LOCK_INVALID", note="below i64: serde parses it as a float")
both("bytes_string", with_bytes("123"), "E_LOCK_INVALID", "E_LOCK_INVALID")
both("bytes_float_integral", with_bytes(float(true_bytes)), "E_LOCK_INVALID", "E_LOCK_INVALID", note="JSON `123.0`")
both("bytes_bool", with_bytes(True), "E_LOCK_INVALID", "E_LOCK_INVALID")
both("bytes_null", with_bytes(None), "E_LOCK_INVALID", "E_LOCK_INVALID")
both("bytes_list", with_bytes([true_bytes]), "E_LOCK_INVALID", "E_LOCK_INVALID")
# a huge integer written with an exponent: Python json rejects "1e30" as int; both parsers see a float
both("bytes_exponent_literal", with_bytes(true_bytes).replace(f'"bytes":{true_bytes}', '"bytes":1e30'), "E_LOCK_INVALID", "E_LOCK_INVALID", note="hash will not match either; whichever check fires, no traceback")
# 4000 digits: Python's int parser has a 4300-digit limit (ValueError beyond it -> E_LOCK_INVALID 'not valid JSON'); within it, the bound rule applies
both("bytes_4000_digits", with_bytes(true_bytes).replace(f'"bytes":{true_bytes}', '"bytes":' + "9" * 4000), {"E_LOCK_INVALID"}, "E_LOCK_INVALID", note="hash cannot match; the integer is still parsed and bounded")
both("bytes_5000_digits", with_bytes(true_bytes).replace(f'"bytes":{true_bytes}', '"bytes":' + "9" * 5000), {"E_LOCK_INVALID"}, "E_LOCK_INVALID", note="beyond CPython's int-string digit limit: json raises ValueError, caught as not valid JSON")

# the same documents through `check --lock` and `compile --lock` on the reference (before any store, before cargo)
for name, value, expect in (("2pow62", 2 ** 62, "E_LOCK_INVALID"), ("2pow70", 2 ** 70, "E_LOCK_INVALID"), ("max", MAX, "E_LOCK_MISMATCH")):
    ck = cli("check", "notes.prm", "--lock", f"bytes_{name}.lock", "--json", cwd=N)
    R.expect("N3-paths", f"check_lock_bytes_{name}", expect, ck)
    cp = cli("compile", "notes.prm", "--output", f"never-{name}", "--no-notices", "--lock", f"bytes_{name}.lock", "--json", cwd=N)
    R.expect("N3-paths", f"compile_lock_bytes_{name}", expect, cp)
    R.record("N3-paths", f"compile_lock_bytes_{name}_no_binary", "no output written", (N / f"never-{name}").exists(), "PASS" if not (N / f"never-{name}").exists() else "FAIL")
    pr = cli("run", "notes.prm", "--lock", f"bytes_{name}.lock", "--json", cwd=N)
    R.expect("N3-paths", f"pure_run_lock_bytes_{name}", expect, pr, note="`run` without a store still verifies a given lock")

# two reference processes refusing the same oversized lock at once: both refuse, no file, no traceback
procs = [subprocess.Popen([PY, "-m", "primordial", "run", "notes.prm", *bargs, "--store", "st/conc.sqlite", "--run-id", "c-1", "--lock", "bytes_2pow62.lock", "--json"],
                          cwd=str(N), env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(2)]
outs = [p.communicate(timeout=120) for p in procs]
codes = [json.loads(o[0]).get("diagnostic", {}).get("code") if o[0].strip().startswith("{") else None for o in outs]
R.record("N3", "concurrent_oversized_lock_refusals", "both E_LOCK_INVALID, no store, no traceback",
         {"codes": codes, "exits": [p.returncode for p in procs], "stderr_tracebacks": ["Traceback" in o[1] for o in outs], "store": (N / "st/conc.sqlite").exists()},
         "PASS" if codes == ["E_LOCK_INVALID"] * 2 and not (N / "st/conc.sqlite").exists() and not any("Traceback" in o[1] for o in outs) else "FAIL")

# ---------------------------------------------------------------- the reference's three-module package (the receipt's reproduction shape, rebuilt here)
P = S / "pkg"
write(P / "main.prm", "module main; import util; task main(x: I64) -> I64 effects[] { return util::twice(x); }")
write(P / "util.prm", "module util; import data; fn twice(x: I64) -> I64 { return x + x + data::zero(); }")
write(P / "data.prm", "module data; fn zero() -> I64 { return 0; }")
pl = cli("lock", "main.prm", "--json", cwd=P)
R.expect("N3-pkg", "package_lock_created", "created", pl)
pdoc = json.loads((P / "primordial.lock").read_text())
for value, expect in ((2 ** 70, "E_LOCK_INVALID"), (2 ** 62, "E_LOCK_INVALID"), (MAX + 1, "E_LOCK_INVALID"), (-1, "E_LOCK_INVALID"), (MAX, "E_LOCK_MISMATCH"), (pdoc["modules"]["data"]["bytes"], "checked")):
    tampered = canonical(relock({**pdoc, "modules": {**pdoc["modules"], "data": {**pdoc["modules"]["data"], "bytes": value}}}))
    write(P / "t.lock", tampered)
    r = cli("check", "main.prm", "--lock", "t.lock", "--json", cwd=P)
    ok = summary(r) == expect and "Traceback" not in r["stderr"]
    if expect == "E_LOCK_INVALID":
        ok = ok and r["message"] == "Malformed lock entry for data"
    if expect == "E_LOCK_MISMATCH":
        ok = ok and r["message"] == "Locked module data has changed"
    R.record("N3-pkg", f"data_bytes_{value}", f"{expect} with the documented message, no traceback", {"summary": summary(r), "message": r["message"], "traceback": "Traceback" in r["stderr"]}, "PASS" if ok else "FAIL")
    rr = cli("run", "main.prm", "--lock", "t.lock", "--inputs", '{"x": 21}', "--store", "run.sqlite", "--run-id", "r1", "--json", cwd=P)
    R.record("N3-pkg", f"data_bytes_{value}_durable_run", "refused before the store opens (no run.sqlite) unless the lock verifies",
             {"summary": summary(rr), "store": (P / "run.sqlite").exists()},
             "PASS" if (expect == "checked" and (P / "run.sqlite").exists() and rr["status"] in ("complete", "paused")) or (expect != "checked" and summary(rr) == expect and not (P / "run.sqlite").exists()) else "FAIL")
    if (P / "run.sqlite").exists():
        (P / "run.sqlite").unlink()

# ---------------------------------------------------------------- documents still say "same integrity checks": which checks differ now?
SPEC = (REPO / "language/SPEC-v1.md").read_text(encoding="utf-8")
DESIGN = (REPO / "language/design/lockfile.md").read_text(encoding="utf-8")
R.record("N3-docs", "readme_claims_same_integrity_checks", "observation: README says the binary runs the reference's E_LOCK_INVALID checks with the same messages; design/lockfile.md item 2 now bounds `bytes` and says the binary runs `read_lock`'s module-entry checks",
         {"readme_same_messages": "same messages" in README, "design_bound": "within `0..=1 MiB`" in DESIGN, "design_binary_module_entries": "module entries, entry listed" in DESIGN,
          "spec_bound_mentioned": "1 MiB" in SPEC[SPEC.index("--lock PATH"):SPEC.index("--lock PATH") + 1500] if "--lock PATH" in SPEC else None}, "INFO")
print(json.dumps(R.counts()))
