# Revalidation of simplicity_r1 findings F1–F8 after reports/simplicity_repair_1.md.
# Every expectation below is the validator's reading of README.md / SPEC-v1.md / apps/README.md
# as they stand now; the repair receipt was read as a claim only. Results: results_f.json.
import hashlib, json, os, re, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from problib import *

R = Results("results_f.json")
S = SCRATCH / "f"
if S.exists():
    shutil.rmtree(S)
S.mkdir(parents=True)
README = (REPO / "language/README.md").read_text(encoding="utf-8")
SPEC = (REPO / "language/SPEC-v1.md").read_text(encoding="utf-8")
APPS = (REPO / "language/apps/README.md").read_text(encoding="utf-8")


def canonical(v):
    return json.dumps(v, sort_keys=True, ensure_ascii=True, separators=(",", ":"))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def relock(doc):
    body = {k: v for k, v in doc.items() if k != "lock_hash"}
    doc = dict(body)
    doc["lock_hash"] = sha(canonical(body).encode())
    return doc


def val(r):
    j = r["json"] if isinstance(r["json"], dict) else {}
    return j.get("result", j.get("value"))


def fenced(text, first_line):
    blocks = re.findall(r"```[a-z]*\n(.*?)```", text, re.S)
    for b in blocks:
        if b.startswith(first_line):
            return b
    raise SystemExit(f"no fenced block starting {first_line!r}")


# ------------------------------------------------------------------ F1: README durable walkthrough as written
notes_src = fenced(README, "module notes;")
D = S / "f1"
D.mkdir()
write(D / "notes.prm", notes_src)
(D / "out").mkdir()
r = R.expect("F1", "readme_lock_notes", "created", cli("lock", "notes.prm", "--json", cwd=D))
R.record("F1", "readme_lock_modules", "['notes']", str((r and True) and json.loads((D / "primordial.lock").read_text())["entry"]), "PASS" if (D / "primordial.lock").exists() and json.loads((D / "primordial.lock").read_text())["entry"] == "notes" else "FAIL")
durable = ["run", "notes.prm", "--entry", "persist", "--inputs", '{"title":"groceries","body":"milk"}',
           "--store", "out/notes.sqlite", "--run-id", "notes-1", "--allow", "store.read,store.write,outbox.write"]
r1 = cli(*durable, "--lock", "primordial.lock", "--json", cwd=D)
R.expect("F1", "readme_run_1_paused", "paused", r1, exit_expected=0, exit_ok=r1["exit"] == 0)
r2 = cli(*durable, "--lock", "primordial.lock", "--json", cwd=D)
R.expect("F1", "readme_run_2_complete", "complete", r2)
r3 = cli(*durable, "--json", cwd=D)  # replay without --lock: README says it works because notes-1 exists
R.expect("F1", "readme_run_3_replay_without_lock", "complete", r3)
R.record("F1", "readme_replay_same_receipt", "identical result", "same" if val(r2) == val(r3) else "differs",
         "PASS" if val(r2) == val(r3) else "FAIL")
# second run id in the same store needs --lock again
r4 = cli(*durable[:-4], "--run-id", "notes-2", "--allow", "store.read,store.write,outbox.write", "--json", cwd=D)
R.expect("F1", "readme_second_id_without_lock", "E_LOCK_REQUIRED", r4)
# fresh store without --lock: refused, no store created
(D / "fresh").mkdir()
r5 = cli("run", "notes.prm", "--entry", "persist", "--inputs", '{"title":"groceries","body":"milk"}', "--store", "fresh/n.sqlite",
         "--run-id", "notes-1", "--allow", "store.read,store.write,outbox.write", "--json", cwd=D)
R.expect("F1", "readme_fresh_store_without_lock", "E_LOCK_REQUIRED", r5)
R.record("F1", "readme_fresh_store_no_file", "no file in fresh/", sorted(os.listdir(D / "fresh")), "PASS" if not os.listdir(D / "fresh") else "FAIL")
# without grants: exact E_PERMISSION text (before the store is opened)
r6 = cli("run", "notes.prm", "--entry", "persist", "--inputs", '{"title":"groceries","body":"milk"}', "--store", "fresh/n2.sqlite",
         "--run-id", "notes-1", "--lock", "primordial.lock", "--json", cwd=D)
R.record("F1", "readme_no_grants_text", 'E_PERMISSION "Host has not granted: outbox.write, store.read, store.write"',
         f'{r6["code"]} "{r6["message"]}"', "PASS" if r6["code"] == "E_PERMISSION" and r6["message"] == "Host has not granted: outbox.write, store.read, store.write" else "FAIL", result=r6)
