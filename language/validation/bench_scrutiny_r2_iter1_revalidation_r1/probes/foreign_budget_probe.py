# SPDX-License-Identifier: Apache-2.0
"""bench_scrutiny_r2_iter1_revalidation_r1: the foreign-call path of the O1 repair, which the receipt says was
"aligned by reading both sources, not exercised". A one-entry python-transport registry (an echo script, as in
tests/test_native_transport_integration.py) lets both engines reach the foreign intent reservation with
`--max-calls 0` (expected on both: E_BUDGET "Durable external-call budget exhausted") and the foreign output
admission with `--max-output-bytes 1` (reference general_runtime.py:312 says "Durable output budget exhausted",
native durable.rs:596 says "Durable run output budget exhausted": a divergence predicted from the sources, to confirm
or refute here). A `--max-calls 1` control must complete identically. Fresh store per case, one verified lock.
Usage: python3 foreign_budget_probe.py <results.json>"""
import json, pathlib, sys, shutil
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import *
out = sys.argv[1]; records = []; notes = {}
root = SCRATCH / "foreign"; shutil.rmtree(root, ignore_errors=True); root.mkdir(parents=True)
script = root / "external.py"
script.write_text('import sys,json\nr=json.load(sys.stdin)\nprint(json.dumps({"value":r["arguments"][0]}))\n')
registry = root / "registry.json"
registry.write_text(json.dumps({"abi": "primordial-foreign-1", "registry": "primordial-registry-2", "entries": [
    dict(name="foreign_echo", params=["Text"], result="Text", revision="probe-1", transport="python", argv=[PY, str(script)])]}))
caps = root / "caps.json"; caps.write_text(json.dumps({"grants": {"foreign.call": ["foreign_echo"]}}))
prm = root / "foreign.prm"
prm.write_text('module fprobe; task main(input: Text) -> Text effects [foreign.call] { let value=foreign_echo(input); return value; }\n')
binary = root / "foreign.bin"
done = cli("compile", str(prm), "--root", str(root), "--output", str(binary), "--json", "--foreign-registry", str(registry), "--no-notices", timeout=1800)
notes["compile"] = last_json(done.stdout); print("compile", json.dumps(notes["compile"])[:200], flush=True)
done = cli("lock", str(prm), "--root", str(root), "--json", "--foreign-registry", str(registry))
notes["lock"] = last_json(done.stdout); lock = root / "primordial.lock"; print("lock", notes["lock"], flush=True)
def args(store, extra):
    return ["--store", str(store), "--run-id", "r1", "--inputs", json.dumps({"input": "abcé"}), "--capabilities", str(caps), "--foreign-registry", str(registry), "--lock", str(lock), *extra]
for cid, extra, expect in (("control-max-calls-1", ["--max-calls", "1"], "complete 'abcé' on both"),
                           ("max-calls-0", ["--max-calls", "0"], "E_BUDGET 'Durable external-call budget exhausted' on both (repair's foreign text)"),
                           ("max-output-bytes-1", ["--max-calls", "1", "--max-output-bytes", "1"], "E_BUDGET; reference text 'Durable output budget exhausted' vs native 'Durable run output budget exhausted' predicted from sources")):
    sr = root / (cid + "-ref.sqlite"); sn = root / (cid + "-nat.sqlite")
    ref = cli("run", str(prm), "--root", str(root), "--json", *args(sr, extra)); nat = run_native(binary, args(sn, extra))
    rn, rs = normalize(ref.stdout); nn, ns = normalize(nat["stdout"])
    rec = {"id": "foreign-" + cid, "expect": expect, "reference": {"exit": ref.returncode, "normalized": rn, "stderr": tilde(ref.stderr[-400:])}, "native": {"exit": nat["exit"], "normalized": nn, "stderr": nat["stderr"]},
           "equal": rn is not None and rn == nn and ref.returncode == nat["exit"], "stores_exist": {"ref": sr.exists(), "nat": sn.exists()}}
    records.append(rec); print(rec["id"], "equal" if rec["equal"] else "UNEQUAL", "| REF", ref.returncode, (rn or ref.stderr[-200:])[:220], "| NAT", nat["exit"], (nn or nat["stderr"])[:220], flush=True)
summary = write_results(out, records, {"notes": notes}); print(json.dumps(summary, indent=1, default=str)[:1500])
