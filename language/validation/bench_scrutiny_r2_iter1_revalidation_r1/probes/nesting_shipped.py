# SPDX-License-Identifier: Apache-2.0
"""bench_scrutiny_r2_iter1_revalidation_r1: P1/P2 through the SHIPPED `compile` path (no hand build). For record
fields of type nesting 126/127/128 with I64, Text and Bool leaves (the three scalar branches of the native fast
path), compile natively, then run plain/inner/main/cat with scalars at the innermost list and with an empty innermost
list; compare reference and binary JSON byte-for-byte after the documented `diagnostic.source` normalization.
Expected (computed from the reference rule `depth > 128` with elements at depth+1): nest126 all complete; nest127
plain/inner complete, main/cat E_VALUE_LIMIT with scalars (complete with empty innermost); nest128 scalars refused
at input everywhere, empty innermost plain/inner complete, main/cat E_VALUE_LIMIT. nest129 is E_LIMIT at check.
Usage: python3 nesting_shipped.py <results.json>"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import *
out = sys.argv[1]; records = []; notes = {}
def nested_type(k, leaf): return "List<" * k + leaf + ">" * k
def nested_value(k, leaf):
    v = leaf
    for _ in range(k - 1): v = [v]
    return v
LEAVES = {"I64": [1, 2], "Text": ["a", "é\U0001f600"], "Bool": [True, False]}
EXPECT = {126: {"scalars": {"plain": "complete", "inner": "complete", "main": "complete", "cat": "complete"}, "empty": {"plain": "complete", "inner": "complete", "main": "complete", "cat": "complete"}},
          127: {"scalars": {"plain": "complete", "inner": "complete", "main": "E_VALUE_LIMIT", "cat": "E_VALUE_LIMIT"}, "empty": {"plain": "complete", "inner": "complete", "main": "complete", "cat": "complete"}},
          128: {"scalars": {"plain": "E_VALUE_LIMIT", "inner": "E_VALUE_LIMIT", "main": "E_VALUE_LIMIT", "cat": "E_VALUE_LIMIT"}, "empty": {"plain": "complete", "inner": "complete", "main": "E_VALUE_LIMIT", "cat": "E_VALUE_LIMIT"}}}
expected_ok = 0; expected_total = 0
for leaf_ty, leaf in LEAVES.items():
    for k in (126, 127, 128, 129):
        name = "ns%d%s" % (k, leaf_ty.lower())
        src = ("module %s;\nrecord R { xs: %s }\n" % (name, nested_type(k, leaf_ty)) +
               "task main(r: R) -> Outcome<R> effects [] { return list_get<R>([r], 0); }\n" +
               "task cat(r: R) -> List<R> effects [] { return list_concat<R>([r], [r]); }\n" +
               "task plain(r: R) -> R effects [] { return r; }\n" +
               "task inner(r: R) -> I64 effects [] { return list_len<%s>(r.xs); }\n" % nested_type(k - 1, leaf_ty))
        prm = PROGRAMS / (name + ".prm"); prm.write_text(src)
        rc, chk, err = check(prm)
        notes[name + "_check"] = {"exit": rc, "status": (chk or {}).get("status"), "code": ((chk or {}).get("diagnostic") or {}).get("code"), "message": ((chk or {}).get("diagnostic") or {}).get("message")}
        print(name, "check", notes[name + "_check"], flush=True)
        if rc != 0: continue
        b, receipt, crc = compile_native(prm, name)
        notes[name + "_compile"] = {"status": (receipt or {}).get("status"), "code": ((receipt or {}).get("diagnostic") or {}).get("code"), "exit": crc, "binary_sha256": (receipt or {}).get("binary_sha256"), "seconds": None}
        print(name, "compile", notes[name + "_compile"], flush=True)
        if (receipt or {}).get("status") != "compiled": continue
        for shape, lf in (("scalars", leaf), ("empty", [])):
            val = {"$type": "%s::R" % name, "fields": {"xs": nested_value(k, lf)}}
            f = SCRATCH / "inputs" / ("%s-%s.json" % (name, shape)); f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps({"r": val}, ensure_ascii=False))
            for entry in ("plain", "inner", "main", "cat"):
                rec = compare("%s-%s-%s" % (name, shape, entry), prm, b, ["--input-file", str(f), "--entry", entry])
                exp = EXPECT[k][shape][entry]; got = json.loads(rec["reference"]["normalized"]) if rec["reference"]["normalized"] else {}
                got_s = got.get("status") if got.get("status") != "error" else (got.get("diagnostic") or {}).get("code")
                rec["expected_reference"] = exp; rec["reference_matches_expected"] = (got_s == exp); expected_total += 1; expected_ok += rec["reference_matches_expected"]
                records.append(rec)
                print("  ", rec["id"], "equal" if rec["equal"] else "UNEQUAL", "expected", exp, "ref", got_s, "| NAT", rec["native"]["exit"], (rec["native"]["normalized"] or "")[:120], flush=True)
notes["reference_matches_my_expectation"] = "%d/%d" % (expected_ok, expected_total)
summary = write_results(out, records, {"notes": notes}); print(json.dumps(summary, indent=1, default=str)[:3000])