R.record("F1", "readme_no_grants_no_file", "no n2.sqlite", sorted(os.listdir(D / "fresh")), "PASS" if not os.listdir(D / "fresh") else "FAIL")
# edit notes.prm after locking -> E_LOCK_MISMATCH "Locked module notes has changed"; --update repairs
write(D / "notes.prm", notes_src.replace('": "', '" - "'))
r7 = cli(*durable, "--lock", "primordial.lock", "--json", cwd=D)
R.record("F1", "readme_edit_after_lock", 'E_LOCK_MISMATCH "Locked module notes has changed"', f'{r7["code"]} "{r7["message"]}"',
         "PASS" if (r7["code"], r7["message"]) == ("E_LOCK_MISMATCH", "Locked module notes has changed") else "FAIL", result=r7)
R.expect("F1", "readme_lock_update", "updated", cli("lock", "notes.prm", "--update", "--json", cwd=D), note="status name is the validator's guess; any success status counts if the next run passes")
r8 = cli(*durable[:-4], "--run-id", "notes-3", "--allow", "store.read,store.write,outbox.write", "--lock", "primordial.lock", "--json", cwd=D)
R.expect("F1", "readme_run_after_update", "paused", r8)
# SPEC-v1 repair row: E_HOST_REQUIRED -> pass --store, --run-id, grants and (new id) --lock
write(D / "notes.prm", notes_src)
cli("lock", "notes.prm", "--update", "--json", cwd=D)
r9 = cli("run", "notes.prm", "--entry", "persist", "--inputs", '{"title":"a","body":"b"}', "--json", cwd=D)
R.expect("F1", "spec_row_host_required_before", "E_HOST_REQUIRED", r9)
r10 = cli("run", "notes.prm", "--entry", "persist", "--inputs", '{"title":"a","body":"b"}', "--store", "out/row.sqlite", "--run-id", "row-1",
          "--allow", "store.read,store.write,outbox.write", "--lock", "primordial.lock", "--json", cwd=D)
R.expect("F1", "spec_row_host_required_repaired", "paused", r10)
R.record("F1", "spec_has_lock_required_row", "row present", "present" if "| E_LOCK_REQUIRED |" in SPEC else "absent", "PASS" if "| E_LOCK_REQUIRED |" in SPEC else "FAIL")
R.record("F1", "public_docs_name_E_LOCK_REQUIRED", "README, SPEC-v1, apps/README", [n for n, t in (("README", README), ("SPEC-v1", SPEC), ("apps/README", APPS)) if "E_LOCK_REQUIRED" in t],
         "PASS" if all("E_LOCK_REQUIRED" in t for t in (README, SPEC, APPS)) else "FAIL")

# ------------------------------------------------------------------ F1: apps/README commands (store paths moved into a sub-folder of the ignored language/out/)
APPOUT = "language/out/simplicity_reval_r1"
shutil.rmtree(REPO / APPOUT, ignore_errors=True)
(REPO / APPOUT).mkdir(parents=True)
cmds = re.findall(r"```sh\n(.*?)```", APPS, re.S)
shell_cmds = []
for block in cmds:
    for raw in block.replace("\\\n", " ").splitlines():
        raw = raw.strip()
        if raw.startswith("python3 -m primordial"):
            shell_cmds.append(raw.replace("language/out/", APPOUT + "/"))
R.record("F1", "apps_readme_command_count", "8 primordial commands (2 lock, 1 indexer, 3 inventory, 2 worker)", len(shell_cmds), "PASS" if len(shell_cmds) == 8 else "FAIL", commands=shell_cmds)


def sh(cmd):
    import shlex
    argv = shlex.split(cmd)
    argv[0:2] = [PY, "-m"]
    return run(argv)


for cmd in shell_cmds:
    if " lock " in cmd:
        R.expect("F1", "apps_" + cmd.split()[4].split("/")[-1], "created", sh(cmd))
