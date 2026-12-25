# SPDX-License-Identifier: Apache-2.0
"""bench_scrutiny_r2_iter1_revalidation_r3 (copied from validation/bench_scrutiny_r2_iter1_revalidation_r2/probes/identity_check.py, unchanged logic; only this docstring line and, in common.py, the scratch path differ): compare the published benchmarks/report.json pins against what the CURRENT tree builds.

Usage: python3 -I identity_check.py <published report.json> <compile log (JSON receipts of my fresh-target compile)> <my bin dir> <my baseline target dir> <baseline src dir> <out json>
Every comparison is recorded; nothing is dropped on mismatch.
"""
import hashlib, json, pathlib, re, sys
pub = json.load(open(sys.argv[1])); log = open(sys.argv[2]).read(); bins = pathlib.Path(sys.argv[3]); bt = pathlib.Path(sys.argv[4]); bsrc = pathlib.Path(sys.argv[5]); out = sys.argv[6]
HOME = str(pathlib.Path.home())
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
receipts = {}
for m in re.finditer(r"\{.*\}", log):
    try: d = json.loads(m.group(0))
    except ValueError: continue
    receipts[pathlib.Path(d["output"]).name] = d
checks = []
def check(name, pinned, now):
    checks.append({"check": name, "pinned": pinned, "now": now, "equal": pinned == now})
prim = pub["candidates"]["primordial"]
for fam in ("ints", "lists", "text", "durable"):
    w = prim["workloads"][fam]; r = receipts[fam]
    check(f"{fam}: binary_sha256 (fresh compile, my target)", w["binary_sha256"], r["binary_sha256"])
    check(f"{fam}: binary on disk hashes to the compile receipt", r["binary_sha256"], sha(bins / fam))
    for k in ("ir_sha256", "closure_hash", "generated_source_sha256"):
        check(f"{fam}: {k}", w[k], r[k])
    check(f"{fam}: runtime_sources_sha256", prim["runtime_sources_sha256"], r["runtime_sources_sha256"])
    check(f"{fam}: toolchain", prim["toolchain"], r["toolchain"])
rust = pub["candidates"]["rust"]
for name, b in rust["binaries"].items():
    check(f"baseline {name}: binary_sha256 (fresh target)", b["sha256"], sha(bt / "release" / name))
for rel, h in rust["source_sha256"].items():
    check(f"baseline source {rel}", h, sha(bsrc / rel))
check("baseline Cargo.lock", rust["cargo_lock_sha256"], sha(bsrc / "Cargo.lock"))
check("baseline Cargo.toml", rust["cargo_toml_sha256"], sha(bsrc / "Cargo.toml"))
summary = {"checks": len(checks), "equal": sum(c["equal"] for c in checks), "unequal": [c["check"] for c in checks if not c["equal"]],
           "gate": pub["gate"]["status"], "compute_geomean": pub["aggregates"]["compute_geomean_cpu_ratio"], "started": pub["started"], "finished": pub["finished"]}
json.dump({"summary": summary, "checks": checks}, open(out, "w"), indent=1, default=str)
print(json.dumps(summary, indent=1).replace(HOME, "~"))
