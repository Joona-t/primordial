# Revalidation round 2, staging hash (N4): r1 found that `runtime_hash` counted every `*.rs` under the resource
# root while the staging copy ignored `target/`, so a `cargo check` run inside native_src broke every later
# `compile` with E_NATIVE_RESOURCES. The product tree is read-only for this validator, so the real `compile`
# path is exercised against a byte-identical copy of the `primordial` package under scratch (PYTHONPATH points
# at the copy; `resource_root()` is `files('primordial')/native_src`, so the copy's native_src is the root) with
# a planted `target/debug/build/*/out/bindgen.rs`, and the function-level rule is probed on scratch copies of
# native_src (planted generated files, __pycache__, a `target` directory inside src, a file named target.rs,
# a copytree with the same ignore set, a real source edit). Results: results_n4.json; log: logs/probe_n4.log.
import hashlib, json, shutil, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from problib import *
sys.path.insert(0, str(REPO / "language"))
from primordial import native_backend as nb  # read-only import of the product; nothing is patched

R = Results("results_n4.json")
S = SCRATCH / "n4"
if S.exists():
    shutil.rmtree(S)
S.mkdir(parents=True)
ROOT = REPO / "language/primordial/native_src"
R.record("N4", "product_tree_has_no_target_dir", "native_src/target absent before the probe", (ROOT / "target").exists(), "PASS" if not (ROOT / "target").exists() else "FAIL")
R.record("N4", "staging_ignore_set", "observation: one constant shared by runtime_hash and copytree", {"STAGING_IGNORE": list(nb.STAGING_IGNORE)}, "INFO")

# ---------------------------------------------------------------- function level, on scratch copies
A = S / "copyA"
shutil.copytree(ROOT, A, ignore=shutil.ignore_patterns("target", "__pycache__"))
clean = nb.runtime_hash(A)
R.record("N4-fn", "copy_hash_equals_root_hash", "same digest for identical files at the same relative paths", {"equal": clean == nb.runtime_hash(ROOT)}, "PASS" if clean == nb.runtime_hash(ROOT) else "FAIL")
gen = A / "target/debug/build/libsqlite3-sys-0000/out"
gen.mkdir(parents=True)
(gen / "bindgen.rs").write_text("pub const X: u8 = 1;\n")
(A / "target/debug/build/serde-0000/out").mkdir(parents=True)
(A / "target/debug/build/serde-0000/out/private.rs").write_text("")
(A / "target/Cargo.toml").write_text("[package]\n")
(A / "target/Cargo.lock").write_text("")
(A / "__pycache__").mkdir()
(A / "__pycache__/x.rs").write_text("fn x() {}\n")
(A / "src/__pycache__").mkdir()
(A / "src/__pycache__/y.rs").write_text("fn y() {}\n")
R.record("N4-fn", "generated_files_under_ignored_dirs_do_not_count", "digest unchanged", {"equal": clean == nb.runtime_hash(A)}, "PASS" if clean == nb.runtime_hash(A) else "FAIL")
B = S / "stagedB"
shutil.copytree(A, B, ignore=shutil.ignore_patterns(*nb.STAGING_IGNORE))
R.record("N4-fn", "staged_copy_hash_equals_digest", "copytree with STAGING_IGNORE reproduces the digest", {"equal": clean == nb.runtime_hash(B), "target_copied": (B / "target").exists(), "pycache_copied": (B / "__pycache__").exists()},
         "PASS" if clean == nb.runtime_hash(B) and not (B / "target").exists() else "FAIL")
# a directory named `target` inside src: skipped by both (consistent), but a real source placed there would be silently dropped
(A / "src/target").mkdir()
(A / "src/target/hidden.rs").write_text("fn hidden() {}\n")
h1 = nb.runtime_hash(A)
C = S / "stagedC"
shutil.copytree(A, C, ignore=shutil.ignore_patterns(*nb.STAGING_IGNORE))
R.record("N4-fn", "target_dir_inside_src_consistent", "observation: both hash and copy skip src/target/*.rs (consistent; such a source would be dropped silently)",
         {"hash_unchanged": h1 == clean, "copied": (C / "src/target/hidden.rs").exists()}, "PASS" if h1 == clean and not (C / "src/target/hidden.rs").exists() else "FAIL")
# a file (not a directory) named target.rs at the root: counted by both
(A / "target.rs").write_text("fn t() {}\n")
h2 = nb.runtime_hash(A)
D = S / "stagedD"
shutil.copytree(A, D, ignore=shutil.ignore_patterns(*nb.STAGING_IGNORE))
R.record("N4-fn", "file_named_target_rs_counted_by_both", "digest changes and the file is copied; staged digest equals root digest",
         {"hash_changed": h2 != clean, "copied": (D / "target.rs").exists(), "staged_equal": nb.runtime_hash(D) == h2}, "PASS" if h2 != clean and (D / "target.rs").exists() and nb.runtime_hash(D) == h2 else "FAIL")
(A / "target.rs").unlink()
# a regular file literally named `target` at the root: ignore_patterns drops it; the hash never counted it (no .rs suffix)
E = S / "copyE"
shutil.copytree(ROOT, E, ignore=shutil.ignore_patterns("target", "__pycache__"))
(E / "target").write_text("not a dir\n")
F = S / "stagedF"
shutil.copytree(E, F, ignore=shutil.ignore_patterns(*nb.STAGING_IGNORE))
R.record("N4-fn", "plain_file_named_target_consistent", "digest unchanged, file not copied, staged digest equal", {"hash_equal": nb.runtime_hash(E) == clean, "copied": (F / "target").exists(), "staged_equal": nb.runtime_hash(F) == clean},
         "PASS" if nb.runtime_hash(E) == clean and not (F / "target").exists() and nb.runtime_hash(F) == clean else "FAIL")