idx = [c for c in shell_cmds if "indexer.prm" in c][0]
ri = sh(idx)
R.record("F1", "apps_indexer_without_store", "complete, no lock", summary(ri), "PASS" if ri["status"] == "complete" else "FAIL", result=ri)
inv = [c for c in shell_cmds if "inventory.prm" in c and " run " in c]
wk = [c for c in shell_cmds if "worker.prm" in c and " run " in c]
a1, a2 = sh(inv[0]), sh(inv[0])
R.expect("F1", "apps_inventory_add_1", "paused", a1)
R.expect("F1", "apps_inventory_add_2", "complete", a2)
snap = json.dumps(val(a2)) if a2["json"] else ""
R.record("F1", "apps_inventory_add_snapshot", "stock 12, version 1, add", snap[:300], "PASS" if all(s in snap for s in ('"stock"', "12", '"version"', "1", "add")) else "FAIL")
b1, b2 = sh(inv[1]), sh(inv[1])
R.expect("F1", "apps_inventory_reserve_1", "paused", b1)
R.expect("F1", "apps_inventory_reserve_2", "complete", b2)
snap2 = json.dumps(val(b2)) if b2["json"] else ""
R.record("F1", "apps_inventory_reserve_snapshot", "stock 7, version 2", snap2[:300], "PASS" if ('"stock"' in snap2 and ": 7" in snap2 or '"stock": 7' in snap2 or '"stock":7' in snap2) and ("2" in snap2) else "FAIL")
c1 = sh(inv[2])
R.record("F1", "apps_inventory_read", "complete or paused", summary(c1), "PASS" if c1["status"] in ("complete", "paused") else "FAIL", result=c1)
e1 = sh(wk[0])
R.expect("F1", "apps_worker_enqueue", "complete", e1)
R.record("F1", "apps_worker_enqueue_sequence_0", "0", json.dumps(val(e1))[:200] if e1["json"] else "", "PASS" if e1["json"] and "0" in json.dumps(val(e1)) else "FAIL")
w1, w2, w3 = sh(wk[1]), sh(wk[1]), sh(wk[1])
R.expect("F1", "apps_worker_1", "paused", w1)
R.expect("F1", "apps_worker_2", "paused", w2)
R.expect("F1", "apps_worker_3", "complete", w3)
R.record("F1", "apps_worker_receipt", "WorkReceipt", json.dumps(val(w3))[:200] if w3["json"] else "", "PASS" if w3["json"] and "WorkReceipt" in json.dumps(val(w3)) else "FAIL")
# the apps/README claim: without --lock the first command is refused and no store is created
nolock = inv[0].replace(f"--lock {APPOUT}/inventory.lock", "").replace(f"{APPOUT}/inventory.sqlite", f"{APPOUT}/nolock.sqlite")
n1 = sh(nolock)
R.expect("F1", "apps_inventory_without_lock", "E_LOCK_REQUIRED", n1)
R.record("F1", "apps_inventory_without_lock_no_store", "no nolock.sqlite", sorted(p.name for p in (REPO / APPOUT).glob("nolock*")), "PASS" if not list((REPO / APPOUT).glob("nolock*")) else "FAIL")
# apps/README: second lock at the default path would be E_LOCK_EXISTS (claim)
pk = S / "f1_apps_default_lock"
shutil.copytree(REPO / "language/apps", pk)
l1 = cli("lock", "inventory.prm", "--json", cwd=pk)
l2 = cli("lock", "worker.prm", "--json", cwd=pk)
R.expect("F1", "apps_default_lock_first", "created", l1)
R.expect("F1", "apps_default_lock_second_collides", "E_LOCK_EXISTS", l2)

# ------------------------------------------------------------------ F2: SPEC-v1 inventory example checks and is canonical
ex = fenced(SPEC, "module example;")
E = S / "f2"
write(E / "example.prm", ex)
write(E / "utilities.prm", "module utilities;\n")
R.expect("F2", "spec_example_checks", "checked", cli("check", str(E / "example.prm"), "--root", str(E), "--json"))
rf = cli("fmt", str(E / "example.prm"), "--root", str(E), "--check", "--json")
R.record("F2", "spec_example_fmt_check", "changed false", rf["json"].get("changed") if rf["json"] else summary(rf), "PASS" if rf["json"] and rf["json"].get("changed") is False else "FAIL", result=rf)
R.record("F2", "spec_example_uses_Absent", "Absent(Text), no Missing", "Absent" if "Absent(Text)" in ex and "Missing" not in ex else ex, "PASS" if "Absent(Text)" in ex and "Missing" not in ex else "FAIL")
R.expect("F2", "spec_Missing_still_reserved", "E_DUPLICATE", cli("check", str(write(E / "missing.prm", ex.replace("Absent", "Missing").replace("module example;", "module missing;"))), "--root", str(E), "--json"))
rr = cli("run", str(E / "example.prm"), "--root", str(E), "--inputs", '{"input":[7,8]}', "--json")
R.record("F2", "spec_example_runs", "7", val(rr) if rr["json"] else summary(rr), "PASS" if val(rr) == 7 else "FAIL", result=rr)

