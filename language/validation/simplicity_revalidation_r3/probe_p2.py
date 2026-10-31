# Revalidation round 3, P2 (module `bytes` bound reference-only on 2026-10-27): the r2 probe_n3 corpus rebuilt
# (README notes.prm locked and compiled fresh; 25 `bytes` variants with a recomputed lock_hash; the three-module
# package main/util/data with six data.bytes variants, locked and compiled fresh) and fed to BOTH engines through
# `run --store --run-id --lock` and pure `run --lock`, and to the reference through `check --lock` and `compile --lock`
# (the binary has no check/compile subcommand). Expectations per document are computed from lockfile.read_lock's rule
# (bytes an int, not bool, within 0..=MAX_SOURCE_BYTES, else E_LOCK_INVALID "Malformed lock entry for <name>"; in-range
# wrong size E_LOCK_MISMATCH "Locked module <name> has changed") which lock.rs now states too; design/lockfile.md
# discloses one difference (a value beyond u64 is E_LOCK_INVALID on both with different messages, serde parses it as a
# float so the hash statement fires first). Every refusal: exit 1, JSON diagnostic on stdout, no traceback, no store,
# no binary. Results: results_p2.json; log: logs/probe_p2.log.
import hashlib, json, re, shutil, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from problib import *
sys.path.insert(0, str(REPO / "language"))
from primordial.lockfile import canonical, sha256  # the product's own canonical form, as the tests use it

R = Results("results_p2.json")
S = SCRATCH / "p2"
if S.exists():
    shutil.rmtree(S)
S.mkdir(parents=True)
README = (REPO / "language/README.md").read_text(encoding="utf-8")
notes_src = re.findall(r"```[a-z]*\n(module notes;.*?)```", README, re.S)[0]
MAX = 1024 * 1024


def relock(doc):
    body = {k: v for k, v in doc.items() if k != "lock_hash"}
    d = dict(body)
    d["lock_hash"] = sha256(canonical(body).encode("utf-8"))
    return d


def diag(r):
    return (r["code"], r["message"]) if r["code"] else (r["status"], None)


def refusal_ok(r):
    return r["exit"] == 1 and r["json"] is not None and "Traceback" not in r["stderr"] and r["stderr"].strip() == ""


class Corpus:
    def __init__(self, name, folder, source_file, lock_doc, binary, durable_args, pure_args, module):
        self.name, self.folder, self.src, self.lock, self.bin = name, folder, source_file, lock_doc, binary
        self.durable_args, self.pure_args, self.module = durable_args, pure_args, module
        (folder / "st").mkdir(exist_ok=True)

    def feed(self, label, doc_text, expect, native_expect=None, note=""):
        """expect: (code, message) both engines must give, or ("paused"/"complete"/..., None) for an accepted lock.
        native_expect: the disclosed native difference, when design/lockfile.md states one."""
        sec = f"P2-{self.name}"
        p = write(self.folder / f"{label}.lock", doc_text)
        N = self.folder
        accepted = expect[0] not in ("E_LOCK_INVALID", "E_LOCK_MISMATCH")
        t = time.time()
        ref_d = cli("run", self.src, *self.durable_args, "--store", f"st/{label}-ref.sqlite", "--run-id", "l-1", "--lock", str(p), "--json", cwd=N)
        ref_seconds = round(time.time() - t, 3)
        nat_d = run([str(self.bin), *self.durable_args, "--store", f"st/{label}-nat.sqlite", "--run-id", "l-1", "--lock", str(p), "--json"], cwd=N)
        ref_c = cli("check", self.src, "--lock", str(p), "--json", cwd=N)
        ref_k = cli("compile", self.src, "--output", f"never-{label}", "--no-notices", "--lock", str(p), "--json", cwd=N)
        ref_p = cli("run", self.src, *self.pure_args, "--lock", str(p), "--json", cwd=N)
        nat_p = run([str(self.bin), *self.pure_args, "--lock", str(p), "--json"], cwd=N)
        results = {"ref_durable": ref_d, "native_durable": nat_d, "ref_check": ref_c, "ref_compile": ref_k, "ref_pure": ref_p, "native_pure": nat_p}
        observed = {k: diag(v) for k, v in results.items()}
        observed["ref_durable_seconds"] = ref_seconds
        stores = sorted(f.name for f in N.glob(f"st/{label}-*"))
        binary_written = (N / f"never-{label}").exists()
        nat_want = native_expect or expect
        if accepted:
            ok = (observed["ref_durable"][0] == expect[0] and observed["native_durable"][0] == expect[0]
                  and observed["ref_check"][0] == "checked" and observed["ref_compile"][0] == "compiled")
            verdict = "PASS" if ok else "FAIL"
            detail = {"observed": observed, "stores": stores, "binary_written": binary_written}
            R.record(sec, f"{label}_accepted", f"durable {expect[0]} on both; check checked; compile compiled; pure run recorded", detail, verdict, note=note)
        else:
            ref_same = all(observed[k] == expect for k in ("ref_durable", "ref_check", "ref_compile", "ref_pure"))
            nat_same = all(observed[k] == nat_want for k in ("native_durable", "native_pure"))
            clean = all(refusal_ok(v) for v in results.values())
            ok = ref_same and nat_same and clean and not stores and not binary_written
            detail = {"observed": observed, "stores": stores, "binary_written": binary_written,
                      "every_refusal_exit1_json_no_stderr": clean,
                      "stderr_tails": {k: v["stderr"][-200:] for k, v in results.items() if v["stderr"].strip()}}
            R.record(sec, label, {"reference": expect, "native": nat_want, "paths": "ref: durable, check, compile, pure; native: durable, pure"}, detail, "PASS" if ok else "FAIL", note=note)
            agree = observed["ref_durable"] == observed["native_durable"] and observed["ref_pure"] == observed["native_pure"]
            R.record(sec, f"{label}_engines_agree", "same code and message on both engines", {"ref": observed["ref_durable"], "native": observed["native_durable"]},
                     "PASS" if agree else ("INFO" if native_expect else "FAIL"), note=note if not agree else "")
        for f in N.glob(f"st/{label}-*"):
            f.unlink()
        if binary_written:
            (N / f"never-{label}").unlink()
        return results