# a real source edit still changes the digest
(A / "src/lib.rs").write_text((A / "src/lib.rs").read_text() + "\n// edited by the validator\n")
R.record("N4-fn", "source_edit_changes_digest", "digest changes", {"changed": nb.runtime_hash(A) != clean}, "PASS" if nb.runtime_hash(A) != clean else "FAIL")
# Cargo.toml / Cargo.lock at the root still count
G = S / "copyG"
shutil.copytree(ROOT, G, ignore=shutil.ignore_patterns("target", "__pycache__"))
(G / "Cargo.lock").write_text((G / "Cargo.lock").read_text() + "\n")
R.record("N4-fn", "cargo_lock_edit_changes_digest", "digest changes", {"changed": nb.runtime_hash(G) != clean}, "PASS" if nb.runtime_hash(G) != clean else "FAIL")

# ---------------------------------------------------------------- real CLI, package copy with a polluted native_src
PKG = S / "pkgcopy/primordial"
shutil.copytree(REPO / "language/primordial", PKG, ignore=shutil.ignore_patterns("target", "__pycache__", "*.orig"))
(PKG / "native_src/target/debug/build/libsqlite3-sys-0000/out").mkdir(parents=True)
(PKG / "native_src/target/debug/build/libsqlite3-sys-0000/out/bindgen.rs").write_text("pub const X: u8 = 1;\n")
(PKG / "native_src/target/debug/build/serde-0000/out").mkdir(parents=True)
(PKG / "native_src/target/debug/build/serde-0000/out/private.rs").write_text("")
R.record("N4-cli", "package_copy_hash_equals_product", "the copy's native_src digest equals the product's despite the planted target/", {"equal": nb.runtime_hash(PKG / "native_src") == nb.runtime_hash(ROOT)},
         "PASS" if nb.runtime_hash(PKG / "native_src") == nb.runtime_hash(ROOT) else "FAIL")
prog = write(S / "probe.prm", "module probe;\n\ntask main() -> I64 effects [] {\n  return 3 + 4;\n}\n")
COPY_ENV = dict(ENV, PYTHONPATH=str(S / "pkgcopy"))
t0 = time.time()
rc = run([PY, "-m", "primordial", "compile", str(prog), "--output", str(S / "out_copy"), "--no-notices", "--json"], env=COPY_ENV)
R.expect("N4-cli", "compile_with_polluted_resource_root", "compiled", rc, note=f"{round(time.time() - t0, 1)} s; PYTHONPATH is the scratch copy")
remap_keys = list((rc["json"] or {}).get("path_remap", {}).keys()) if isinstance(rc["json"], dict) else []
R.record("N4-cli", "compile_used_the_copy_as_resource_root", "path_remap names the scratch copy's native_src", {"path_remap_sources": [tilde(k) for k in remap_keys]},
         "PASS" if any("pkgcopy/primordial/native_src" in k for k in remap_keys) else "FAIL")
rr = run([str(S / "out_copy")]) if rc["status"] == "compiled" else None
R.record("N4-cli", "binary_from_polluted_root_runs", "value 7", (rr["json"] or {}).get("value") if rr else None, "PASS" if rr and (rr["json"] or {}).get("value") == 7 else "FAIL")
# the same program against the real tree: identical binary (the root path is remapped), identical runtime_sources_sha256
rc2 = cli("compile", str(prog), "--output", str(S / "out_real"), "--no-notices", "--json")
R.expect("N4-cli", "compile_against_product_tree", "compiled", rc2)
if rc["status"] == rc2["status"] == "compiled":
    j1, j2 = rc["json"], rc2["json"]
    R.record("N4-cli", "same_runtime_sources_and_binary", "runtime_sources_sha256 and binary_sha256 equal between the polluted copy and the product tree",
             {"runtime_sources_equal": j1["runtime_sources_sha256"] == j2["runtime_sources_sha256"], "binary_equal": j1["binary_sha256"] == j2["binary_sha256"],
              "on_disk_equal": hashlib.sha256((S / "out_copy").read_bytes()).hexdigest() == hashlib.sha256((S / "out_real").read_bytes()).hexdigest()},
             "PASS" if j1["runtime_sources_sha256"] == j2["runtime_sources_sha256"] and j1["binary_sha256"] == j2["binary_sha256"] else "FAIL")
# and a copy whose src/ holds a `target` directory with a stray .rs: compile still succeeds (file ignored on both sides)
PKG2 = S / "pkgcopy2/primordial"
shutil.copytree(REPO / "language/primordial", PKG2, ignore=shutil.ignore_patterns("target", "__pycache__", "*.orig"))
(PKG2 / "native_src/src/target").mkdir()
(PKG2 / "native_src/src/target/stray.rs").write_text("compile_error!(\"never built\");\n")
rc3 = run([PY, "-m", "primordial", "compile", str(prog), "--output", str(S / "out_copy2"), "--no-notices", "--json"], env=dict(ENV, PYTHONPATH=str(S / "pkgcopy2")))
R.expect("N4-cli", "compile_with_target_dir_inside_src", "compiled", rc3, note="observation: a .rs under src/target/ is neither hashed nor staged; cargo never sees it")
R.record("N4", "product_tree_still_has_no_target_dir", "native_src/target absent after the probe", (ROOT / "target").exists(), "PASS" if not (ROOT / "target").exists() else "FAIL")
print(json.dumps(R.counts()))