# ------------------------------------------------------------------ F4 + F3: compile with --no-notices; binary lock rule
N = S / "f3"
N.mkdir()
write(N / "notes.prm", notes_src)
cli("lock", "notes.prm", "--json", cwd=N)
rc = cli("compile", "notes.prm", "--output", "notes-native", "--no-notices", "--json", cwd=N)
R.expect("F4", "compile_no_notices_accepted", "compiled", rc)
R.record("F4", "compile_no_notices_null", "notices null", rc["json"].get("notices", "absent") if rc["json"] else summary(rc), "PASS" if rc["json"] and rc["json"].get("notices", 1) is None else "FAIL")
R.record("F4", "compile_no_notices_no_bundle", "no notes-native.notices/", (N / "notes-native.notices").exists(), "PASS" if not (N / "notes-native.notices").exists() else "FAIL")
rc2 = cli("compile", "notes.prm", "--output", "notes-native-2", "--json", cwd=N)
R.record("F4", "compile_default_writes_bundle", "notes-native-2.notices/ exists", (N / "notes-native-2.notices").exists(), "PASS" if (N / "notes-native-2.notices").exists() else "FAIL", seconds=rc2["seconds"])
BIN = N / "notes-native"
bargs = ["--entry", "persist", "--inputs", '{"title":"groceries","body":"milk"}', "--allow", "store.read,store.write,outbox.write"]
(N / "native").mkdir()


def nat(*args):
    return run([str(BIN), *args], cwd=N)


b1 = nat(*bargs, "--store", "native/n.sqlite", "--run-id", "native-1")
R.expect("F3", "native_new_id_without_lock", "E_LOCK_REQUIRED", b1)
R.record("F3", "native_new_id_without_lock_no_file", "native/ empty", sorted(os.listdir(N / "native")), "PASS" if not os.listdir(N / "native") else "FAIL")
ref1 = cli("run", "notes.prm", *bargs, "--store", "native/r.sqlite", "--run-id", "native-1", "--json", cwd=N)
R.record("F3", "engines_agree_lock_required_message", "same code and message", {"native": (b1["code"], b1["message"]), "ref": (ref1["code"], ref1["message"])},
         "PASS" if (b1["code"], b1["message"]) == (ref1["code"], ref1["message"]) else "FAIL")
b2 = nat(*bargs, "--store", "native/n.sqlite", "--run-id", "native-1", "--lock", "primordial.lock")
R.expect("F3", "native_new_id_with_lock_paused", "paused", b2, exit=b2["exit"])
b3 = nat(*bargs, "--store", "native/n.sqlite", "--run-id", "native-1")
R.expect("F3", "native_resume_without_lock", "complete", b3)
rr1 = cli("run", "notes.prm", *bargs, "--store", "native/n.sqlite", "--run-id", "native-1", "--json", cwd=N)
R.expect("F3", "reference_replays_native_store_without_lock", "complete", rr1)
R.record("F3", "cross_engine_same_result", "same Receipt", {"native": val(b3) if b3["json"] else None, "ref": val(rr1) if rr1["json"] else None},
         "PASS" if b3["json"] and rr1["json"] and val(b3) == val(rr1) else "FAIL")
