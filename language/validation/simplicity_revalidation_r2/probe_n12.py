# Revalidation round 2, formatter: re-run of the r1 probes that failed (N1 unary operator before `(`,
# N2 nested list literals) with the validator's own fixtures, plus a fresh adversarial pass one step past
# the repaired rule (brackets after unary operators, after other brackets, after keywords, inside records,
# with comments). Every canonical form must be a fixed point of `fmt`, must check, and its spaced twin
# must be E_FORMAT and format to the same bytes; both spellings must evaluate to the same value.
# Results: results_n12.json; log: logs/probe_n12.log.
import json, re, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from problib import *

R = Results("results_n12.json")
S = SCRATCH / "n12"
if S.exists():
    shutil.rmtree(S)
S.mkdir(parents=True)
H = "module probe;\n\n"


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


# ---------------------------------------------------------------- N1/N2: the r1 failures, re-run with the same inputs
fmt_case("N1", "unary_minus_paren", H + "task main(x: I64) -> I64 effects [] {\n  return -(x + 1);\n}\n", True,
         spaced=H + "task main(x: I64) -> I64 effects [] {\n  return - (x + 1);\n}\n", inputs={"x": 4}, note="r1 rendered `- (x + 1)`")
fmt_case("N1", "unary_not_paren", H + "task main(b: Bool) -> Bool effects [] {\n  return !(b && true);\n}\n", True,
         spaced=H + "task main(b: Bool) -> Bool effects [] {\n  return ! (b && true);\n}\n", inputs={"b": True}, note="r1 rendered `! (b && true)`")
fmt_case("N2", "nested_list_literal", H + "task main() -> I64 effects [] {\n  let xs: List<List<I64>> = [[1], [2, 3]];\n  return list_len<I64>(xs[1]);\n}\n", True,
         spaced=H + "task main() -> I64 effects [] {\n  let xs: List<List<I64>> = [ [1], [2, 3]];\n  return list_len<I64>(xs[1]);\n}\n", inputs={}, note="r1 rendered `[ [1], [2, 3]]`")
fmt_case("N2", "triple_nested_list_literal", H + "task main() -> I64 effects [] {\n  let xs: List<List<List<I64>>> = [[[1]]];\n  return list_len<List<I64>>(xs[0]);\n}\n", True,
         spaced=H + "task main() -> I64 effects [] {\n  let xs: List<List<List<I64>>> = [ [ [1]]];\n  return list_len<List<I64>>(xs[0]);\n}\n", inputs={}, note="r1 rendered `[ [ [1]]]`")
fmt_case("N1", "receipt_siblings", H + "task main(x: I64) -> I64 effects [] {\n  let ys: List<I64> = list_concat<I64>([1], [x]);\n  return ((x)) + ys[0] + -list_len<I64>([1]);\n}\n", True,
         spaced=H + "task main(x: I64) -> I64 effects [] {\n  let ys: List<I64> = list_concat<I64>( [1], [x]);\n  return ( (x)) + ys[0] + -list_len<I64>( [1]);\n}\n", inputs={"x": 4},
         note="the receipt's own sibling cases `f([1])`, `((x))`")

# ---------------------------------------------------------------- fresh: one step past the repaired rule
F = "fresh-fmt"
fmt_case(F, "double_unary_paren", H + "task main(x: I64) -> I64 effects [] {\n  return -(-(x));\n}\n", True,
         spaced=H + "task main(x: I64) -> I64 effects [] {\n  return - ( - (x));\n}\n", inputs={"x": 4})
fmt_case(F, "double_not_paren", H + "task main(b: Bool) -> Bool effects [] {\n  return !(!(b));\n}\n", True,
         spaced=H + "task main(b: Bool) -> Bool effects [] {\n  return ! ( ! (b));\n}\n", inputs={"b": False})
fmt_case(F, "unary_before_list_literal_index", H + "task main() -> I64 effects [] {\n  return -[1, 2][0];\n}\n", True,
         spaced=H + "task main() -> I64 effects [] {\n  return - [1, 2][0];\n}\n", inputs={}, note="unary before `[`")
