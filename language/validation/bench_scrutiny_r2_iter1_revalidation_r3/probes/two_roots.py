# SPDX-License-Identifier: Apache-2.0
"""bench_scrutiny_r2_iter1_revalidation_r3 (copied from validation/bench_scrutiny_r2_iter1_revalidation_r2/probes/two_roots.py, unchanged logic; only this docstring line and, in common.py, the scratch path differ): two clean copies of language/ compile the four protocol workloads into their own
fresh Cargo targets and build the wheel/sdist; every hash is recorded (nothing dropped on mismatch).

Usage: python3 two_roots.py <repo root> <scratch dir> <out json> [python for package]
"""
import hashlib, json, os, pathlib, shutil, subprocess, sys, time
repo = pathlib.Path(sys.argv[1]); scratch = pathlib.Path(sys.argv[2]); out = sys.argv[3]
pkg_python = sys.argv[4] if len(sys.argv) > 4 else sys.executable
HOME = str(pathlib.Path.home())
tilde = lambda s: s.replace(HOME, "~")
LANG = repo / "language"
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", "target", "*.sqlite", "*.sqlite-journal", "out",
                                "validation", "reports", "live-trials", ".venv", "dist", "build")
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
result = {"roots": {}, "started": time.strftime("%Y-%m-%dT%H:%M:%S")}
for name, extra_env in (("root-a", {"RUSTFLAGS": "--cap-lints=warn", "CARGO_INCREMENTAL": "1"}), ("root-b", {})):
    root = scratch / "roots" / name
    if root.exists(): shutil.rmtree(root)
    (root).mkdir(parents=True)
    shutil.copytree(LANG, root / "language", ignore=IGNORE)
    target = scratch / "root-targets" / name
    if target.exists(): shutil.rmtree(target)
    target.mkdir(parents=True)
    env = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "PYTHONHOME"}}
    env.update(extra_env); env["PRIMORDIAL_CARGO_TARGET_DIR"] = str(target); env["PYTHONPATH"] = str(root / "language")
    entry = {"copied_from": tilde(str(LANG)), "target": tilde(str(target)), "extra_env": extra_env, "workloads": {}, "package": {}}
    bins = scratch / "bins" / name; bins.mkdir(parents=True, exist_ok=True)
    for fam in ("ints", "lists", "text", "durable"):
        cmd = [sys.executable, "-m", "primordial", "compile", "benchmarks/workloads/%s.prm" % fam, "--json", "--output", str(bins / fam)]
        t0 = time.time()
        done = subprocess.run(cmd, cwd=root / "language", env=env, capture_output=True, text=True, timeout=1800)
        try: receipt = json.loads(done.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError): receipt = {"status": "error", "stdout": done.stdout[-1500:], "stderr": done.stderr[-1500:]}
        receipt = json.loads(tilde(json.dumps(receipt)))
        receipt["_elapsed_s"] = round(time.time() - t0, 1); receipt["_exit"] = done.returncode
        receipt["_binary_on_disk_sha256"] = sha(bins / fam) if (bins / fam).exists() else None
        entry["workloads"][fam] = receipt
        print(name, fam, receipt.get("status"), receipt.get("binary_sha256"), receipt["_elapsed_s"], "s", flush=True)
    # wheel and sdist (cwd = root, --source language, as tests/test_reproducibility.py does)
    cmd = [pkg_python, "-m", "primordial", "package", "--source", "language", "--output", "dist", "--json"]
    done = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, timeout=1800)
    try: receipt = json.loads(done.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError): receipt = {"status": "error", "stdout": done.stdout[-1500:], "stderr": done.stderr[-1500:]}
    receipt = json.loads(tilde(json.dumps(receipt)))
    receipt["_exit"] = done.returncode
    receipt["_on_disk"] = {p.name: sha(p) for p in sorted((root / "dist").glob("*")) if p.is_file()} if (root / "dist").exists() else {}
    entry["package"] = receipt
    print(name, "package", receipt.get("status"), {k: v.get("sha256") if isinstance(v, dict) else v for k, v in receipt.get("artifacts", {}).items()}, flush=True)
    result["roots"][name] = entry
result["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S")
# agreement
agree = {}
for fam in ("ints", "lists", "text", "durable"):
    hs = {n: result["roots"][n]["workloads"][fam].get("binary_sha256") for n in result["roots"]}
    agree[fam] = {"hashes": hs, "agree": len(set(hs.values())) == 1 and None not in hs.values()}
pk = {}
for n in result["roots"]:
    for art, info in result["roots"][n]["package"].get("artifacts", {}).items():
        pk.setdefault(art, {})[n] = info.get("sha256") if isinstance(info, dict) else info
agree["package"] = {a: {"hashes": h, "agree": len(set(h.values())) == 1 and len(h) == 2} for a, h in pk.items()}
result["agreement"] = agree
json.dump(result, open(out, "w"), indent=1, sort_keys=True)
print(json.dumps(agree, indent=1))