b4 = nat(*bargs, "--store", "native/n.sqlite", "--run-id", "native-2")
R.expect("F3", "native_second_id_without_lock", "E_LOCK_REQUIRED", b4)
# reference-minted identity resumed by the binary (reverse direction)
rr2 = cli("run", "notes.prm", *bargs, "--store", "native/n.sqlite", "--run-id", "ref-1", "--lock", "primordial.lock", "--json", cwd=N)
R.expect("F3", "reference_mints_ref-1", "paused", rr2)
b5 = nat(*bargs, "--store", "native/n.sqlite", "--run-id", "ref-1")
R.expect("F3", "native_resumes_reference_identity", "complete", b5)
# argument errors precede the policy and leave no file
b6 = nat(*bargs, "--store", "native/x.sqlite", "--run-id", "bad id")
R.expect("F3", "native_bad_run_id_before_policy", "E_RUN_ID", b6)
b7 = nat(*bargs, "--store", "native/x.sqlite", "--run-id", "x-1", "--fuel", "0")
R.expect("F3", "native_fuel_0_before_policy", "E_BUDGET", b7)
R.record("F3", "native_arg_errors_no_file", "no native/x.sqlite", (N / "native/x.sqlite").exists(), "PASS" if not (N / "native/x.sqlite").exists() else "FAIL")
# tampered locks, both engines
lock = json.loads((N / "primordial.lock").read_text())
tampers = {
    "other_closure_rehashed": relock({**lock, "closure_hash": "0" * 64}),
    "module_hash_edited_not_rehashed": {**lock, "modules": {k: {**v, "sha256": "f" * 64} for k, v in lock["modules"].items()}},
    "wrong_schema": {**lock, "schema": "primordial-lock-9"},
    "extra_field_rehashed": relock({**lock, "extra": 1}),
    "wrong_entry_rehashed": relock({**lock, "entry": "other", "modules": {**lock["modules"], "other": lock["modules"]["notes"]}}),  # two entries on one path
    "empty_modules_rehashed": relock({**lock, "modules": {}}),
    "bytes_as_string_rehashed": relock({**lock, "modules": {k: {**v, "bytes": str(v["bytes"])} for k, v in lock["modules"].items()}}),
    "not_an_object": [1, 2],
}
expected_codes = {"other_closure_rehashed": "E_LOCK_MISMATCH", "module_hash_edited_not_rehashed": "E_LOCK_INVALID", "wrong_schema": "E_LOCK_SCHEMA",
                  "extra_field_rehashed": "E_LOCK_INVALID", "wrong_entry_rehashed": {"E_LOCK_MISMATCH", "E_LOCK_COLLISION"},
                  "empty_modules_rehashed": "E_LOCK_INVALID", "bytes_as_string_rehashed": "E_LOCK_INVALID", "not_an_object": "E_LOCK_INVALID"}
for name, doc in tampers.items():
    p = write(N / f"tamper_{name}.lock", json.dumps(doc))
    nb = nat(*bargs, "--store", "native/t.sqlite", "--run-id", f"t-{name}", "--lock", str(p))
    nr = cli("run", "notes.prm", *bargs, "--store", "native/t.sqlite", "--run-id", f"t-{name}", "--lock", str(p), "--json", cwd=N)
    exp = expected_codes[name]
    R.expect("F3", f"tamper_{name}_native", exp, nb)
    R.expect("F3", f"tamper_{name}_reference", exp, nr)
    both = {"native": (nb["code"], nb["message"]), "ref": (nr["code"], nr["message"])}
    if name == "wrong_entry_rehashed":
        R.record("F3", f"tamper_{name}_agree", "both refuse; codes may differ (path collision is a source-level check the binary cannot make)", both, "INFO" if nb["code"] and nr["code"] else "FAIL")
    else:
        R.record("F3", f"tamper_{name}_agree", "same code (and message)", both, "PASS" if nb["code"] == nr["code"] else "FAIL", same_message=nb["message"] == nr["message"])
R.record("F3", "tamper_no_store_created", "no native/t.sqlite", (N / "native/t.sqlite").exists(), "PASS" if not (N / "native/t.sqlite").exists() else "FAIL")
# absent lock file; empty file; directory as lock; symlink to the real lock; lock > 4 MiB
na = nat(*bargs, "--store", "native/t.sqlite", "--run-id", "t-absent", "--lock", "nope.lock")
ra = cli("run", "notes.prm", *bargs, "--store", "native/t.sqlite", "--run-id", "t-absent", "--lock", "nope.lock", "--json", cwd=N)
R.expect("F3", "absent_lock_native", "E_LOCK_MISSING", na)
R.expect("F3", "absent_lock_reference", "E_LOCK_MISSING", ra)
write(N / "empty.lock", "")
R.expect("F3", "empty_lock_native", "E_LOCK_INVALID", nat(*bargs, "--store", "native/t.sqlite", "--run-id", "t-e", "--lock", "empty.lock"))
R.expect("F3", "empty_lock_reference", "E_LOCK_INVALID", cli("run", "notes.prm", *bargs, "--store", "native/t.sqlite", "--run-id", "t-e", "--lock", "empty.lock", "--json", cwd=N))
(N / "dir.lock").mkdir()
nd = nat(*bargs, "--store", "native/t.sqlite", "--run-id", "t-d", "--lock", "dir.lock")
rd = cli("run", "notes.prm", *bargs, "--store", "native/t.sqlite", "--run-id", "t-d", "--lock", "dir.lock", "--json", cwd=N)
R.expect("F3", "dir_lock_native", {"E_LOCK_MISSING", "E_LOCK_INVALID"}, nd)
R.expect("F3", "dir_lock_reference", {"E_LOCK_MISSING", "E_LOCK_INVALID"}, rd)
R.record("F3", "dir_lock_agree", "same code", (nd["code"], rd["code"]), "PASS" if nd["code"] == rd["code"] else "FAIL")
os.symlink(N / "primordial.lock", N / "link.lock")
R.expect("F3", "symlink_lock_native", "paused", nat(*bargs, "--store", "native/s.sqlite", "--run-id", "s-1", "--lock", "link.lock"))
R.expect("F3", "symlink_lock_reference", "paused", cli("run", "notes.prm", *bargs, "--store", "native/s2.sqlite", "--run-id", "s-1", "--lock", "link.lock", "--json", cwd=N))
with open(N / "big.lock", "w") as f:
    f.write(json.dumps(lock))
    f.write(" " * (4 * 1048576 + 16))
