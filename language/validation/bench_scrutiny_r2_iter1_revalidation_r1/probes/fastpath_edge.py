# SPDX-License-Identifier: Apache-2.0
"""bench_scrutiny_r2_iter1_revalidation_r1 (copied from validation/bench_scrutiny_r2_iter1/probes/fastpath_edge.py, unchanged logic; only this docstring line differs): the runtime-value nesting edge behind the codegen limit. `compile` refuses nest127 (rustc
`vec!` recursion limit, D13 widened by the static tables), so the same generated Rust is built by hand in a scratch
Cargo project against the CURRENT tree's native_src with `#![recursion_limit = "1024"]` prepended (the only change),
and the binary is compared with the reference on inputs whose scalars sit at value depth 128/129 after list_get /
list_concat wrap the record. Nothing in the product is modified.
Usage: python3 fastpath_edge.py <results.json>"""
import json, pathlib, shutil, subprocess, sys, hashlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import *
sys.path.insert(0, str(LANG))
from primordial import native_backend
from primordial.general import check_source
from primordial.general_ir import encode
out = sys.argv[1]; records = []; notes = {}
S = pathlib.Path("/private/tmp/bench_scrutiny_r2_iter1/nest127-build"); shutil.rmtree(S, ignore_errors=True); (S / "src").mkdir(parents=True)
staged = pathlib.Path("/private/tmp/primordial-native-readiness/target/program-build")
shutil.copy2(staged / "Cargo.toml", S / "Cargo.toml"); shutil.copy2(staged / "Cargo.lock", S / "Cargo.lock")
shutil.copytree(LANG / "primordial" / "native_src", S / "native_src", ignore=shutil.ignore_patterns("target", "__pycache__"))
notes["native_src_runtime_hash"] = native_backend.runtime_hash(S / "native_src")
for k in (127, 126):
    prm = PROGRAMS / ("nest%d.prm" % k); program = check_source(prm.read_text(), "nest%d" % k)
    ir = json.loads(encode(program)); source = native_backend.Emitter(ir).emit()
    assert source.startswith("#![allow(unused_variables,unused_mut)]"), source[:80]
    patched = '#![recursion_limit = "1024"]\n' + source
    (S / "src" / "main.rs").write_text(patched)
    target = pathlib.Path("/private/tmp/bench_scrutiny_r2_iter1/nest127-target")
    env = dict(ENV); env.pop("PRIMORDIAL_CARGO_TARGET_DIR", None); env["CARGO_TARGET_DIR"] = str(target)
    done = subprocess.run(["cargo", "build", "--release", "--offline", "--locked"], cwd=S, env=env, capture_output=True, text=True, timeout=1800)
    binary = target / "release" / "primordial-program"
    notes["build_nest%d" % k] = {"exit": done.returncode, "stderr_tail": tilde(done.stderr[-600:]), "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest() if done.returncode == 0 else None,
                                "only_change": "prepended #![recursion_limit = \"1024\"]", "generated_source_sha256": hashlib.sha256(source.encode()).hexdigest()}
    print("build", k, done.returncode, done.stderr[-300:].replace("\n", " | "), flush=True)
    if done.returncode != 0: continue
    kept = S / ("nest%d-handbuilt" % k); shutil.copy2(binary, kept)
    def nested_value(depth, leaf): 
        v = leaf
        for _ in range(depth - 1): v = [v]
        return v
    for leaf_name, leaf in (("scalars", [1, 2]), ("empty-innermost", [])):
        val = {"$type": "nest%d::R" % k, "fields": {"xs": nested_value(k, leaf)}}
        f = SCRATCH / "inputs" / ("nest%d-%s.json" % (k, leaf_name)); f.write_text(json.dumps({"r": val}))
        for entry in ("plain", "inner", "main", "cat"):
            rec = compare("edge-nest%d-%s-%s" % (k, leaf_name, entry), prm, kept, ["--input-file", str(f), "--entry", entry],
                          note={"value_depths": "record 0, innermost list %d, scalars %d; +1 inside Outcome (main) / List (cat)" % (k, k + 1)})
            records.append(rec)
            print(rec["id"], "equal" if rec["equal"] else "UNEQUAL", "| REF", rec["reference"]["exit"], (rec["reference"]["normalized"] or "")[:150], "| NAT", rec["native"]["exit"], (rec["native"]["normalized"] or "")[:150], flush=True)
summary = write_results(out, records, {"notes": notes}); print(json.dumps(summary, indent=1, default=str)[:2500])