# ---------------------------------------------------------------- notes: README program, fresh lock, fresh binary
N = S / "notes"
write(N / "notes.prm", notes_src)
R.expect("setup", "notes_lock_created", "created", cli("lock", "notes.prm", "--json", cwd=N))
t0 = time.time()
rc = cli("compile", "notes.prm", "--output", "notes-native", "--no-notices", "--json", cwd=N)
R.expect("setup", "notes_compile_fresh_binary", "compiled", rc, note=f"{round(time.time() - t0, 1)} s, shared cargo target")
notes_lock = json.loads((N / "primordial.lock").read_text())
bargs = ["--entry", "persist", "--inputs", '{"title":"groceries","body":"milk"}', "--allow", "store.read,store.write,outbox.write"]
notes = Corpus("notes", N, "notes.prm", notes_lock, N / "notes-native", bargs, bargs, "notes")
true_bytes = notes_lock["modules"]["notes"]["bytes"]


def with_bytes(value):
    return canonical(relock({**notes_lock, "modules": {k: {**v, "bytes": value} for k, v in notes_lock["modules"].items()}})) + "\n"


MAL = ("E_LOCK_INVALID", "Malformed lock entry for notes")
CHG = ("E_LOCK_MISMATCH", "Locked module notes has changed")
HASH = ("E_LOCK_INVALID", "Lockfile hash does not match its content")
NOTJSON = ("E_LOCK_INVALID", "Lockfile is not valid JSON")
notes.feed("control_untampered", canonical(notes_lock) + "\n", ("paused", None))
notes.feed("bytes_2pow70", with_bytes(2 ** 70), MAL, native_expect=HASH, note="beyond u64: design/lockfile.md discloses E_LOCK_INVALID on both with different messages (serde parses it as a float)")
notes.feed("bytes_2pow62", with_bytes(2 ** 62), MAL, note="r1 traceback; r2 P2 native `paused`")
notes.feed("bytes_2pow64", with_bytes(2 ** 64), MAL, native_expect=HASH, note="u64 max + 1, beyond u64 (disclosed)")
notes.feed("bytes_u64_max", with_bytes(2 ** 64 - 1), MAL, note="r2 P2 native `paused`")
notes.feed("bytes_2pow63", with_bytes(2 ** 63), MAL, note="r2 P2 native `paused`")
notes.feed("bytes_i64_max", with_bytes(2 ** 63 - 1), MAL, note="r2 P2 native `paused`")
notes.feed("bytes_2pow40", with_bytes(2 ** 40), MAL, note="r2 P2 native `paused`")
notes.feed("bytes_max_plus_1", with_bytes(MAX + 1), MAL, note="r2 P2 native `paused`")
notes.feed("bytes_max", with_bytes(MAX), CHG, note="in range: content mismatch; r2 native `paused`")
notes.feed("bytes_zero", with_bytes(0), CHG, note="in range; r2 native `paused`")
notes.feed("bytes_true_plus_1", with_bytes(true_bytes + 1), CHG, note="r2 native `paused`")
notes.feed("bytes_true_minus_1", with_bytes(true_bytes - 1), CHG, note="r2 native `paused`")
notes.feed("bytes_neg1", with_bytes(-1), MAL, note="r2 P2 native `paused`")
notes.feed("bytes_i64_min", with_bytes(-(2 ** 63)), MAL, note="r2 P2 native `paused`")
notes.feed("bytes_i64_min_minus_1", with_bytes(-(2 ** 63) - 1), MAL, native_expect=HASH, note="below i64, beyond u64 (disclosed)")
notes.feed("bytes_string", with_bytes("123"), MAL)
notes.feed("bytes_float_integral", with_bytes(float(true_bytes)), MAL, note="JSON 123.0: not an int on the reference, as_i64 None on the binary; hash agreement depends on each canonical form's float spelling")
notes.feed("bytes_bool", with_bytes(True), MAL)
notes.feed("bytes_null", with_bytes(None), MAL)
notes.feed("bytes_list", with_bytes([true_bytes]), MAL)
notes.feed("bytes_exponent_literal", with_bytes(true_bytes).replace(f'"bytes":{true_bytes}', '"bytes":1e30'), HASH, note="text replaced after hashing: the hash statement fires on both")
notes.feed("bytes_4000_digits", with_bytes(true_bytes).replace(f'"bytes":{true_bytes}', '"bytes":' + "9" * 4000), HASH, native_expect=NOTJSON,
           note="beyond u64 (disclosed class): CPython parses the integer and the hash statement fires; serde overflows the float and says not valid JSON [prediction, recorded as observed]")