nbig = nat(*bargs, "--store", "native/t.sqlite", "--run-id", "t-big", "--lock", "big.lock")
rbig = cli("run", "notes.prm", *bargs, "--store", "native/t.sqlite", "--run-id", "t-big", "--lock", "big.lock", "--json", cwd=N)
R.record("F3", "big_lock_both", 'E_LOCK_INVALID "Lockfile exceeds 4 MiB" on both', {"native": (nbig["code"], nbig["message"]), "ref": (rbig["code"], rbig["message"])},
         "PASS" if (nbig["code"], nbig["message"]) == (rbig["code"], rbig["message"]) == ("E_LOCK_INVALID", "Lockfile exceeds 4 MiB") else "FAIL")
# --lock on other binary subcommands / reference
R.expect("F3", "native_runtime_inspect_lock", "E_ARGUMENT", nat("runtime-inspect", "--store", "native/n.sqlite", "--run-id", "native-1", "--lock", "primordial.lock"))
ri = cli("runtime-inspect", "--store", "native/n.sqlite", "--run-id", "native-1", "--lock", "primordial.lock", cwd=N)
R.record("F3", "reference_runtime_inspect_lock", "argparse exit 2", f"exit={ri['exit']}", "PASS" if ri["exit"] == 2 else "FAIL", stderr=ri["stderr"][-300:])
R.expect("F3", "native_runtime_inspect_ok", {"complete", "json"}, nat("runtime-inspect", "--store", "native/n.sqlite", "--run-id", "native-1"), note="any JSON without diagnostic counts")
# compile --lock with a tampered lock must refuse the build
rcl = cli("compile", "notes.prm", "--output", "never-built", "--no-notices", "--lock", "tamper_other_closure_rehashed.lock", "--json", cwd=N)
R.expect("F3", "compile_with_tampered_lock", "E_LOCK_MISMATCH", rcl)
R.record("F3", "compile_with_tampered_lock_no_binary", "never-built absent", (N / "never-built").exists(), "PASS" if not (N / "never-built").exists() else "FAIL")

# ------------------------------------------------------------------ F5: binary options documented in README
cli_rs = (REPO / "language/primordial/native_src/src/cli.rs").read_text()
names = sorted(set(re.findall(r'"(--[a-z-]+)"', cli_rs)))
para = README[README.index("### Compile a general program"):README.index("## Run the v0.1 example")]
missing = [n for n in names if n not in para]
R.record("F5", "binary_option_names", "all documented in README compile section", {"count": len(names), "undocumented": missing}, "PASS" if not missing else "FAIL", names=names)
ref_only = [n for n in ("--root", "--stop-after") if n in para]
R.record("F5", "reference_only_options_named", "--root and --stop-after named as reference-only", ref_only, "PASS" if len(ref_only) == 2 else "FAIL")
# every README-named binary option is accepted by the binary (no E_ARGUMENT for the valued ones given a value)
for opt in ("--child-grants", "--fault-config", "--provider-executable", "--timing"):
    rx = nat("--inputs", '{"title":"a","body":"b"}', opt, *([] if opt == "--timing" else [str(N / "nonexistent.json")]))
    R.record("F5", f"binary_accepts_{opt}", "not E_ARGUMENT 'Unknown ... option'", (rx["code"], rx["message"]), "FAIL" if rx["code"] == "E_ARGUMENT" and "Unknown" in (rx["message"] or "") else "PASS", result=rx)
rx = nat("--inputs", '{"title":"a","body":"b"}', "--root", ".")
R.record("F5", "binary_rejects_root", 'E_ARGUMENT "Unknown or incomplete option --root"', (rx["code"], rx["message"]), "PASS" if (rx["code"], rx["message"]) == ("E_ARGUMENT", "Unknown or incomplete option --root") else "FAIL")

