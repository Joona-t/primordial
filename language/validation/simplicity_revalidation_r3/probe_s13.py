# Revalidation round 3, S13: of the integrity checks design/lockfile.md item 2 lists, two are statements about the
# disk that verify_lock makes after the path statements and that a binary (no package root at run time) cannot make:
# a locked module that resolves outside the root through a symlink (E_LOCK_ESCAPE "Locked module … escapes the package
# root", lockfile.py verify_lock) and two entries resolving to one filesystem object (E_LOCK_COLLISION). Neither has a
# corpus row in LockEntryParity/LockModuleStatements, and the records call the absent phantom "the one statement that
# stays about the disk". This probe builds both situations on a copy of the P2 package (locked and compiled while the
# files were ordinary) and asks both engines. Results: results_s13.json; log: logs/probe_s13.log.
import json, os, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from problib import *

R = Results("results_s13.json")
S = SCRATCH / "s13"
if S.exists():
    shutil.rmtree(S)
S.mkdir(parents=True)
MAIN = "module main; import util; task main(x: I64) -> I64 effects[] { return util::twice(x); }"
UTIL = "module util; import data; fn twice(x: I64) -> I64 { return x + x + data::zero(); }"
DATA = "module data; fn zero() -> I64 { return 0; }"


def package(name):
    P = S / name / "pkg"
    write(P / "main.prm", MAIN)
    write(P / "util.prm", UTIL)
    write(P / "data.prm", DATA)
    R.expect("setup", f"{name}_lock_created", "created", cli("lock", "main.prm", "--json", cwd=P))
    R.expect("setup", f"{name}_compiled", "compiled", cli("compile", "main.prm", "--output", "main-native", "--no-notices", "--json", cwd=P))
    return P


def both(P, label, expect_ref, expect_native, note=""):
    args = ["--inputs", '{"x": 21}', "--lock", "primordial.lock", "--json"]
    ref = cli("run", "main.prm", *args, cwd=P)
    nat = run([str(P / "main-native"), *args], cwd=P)
    obs = {"ref": (ref["code"], ref["message"], ref["status"], ref["exit"]), "native": (nat["code"], nat["message"], nat["status"], nat["exit"])}
    ok = (ref["code"] or ref["status"]) == expect_ref[0] and (ref["message"] == expect_ref[1] if expect_ref[1] else True) \
        and (nat["code"] or nat["status"]) == expect_native[0] and "Traceback" not in ref["stderr"]
    R.record("S13", label, {"reference": expect_ref, "native": expect_native}, obs, "PASS" if ok else "FAIL", note=note)
    R.record("S13", f"{label}_engines_agree", "observation: do the engines agree?", obs["ref"][:2] == obs["native"][:2], "INFO")


# control: the untampered lock on ordinary files
P0 = package("control")
both(P0, "control_ordinary_files", ("complete", None), ("complete", None))

# symlink escape: util.prm becomes a symlink to a byte-identical file outside the package root
P1 = package("symlink")
outside = S / "symlink" / "outside-util.prm"
write(outside, UTIL)
(P1 / "util.prm").unlink()
os.symlink(outside, P1 / "util.prm")
both(P1, "symlink_escape", ("E_LOCK_ESCAPE", "Locked module util escapes the package root"), ("complete", None),
     note="lockfile.py verify_lock: real.relative_to(root) fails; the binary has no root and the bytes match its embedded source")

# collision: util.prm and data.prm become one filesystem object (hard link), so two entries resolve to one inode
P2 = package("collision")
(P2 / "util.prm").unlink()
os.link(P2 / "data.prm", P2 / "util.prm")
both(P2, "inode_collision", ("E_LOCK_COLLISION", "Locked modules data and util resolve to one file"), ("E_LOCK_MISMATCH", "Locked module util has changed"),
     note="reference: sorted walk reaches util whose (st_dev, st_ino) is data's, before the hash; binary: util's locked sha256 is the real util's, which the embedded source still is, so the native answer is predicted complete or mismatch? [expectation computed: lock sha of util = real UTIL = embedded util -> binary complete]")
print(json.dumps(R.counts()))