notes.feed("bytes_5000_digits", with_bytes(true_bytes).replace(f'"bytes":{true_bytes}', '"bytes":' + "9" * 5000), NOTJSON, note="beyond CPython's int-string digit limit")

# two processes per engine on the 2**62 lock at once: every one refuses, no store, no traceback
procs = [subprocess.Popen([PY, "-m", "primordial", "run", "notes.prm", *bargs, "--store", "st/conc-ref.sqlite", "--run-id", "c-1", "--lock", "bytes_2pow62.lock", "--json"],
                          cwd=str(N), env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(2)]
procs += [subprocess.Popen([str(N / "notes-native"), *bargs, "--store", "st/conc-nat.sqlite", "--run-id", "c-1", "--lock", "bytes_2pow62.lock", "--json"],
                           cwd=str(N), env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(2)]
outs = [p.communicate(timeout=120) for p in procs]
codes = [json.loads(o[0]).get("diagnostic", {}).get("code") if o[0].strip().startswith("{") else None for o in outs]
R.record("P2-notes", "concurrent_2pow62_refusals_both_engines", "4x E_LOCK_INVALID, no store, no traceback",
         {"codes": codes, "exits": [p.returncode for p in procs], "stderr_tracebacks": ["Traceback" in o[1] for o in outs], "stores": sorted(f.name for f in N.glob("st/conc-*"))},
         "PASS" if codes == ["E_LOCK_INVALID"] * 4 and not list(N.glob("st/conc-*")) and not any("Traceback" in o[1] for o in outs) else "FAIL")

# ---------------------------------------------------------------- the three-module package, locked and compiled fresh, both engines
P = S / "pkg"
write(P / "main.prm", "module main; import util; task main(x: I64) -> I64 effects[] { return util::twice(x); }")
write(P / "util.prm", "module util; import data; fn twice(x: I64) -> I64 { return x + x + data::zero(); }")
write(P / "data.prm", "module data; fn zero() -> I64 { return 0; }")
R.expect("setup", "package_lock_created", "created", cli("lock", "main.prm", "--json", cwd=P))
t0 = time.time()
R.expect("setup", "package_compile_fresh_binary", "compiled", cli("compile", "main.prm", "--output", "main-native", "--no-notices", "--json", cwd=P), note=f"{round(time.time() - t0, 1)} s")
pdoc = json.loads((P / "primordial.lock").read_text())
pargs = ["--inputs", '{"x": 21}']
pkg = Corpus("pkg", P, "main.prm", pdoc, P / "main-native", pargs, pargs, "data")


def pkg_bytes(value):
    return canonical(relock({**pdoc, "modules": {**pdoc["modules"], "data": {**pdoc["modules"]["data"], "bytes": value}}})) + "\n"


PMAL = ("E_LOCK_INVALID", "Malformed lock entry for data")
PCHG = ("E_LOCK_MISMATCH", "Locked module data has changed")
pkg.feed("control_untampered", canonical(pdoc) + "\n", ("paused", None))
pkg.feed("data_bytes_2pow70", pkg_bytes(2 ** 70), PMAL, native_expect=HASH, note="beyond u64 (disclosed)")
pkg.feed("data_bytes_2pow62", pkg_bytes(2 ** 62), PMAL)
pkg.feed("data_bytes_max_plus_1", pkg_bytes(MAX + 1), PMAL)
pkg.feed("data_bytes_neg1", pkg_bytes(-1), PMAL)
pkg.feed("data_bytes_max", pkg_bytes(MAX), PCHG)
pkg.feed("data_bytes_u64_max", pkg_bytes(2 ** 64 - 1), PMAL)
pkg.feed("data_bytes_zero", pkg_bytes(0), PCHG)
# scratch footprint
R.record("footprint", "scratch_bytes", "observation", subprocess.run(["du", "-sk", str(SCRATCH)], capture_output=True, text=True).stdout.split()[0] + " KiB", "INFO")
print(json.dumps(R.counts()))