# ------------------------------------------------------------------ F6: reconcile/contract documented; help text
docs = {p: (REPO / "language" / p).read_text() for p in ("README.md", "SPEC-v1.md", "apps/README.md")}
for d in (REPO / "language/design").glob("*.md"):
    docs["design/" + d.name] = d.read_text()
for term in ("primordial reconcile", "contract approve", "contract check", "contract init-authority", "contract prove", "--address", "--approval-name", "--authority-dir", "--epoch", "--lean", "--spec", "primordial fmt"):
    hits = [k for k, t in docs.items() if term in re.sub(r"\s+", " ", t)]
    public = [h for h in hits if not h.startswith("design/")]
    R.record("F6", f"doc_{term.replace(' ', '_')}", "in a public document (README/SPEC-v1/apps/README)", hits, "PASS" if public else "FAIL")
nohelp = [l for l in run(["grep", "-n", "add_argument", *[str(p) for p in (REPO / "language/primordial").glob("*.py")]])["stdout"].splitlines() if "help=" not in l]
R.record("F6", "add_argument_without_help", "only --version", [tilde(l) for l in nohelp], "PASS" if len(nohelp) == 1 and "--version" in nohelp[0] else "FAIL")
top = (OUT / "help/top.txt").read_text()
subs = re.search(r"\{([a-z,-]+)\}", top).group(1).split(",")
described = [s for s in subs if re.search(rf"^\s+{re.escape(s)}\s+\S", top, re.M)]
R.record("F6", "top_help_describes_every_subcommand", f"{len(subs)} described", len(described), "PASS" if len(described) == len(subs) else "FAIL", subcommands=subs)

# ------------------------------------------------------------------ F7: shipped sources are canonical
shipped = [("language/examples/general/collections.prm", None), ("language/apps/apputil.prm", "language/apps"), ("language/apps/indexer.prm", "language/apps"),
           ("language/apps/inventory.prm", "language/apps"), ("language/apps/worker.prm", "language/apps"), ("language/examples/remembrance.prm", None)]
for path, root in shipped:
    args = ["fmt", path, "--check", "--json"] + (["--root", root] if root else [])
    rf = cli(*args)
    R.record("F7", "fmt_check_" + Path(path).name, "changed false", rf["json"].get("changed") if rf["json"] else summary(rf), "PASS" if rf["json"] and rf["json"].get("changed") is False else "FAIL", result=rf)
    # idempotence: fmt output == source bytes
    rp = cli("fmt", path, *(["--root", root] if root else []))
    src = (REPO / path).read_text()
    same = rp["stdout_full"].rstrip("\n") == src.rstrip("\n")
    R.record("F7", "fmt_fixed_point_" + Path(path).name, "fmt output equals file", "equal" if same else "differs", "PASS" if same else "FAIL")
rn = cli("fmt", "notes.prm", "--check", "--json", cwd=D)
R.record("F7", "fmt_check_readme_notes", "changed false", rn["json"].get("changed") if rn["json"] else summary(rn), "PASS" if rn["json"] and rn["json"].get("changed") is False else "FAIL")
# benchmarks workloads: receipt says they still fail; record as observation
for w in sorted((REPO / "language/benchmarks/workloads").glob("*.prm")):
    rw = cli("fmt", str(w), "--check", "--json")
    R.record("F7", "fmt_check_workload_" + w.name, "observation (receipt: not canonical)", summary(rw) if rw["code"] else rw["json"].get("changed"), "INFO", result=rw)

# ------------------------------------------------------------------ F8: one spelling per construct
G = S / "f8"
H = "module probe;\n"


def chk(name, src, expected, **kw):
    p = write(G / f"{name}.prm", src)
    return R.expect("F8", name, expected, cli("check", str(p), "--json"), **kw)


