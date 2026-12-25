# Copied verbatim from simplicity_revalidation_r2/fmtlib.py (round 3, 2026-10-31). The fmt_case/val helpers of probe_n12.py, lifted verbatim so probe_n12b.py can reuse them without re-running
# probe_n12. Callers set fmtlib.R (Results), fmtlib.S (scratch dir) before use.
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from problib import *

R = None
S = None


def val(r):
    j = r["json"] if isinstance(r["json"], dict) else {}
    return j.get("result", j.get("value"))


def fmt_case(section, name, src, canonical, root=None, note="", spaced=None, inputs=None):
    """canonical=True: `fmt --check` must report changed false and `fmt` must return the same bytes.
    canonical=False: `fmt --check` must be E_FORMAT. In both cases the formatted text must be a fixed point
    and check. `spaced`: a second spelling that must be E_FORMAT and must format to exactly `src`.
    `inputs`: JSON inputs; both spellings must `run` to the same value."""
    p = write(S / section / f"{name}.prm", src)
    rootargs = ["--root", root] if root else []
    r = cli("fmt", str(p), "--check", "--json", *rootargs)
    out = cli("fmt", str(p), *rootargs)
    changed = r["json"].get("changed") if isinstance(r["json"], dict) else None
    detail = {"check": summary(r) if r["code"] else f"changed={changed}"}
    ok = True
    if out["exit"] == 0:
        p2 = write(S / section / f"{name}.formatted.prm", out["stdout_full"])
        again = cli("fmt", str(p2), *rootargs)
        detail["fixed_point"] = again["stdout_full"] == out["stdout_full"]
        chk = cli("check", str(p2), "--json", *rootargs)
        detail["formatted_checks"] = summary(chk)
        ok = ok and detail["fixed_point"] and chk["code"] is None
        if canonical:
            detail["fmt_returns_input_bytes"] = out["stdout_full"] == src
            ok = ok and detail["fmt_returns_input_bytes"]
    else:
        ok = False
        detail["fmt_error"] = summary(out)
    if canonical is True:
        ok = ok and changed is False
    elif canonical is False:
        ok = ok and r["code"] == "E_FORMAT"
    if spaced is not None:
        ps = write(S / section / f"{name}.spaced.prm", spaced)
        rs = cli("fmt", str(ps), "--check", "--json", *rootargs)
        outs = cli("fmt", str(ps), *rootargs)
        detail["spaced_check"] = summary(rs) if rs["code"] else f"changed={rs['json'].get('changed') if rs['json'] else None}"
        detail["spaced_formats_to_canonical"] = outs["stdout_full"] == src
        ok = ok and rs["code"] == "E_FORMAT" and detail["spaced_formats_to_canonical"]
        if inputs is not None:
            a = cli("run", str(p), "--inputs", json.dumps(inputs), "--json", *rootargs)
            b = cli("run", str(ps), "--inputs", json.dumps(inputs), "--json", *rootargs)
            detail["values"] = (val(a), val(b))
            ok = ok and a["code"] is None and val(a) == val(b)
    elif inputs is not None:
        a = cli("run", str(p), "--inputs", json.dumps(inputs), "--json", *rootargs)
        detail["value"] = val(a)
        ok = ok and a["code"] is None
    verdict = "INFO" if canonical is None else ("PASS" if ok else "FAIL")
    R.record(section, name, ("canonical: changed false, fixed point, checks" if canonical else "not canonical: E_FORMAT; formatted text is a fixed point and checks")
             + ("; spaced twin E_FORMAT and formats to the canonical bytes" if spaced is not None else ""),
             detail, verdict, note=note, formatted=out["stdout_full"][:1500], result=r)
    return out["stdout_full"]