fmt_case(F, "list_of_parens_and_negatives", H + "task main() -> I64 effects [] {\n  let xs: List<I64> = [(1), (2), -1, -2];\n  return xs[0] + xs[3];\n}\n", True,
         spaced=H + "task main() -> I64 effects [] {\n  let xs: List<I64> = [ (1), (2), -1, -2];\n  return xs[0] + xs[3];\n}\n", inputs={})
fmt_case(F, "nested_empty_lists", H + "task main() -> I64 effects [] {\n  let xs: List<List<I64>> = [[], []];\n  return list_len<List<I64>>(xs);\n}\n", True,
         spaced=H + "task main() -> I64 effects [] {\n  let xs: List<List<I64>> = [ [], [] ];\n  return list_len<List<I64>>(xs);\n}\n", inputs={})
fmt_case(F, "list_of_call_index_and_literal_index", H + "fn f(x: I64) -> I64 {\n  return x;\n}\n\ntask main(ys: List<I64>) -> I64 effects [] {\n  let xs: List<I64> = [f(1), ys[0], [3][0]];\n  return xs[2];\n}\n", True,
         spaced=H + "fn f(x: I64) -> I64 {\n  return x;\n}\n\ntask main(ys: List<I64>) -> I64 effects [] {\n  let xs: List<I64> = [ f(1), ys[0], [ 3][0] ];\n  return xs[2];\n}\n", inputs={"ys": [7]})
fmt_case(F, "call_with_paren_and_unary_args", H + "fn f(x: I64, b: Bool) -> I64 {\n  return x;\n}\n\ntask main(x: I64, b: Bool) -> I64 effects [] {\n  return f((x), !(b)) + f(-(x), b);\n}\n", True,
         spaced=H + "fn f(x: I64, b: Bool) -> I64 {\n  return x;\n}\n\ntask main(x: I64, b: Bool) -> I64 effects [] {\n  return f( (x), ! (b)) + f( - (x), b);\n}\n", inputs={"x": 3, "b": True})
fmt_case(F, "index_with_paren_unary_and_list", H + "task main(xs: List<I64>) -> I64 effects [] {\n  return xs[(0)] + xs[-(0)] + xs[[0][0]];\n}\n", True,
         spaced=H + "task main(xs: List<I64>) -> I64 effects [] {\n  return xs[ (0)] + xs[ - (0)] + xs[ [0][0]];\n}\n", inputs={"xs": [5]})
fmt_case(F, "nested_generic_call_with_nested_list", H + "task main() -> I64 effects [] {\n  return list_len<List<I64>>([[1], [2]]);\n}\n", True,
         spaced=H + "task main() -> I64 effects [] {\n  return list_len<List<I64>>( [ [1], [2]]);\n}\n", inputs={})
fmt_case(F, "record_literal_in_list_and_list_in_record", H + "record P { a: List<List<I64>> }\n\ntask main() -> I64 effects [] {\n  let ps: List<P> = [P { a: [[1]] }, P { a: [] }];\n  return list_len<P>(ps);\n}\n", True,
         spaced=H + "record P { a: List<List<I64>> }\n\ntask main() -> I64 effects [] {\n  let ps: List<P> = [ P { a: [ [1]] }, P { a: [] } ];\n  return list_len<P>(ps);\n}\n", inputs={})
fmt_case(F, "paren_after_keywords", H + "task main(x: I64, b: Bool) -> I64 effects [] {\n  let y: I64 = (x);\n  return if (b) {\n    return (y);\n  } else {\n    return match (y) {\n      0 => 0,\n      _ => (y)\n    };\n  };\n}\n", True,
         spaced=H + "task main(x: I64, b: Bool) -> I64 effects [] {\n  let y: I64 = (x);\n  return if(b) {\n    return(y);\n  } else {\n    return match(y) {\n      0 => 0,\n      _ =>(y)\n    };\n  };\n}\n", inputs={"x": 2, "b": False},
         note="`(` after `if`, `return`, `match`, `=>` is spaced: a keyword is not a callable")