chk("tc_list", H + "task main() -> I64 effects [] { let xs: List<I64> = [1, 2,]; return xs[0]; }\n", "E_PARSE")
chk("tc_record_ctor", H + "record R { a: I64 }\ntask main() -> I64 effects [] { let r: R = R { a: 1, }; return r.a; }\n", "E_PARSE")
chk("tc_record_decl", H + "record R { a: I64, }\ntask main() -> I64 effects [] { return 1; }\n", "E_PARSE")
chk("tc_union_decl", H + "union U { A(I64), B(), }\ntask main() -> I64 effects [] { return 1; }\n", "E_PARSE")
chk("tc_params", H + "fn f(x: I64,) -> I64 { return x; }\ntask main() -> I64 effects [] { return f(1); }\n", "E_PARSE")
chk("tc_call_args", H + "fn f(x: I64) -> I64 { return x; }\ntask main() -> I64 effects [] { return f(1,); }\n", "E_PARSE")
chk("tc_match_arms", H + "task main() -> I64 effects [] { return match Ok<I64>(1) { Ok(v) => v, Err(e) => 0, }; }\n", "E_PARSE")
chk("tc_type_args", H + "fn id<T>(v: T) -> T { return v; }\ntask main() -> I64 effects [] { return id<I64,>(1); }\n", "E_PARSE")
chk("tc_effects", H + "task main() -> I64 effects [store.read,] { return 1; }\n", "E_PARSE")
chk("tc_type_params", H + "fn id<T,>(v: T) -> T { return v; }\ntask main() -> I64 effects [] { return id<I64>(1); }\n", "E_PARSE")
chk("tc_pattern_bindings", H + "union P { Pair(I64, I64) }\ntask main() -> I64 effects [] { return match Pair(1, 2) { Pair(a, b,) => a }; }\n", "E_PARSE")
chk("tc_union_ctor_args", H + "union P { Pair(I64, I64,) }\ntask main() -> I64 effects [] { return 1; }\n", "E_PARSE")
chk("tc_import_list_na", H + "task main() -> I64 effects [] { return [1, 2]; }\n", "E_TYPE", note="control: a real type error, not E_PARSE")
for lit, exp in (("007", "E_PARSE"), ("-007", "E_PARSE"), ("00", "E_PARSE"), ("-00", "E_PARSE"), ("0123456789", "E_PARSE"), ("0", "checked"), ("-0", "checked"), ("10 - 1", "checked"), ("9223372036854775807", "checked"), ("9223372036854775808", {"E_OVERFLOW", "E_PARSE"}), ("00000000000000000001", "E_PARSE")):
    chk("lit_" + lit.replace(" ", "").replace("-", "neg"), H + f"task main() -> I64 effects [] {{ return {lit}; }}\n", exp)
# leading-zero message exact
rz = cli("check", str(G / "lit_007.prm"), "--json")
R.record("F8", "leading_zero_message", "Integer literal has a leading zero", rz["message"], "PASS" if rz["message"] == "Integer literal has a leading zero" else "FAIL")
# the same spelling rule applies to text at run time via parse_i64 (SPEC-v1 says parse_i64 applies to text)
pz = write(G / "parse_i64.prm", H + 'task main(s: Text) -> I64 effects [] { return match parse_i64(s) { Ok(n) => n, Err(e) => -1 }; }\n')
for s, exp in (("007", -1), ("0", 0), ("-0", 0), ("12", 12)):
    rp = cli("run", str(pz), "--inputs", json.dumps({"s": s}), "--json")
    R.record("F8", f"parse_i64_{s}", exp, val(rp) if rp["json"] else summary(rp), "PASS" if rp["json"] and val(rp) == exp else "FAIL")
# block-bodied arm documented and evaluates
pb = write(G / "block_arm.prm", H + "\ntask main() -> I64 effects [] {\n  return match Ok<I64>(1) {\n    Ok(v) => {\n      let w: I64 = v + 1;\n      return w;\n    },\n    Err(e) => 0\n  };\n}\n")
rb = cli("run", str(pb), "--json")
R.record("F8", "block_arm_evaluates", 2, val(rb) if rb["json"] else summary(rb), "PASS" if rb["json"] and val(rb) == 2 else "FAIL")
R.record("F8", "spec_documents_block_arm", "SPEC-v1 names `=> { let …; return …; }`", "=> { let" in SPEC, "PASS" if "=> { let" in SPEC else "FAIL")
R.record("F8", "spec_documents_trailing_comma_rule", "SPEC-v1 says no trailing comma (E_PARSE)", "trailing" in SPEC and "E_PARSE" in SPEC, "PASS" if "trailing\ncomma" in SPEC or "trailing comma" in SPEC else "FAIL")
rbf = cli("fmt", str(pb), "--check", "--json")
R.record("F8", "block_arm_fmt_canonical", "changed false", rbf["json"].get("changed") if rbf["json"] else summary(rbf), "PASS" if rbf["json"] and rbf["json"].get("changed") is False else "FAIL", result=rbf)

print(json.dumps(R.counts()))
