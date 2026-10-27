"""Compare the 50 product files recorded in the earlier audits' snapshot.json against the current tree."""
import hashlib, json, sys, pathlib
root = pathlib.Path("~/Documents/primordial").expanduser()
out = {}
for lane in ("native_scrutiny", "native_surface"):
    snap = json.loads((root / "language/validation" / lane / "snapshot.json").read_text())
    files = snap if isinstance(snap, dict) and all(isinstance(v, str) for v in snap.values()) else snap.get("files", snap)
    res = {}
    for rel, old in files.items():
        p = root / rel
        if not p.exists():
            res[rel] = {"status": "missing", "recorded": old}
            continue
        new = hashlib.sha256(p.read_bytes()).hexdigest()
        res[rel] = {"status": "unchanged" if new == old else "CHANGED", "recorded": old, "current": new}
    out[lane] = {"count": len(res), "changed": sorted(k for k, v in res.items() if v["status"] != "unchanged"), "files": res}
json.dump(out, open(root / "language/validation/native_continuation_r1/snapshot-compare.json", "w"), indent=2)
for lane, v in out.items():
    print(lane, "files:", v["count"], "changed:", len(v["changed"]))
    for k in v["changed"]:
        print("  ", v["files"][k]["status"], k)