fmt_case(F, "unary_after_binary_and_arrow", H + "task main(x: I64, y: I64) -> I64 effects [] {\n  return match x {\n    0 => -(y),\n    _ => x - -(y) * -(y)\n  };\n}\n", True,
         spaced=H + "task main(x: I64, y: I64) -> I64 effects [] {\n  return match x {\n    0 => - (y),\n    _ => x - - (y) * - (y)\n  };\n}\n", inputs={"x": 1, "y": 2})
fmt_case(F, "generic_call_double_paren", H + "fn id<T>(v: T) -> T {\n  return v;\n}\n\ntask main() -> I64 effects [] {\n  return id<I64>((1)) + id<List<I64>>([(2)])[0];\n}\n", True,
         spaced=H + "fn id<T>(v: T) -> T {\n  return v;\n}\n\ntask main() -> I64 effects [] {\n  return id<I64>( (1)) + id<List<I64>>( [ (2)])[0];\n}\n", inputs={})
fmt_case(F, "comparison_with_paren_operand", H + "task main(a: I64, b: I64) -> Bool effects [] {\n  return a < (b) && (a) > -(b);\n}\n", True,
         spaced=H + "task main(a: I64, b: I64) -> Bool effects [] {\n  return a <(b) && (a)> - (b);\n}\n", inputs={"a": 1, "b": 2}, note="`<`/`>` are comparisons here, so the paren is spaced from them")
# observations (canonical=None): forms whose canonical layout SPEC-v1 does not describe
fmt_case(F, "double_minus_paren_observation", H + "task main(x: I64) -> I64 effects [] {\n  return --(x);\n}\n", None, inputs={"x": 4}, note="two unary minuses then `(`: what is canonical?")
fmt_case(F, "comment_inside_nested_list_observation", H + "task main() -> I64 effects [] {\n  let xs: List<List<I64>> = [[1], # one\n  [2]];\n  return list_len<List<I64>>(xs);\n}\n", None, inputs={}, note="comment between nested list elements")
fmt_case(F, "comment_after_unary_observation", H + "task main(x: I64) -> I64 effects [] {\n  return - # why\n  (x);\n}\n", None, inputs={"x": 1}, note="comment between a unary operator and its parenthesised operand")

# ---------------------------------------------------------------- regression: the eight documents/sources r1 verified are still canonical
README = (REPO / "language/README.md").read_text(encoding="utf-8")
SPEC = (REPO / "language/SPEC-v1.md").read_text(encoding="utf-8")
notes_src = re.findall(r"```[a-z]*\n(module notes;.*?)```", README, re.S)[0]
spec_src = re.findall(r"```[a-z]*\n(module example;.*?)```", SPEC, re.S)[0]
D = S / "docs"
write(D / "notes.prm", notes_src)
write(D / "example.prm", spec_src)
write(D / "utilities.prm", "module utilities;\n\nfn one() -> I64 {\n  return 1;\n}\n")
for name, path, root in [("readme_notes", D / "notes.prm", None), ("spec_example", D / "example.prm", str(D)),
                         ("collections", REPO / "language/examples/general/collections.prm", None), ("remembrance_v01", REPO / "language/examples/remembrance.prm", None),
                         *[(f"apps_{p.stem}", p, str(REPO / "language/apps")) for p in sorted((REPO / "language/apps").glob("*.prm"))]]:
    r = cli("fmt", str(path), "--check", "--json", *(["--root", root] if root else []))
    changed = r["json"].get("changed") if isinstance(r["json"], dict) else None
    R.record("regress", f"{name}_still_canonical", "changed false", summary(r) if r["code"] else f"changed={changed}", "PASS" if changed is False else "FAIL")
for p in sorted((REPO / "language/benchmarks/workloads").glob("*.prm")):
    r = cli("fmt", str(p), "--check", "--json")
    R.record("regress", f"workload_{p.stem}_fmt_check", "observation (r1 S12: workloads are not canonical; goldens depend on their bytes)", summary(r), "INFO")
print(json.dumps(R.counts()))
