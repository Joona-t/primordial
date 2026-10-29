# Follow-up to probe_g.py: the accepted-forms compile re-run after the validator removed the `target/`
# directory its own `cargo check` had created inside native_src (see report.md, G-surface), plus the
# record of that E_NATIVE_RESOURCES observation. Results: results_g2.json.
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from problib import *

R = Results("results_g2.json")
S = SCRATCH / "g"


def val(r):
    j = r["json"] if isinstance(r["json"], dict) else {}
    return j.get("result", j.get("value"))


acc = S / "parse/accepted.prm"
out = S / "parse/acc-native"
if out.exists():
    out.unlink()
rc = cli("compile", str(acc), "--output", str(out), "--no-notices", "--json")
R.expect("G-parse", "accepted_forms_compile_retry", "compiled", rc, note="after removing native_src/target/ (validator's own artefact)")
if rc["status"] == "compiled":
    rn = run([str(out)])
    rr = cli("run", str(acc), "--json")
    R.record("G-parse", "accepted_forms_same_value_both_engines", "1 / 1", (val(rn), val(rr)), "PASS" if val(rn) == val(rr) == 1 else "FAIL")
R.record("G-surface", "stray_target_dir_breaks_compile", "observation: `cargo check` run inside native_src (default target dir) left target/debug/build/*/out/*.rs; "
         "runtime_hash() counts every *.rs under the resource root while the staging copytree ignores 'target', so compile failed "
         "E_NATIVE_RESOURCES 'Native runtime resources could not be staged intact' until the directory was removed",
         {"generated_rs_files_seen": ["target/debug/build/libsqlite3-sys-*/out/bindgen.rs", "target/debug/build/serde-*/out/private.rs", "target/debug/build/serde_core-*/out/private.rs"],
          "gitignored": True, "compile_after_removal": summary(rc)}, "INFO")
print(json.dumps(R.counts()))
