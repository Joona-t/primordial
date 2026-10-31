# Revalidation round 3, formatter P1 (trailing space before a comment that follows a comma inside a bracket).
# The r2 source (validation/simplicity_revalidation_r2/probe_n12b.py, results_n12b.json row
# comment_inside_nested_list_observation) plus fresh comment placements inside brackets, calls, index brackets,
# match arms, records, unions, parameter lists and after unary and binary operators. For every source:
# `fmt` succeeds; no line of the rendering ends with whitespace; the rendering is a fixed point of `fmt` and
# `fmt --check` on it reports changed false; the rendering checks; source and rendering `run` to the same value.
# Then the 20 r2 bracket forms (5 N1/N2 re-runs + 15 fresh forms, copied from probe_n12.py / probe_n12b.py with the
# validator's own expectations) and the eight documented sources (changed: false). Results: results_p1.json; log: logs/probe_p1.log.
import json, re, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from problib import *
import fmtlib as base

R = base.R = Results("results_p1.json")
S = base.S = SCRATCH / "p1"
if S.exists():
    shutil.rmtree(S)
S.mkdir(parents=True)
H = "module probe;\n\n"
val = base.val


def comment_case(name, src, inputs, note=""):
    section = "P1-comments"
    p = write(S / section / f"{name}.prm", src)
    out = cli("fmt", str(p))
    detail = {"fmt_exit": out["exit"]}
    if out["exit"] != 0:
        detail["fmt_error"] = summary(out)
        detail["stderr"] = out["stderr"][-300:]
        return R.record(section, name, "fmt succeeds; no trailing whitespace; fixed point; changed false on the rendering; checks; same value", detail, "FAIL", note=note, result=out)
    text = out["stdout_full"]
    p2 = write(S / section / f"{name}.formatted.prm", text)
    trailing = [i + 1 for i, line in enumerate(text.split("\n")) if line != line.rstrip()]
    detail["lines_with_trailing_whitespace"] = trailing
    again = cli("fmt", str(p2))
    detail["fixed_point"] = again["stdout_full"] == text
    chk2 = cli("fmt", str(p2), "--check", "--json")
    detail["rendering_fmt_check"] = summary(chk2) if chk2["code"] else f"changed={chk2['json'].get('changed') if chk2['json'] else None}"
    src_check = cli("fmt", str(p), "--check", "--json")
    detail["source_fmt_check"] = summary(src_check) if src_check["code"] else f"changed={src_check['json'].get('changed') if src_check['json'] else None}"
    chk = cli("check", str(p2), "--json")
    detail["rendering_checks"] = summary(chk)
    a = cli("run", str(p), "--inputs", json.dumps(inputs), "--json")
    b = cli("run", str(p2), "--inputs", json.dumps(inputs), "--json")
    detail["values"] = (val(a), val(b))
    detail["run_codes"] = (a["code"], b["code"])
    ok = (not trailing and detail["fixed_point"] and chk2["json"] is not None and chk2["json"].get("changed") is False
          and chk["code"] is None and a["code"] is None and b["code"] is None and val(a) == val(b))
    return R.record(section, name, "fmt succeeds; no trailing whitespace; fixed point; changed false on the rendering; checks; same value", detail,
                    "PASS" if ok else "FAIL", note=note, formatted=text[:1500], result=out)


# ---------------------------------------------------------------- the r2 source (P1 as found)
comment_case("r2_comment_after_comma_in_nested_list", H + "task main() -> I64 effects [] {\n  let xs: List<List<I64>> = [[1], # one\n  [2]];\n  return list_len<List<I64>>(xs);\n}\n", {},
             note="the r2 P1 source (results_n12b.json): rendered `[[1], ` with a trailing space before the repair")
# ---------------------------------------------------------------- fresh placements
FN = "fn f(a: I64, b: I64) -> I64 {\n  return a + b;\n}\n\n"
comment_case("call_after_comma", H + FN + "task main() -> I64 effects [] {\n  return f(1, # two\n  2);\n}\n", {})
comment_case("call_after_open_paren", H + FN + "task main() -> I64 effects [] {\n  return f( # args\n  1, 2);\n}\n", {})
comment_case("call_before_close_paren", H + FN + "task main() -> I64 effects [] {\n  return f(1, 2 # end\n  );\n}\n", {})
comment_case("list_after_open_bracket", H + "task main() -> I64 effects [] {\n  let xs: List<I64> = [ # first\n  1, 2];\n  return xs[0];\n}\n", {})
comment_case("list_before_close_bracket", H + "task main() -> I64 effects [] {\n  let xs: List<I64> = [1, 2 # last\n  ];\n  return xs[1];\n}\n", {})
comment_case("list_after_every_comma", H + "task main() -> I64 effects [] {\n  let xs: List<I64> = [1, # a\n  2, # b\n  3];\n  return xs[2];\n}\n", {})
comment_case("index_after_open_bracket", H + "task main(xs: List<I64>) -> I64 effects [] {\n  return xs[ # idx\n  0];\n}\n", {"xs": [7]})
comment_case("nested_call_in_list_after_comma", H + FN + "task main() -> I64 effects [] {\n  let xs: List<I64> = [f(1, # in\n  2), 3];\n  return xs[0];\n}\n", {})
comment_case("generic_call_after_open_paren", H + "task main(xs: List<I64>) -> I64 effects [] {\n  return list_len<I64>( # len\n  xs);\n}\n", {"xs": [1, 2]})
comment_case("match_arm_after_arrow", H + "task main(xs: List<I64>) -> I64 effects [] {\n  return match xs {\n    [] => # empty\n    0,\n    [h, ..t] => h\n  };\n}\n", {"xs": [4]})
comment_case("match_arm_after_comma", H + "task main(xs: List<I64>) -> I64 effects [] {\n  return match xs {\n    [] => 0, # done\n    [h, ..t] => h\n  };\n}\n", {"xs": []})
comment_case("match_pattern_after_comma", H + "task main(xs: List<I64>) -> I64 effects [] {\n  return match xs {\n    [] => 0,\n    [h, # head\n    ..t] => h\n  };\n}\n", {"xs": [9]})
comment_case("record_literal_after_comma", H + "record P { a: I64, b: I64 }\n\ntask main() -> I64 effects [] {\n  let p: P = P { a: 1, # a\n  b: 2 };\n  return p.b;\n}\n", {})
comment_case("record_literal_after_open_brace", H + "record P { a: I64, b: I64 }\n\ntask main() -> I64 effects [] {\n  let p: P = P { # fields\n  a: 1, b: 2 };\n  return p.a;\n}\n", {})
comment_case("record_decl_after_comma", H + "record P { a: I64, # a\n  b: I64 }\n\ntask main() -> I64 effects [] {\n  let p: P = P { a: 1, b: 2 };\n  return p.a + p.b;\n}\n", {})
comment_case("union_decl_after_comma", H + "union U { A, # unit\n  B(I64) }\n\ntask main(u: U) -> I64 effects [] {\n  return match u {\n    A() => 0,\n    B(v) => v\n  };\n}\n", {"u": {"$type": "probe::U", "tag": "B", "values": [3]}})
comment_case("params_after_comma", H + "task main(x: I64, # x\n  y: I64) -> I64 effects [] {\n  return x + y;\n}\n", {"x": 1, "y": 2})
comment_case("after_unary_minus", H + "task main(x: I64) -> I64 effects [] {\n  return - # why\n  (x);\n}\n", {"x": 1}, note="r2 O2 placement")
comment_case("after_unary_not", H + "task main(b: Bool) -> Bool effects [] {\n  return ! # not\n  (b);\n}\n", {"b": False})
comment_case("after_binary_plus", H + "task main(x: I64, y: I64) -> I64 effects [] {\n  return x + # plus\n  y;\n}\n", {"x": 1, "y": 2})
comment_case("after_binary_and", H + "task main(a: I64, b: I64, c: Bool) -> Bool effects [] {\n  return a < b && # and\n  c;\n}\n", {"a": 1, "b": 2, "c": True})
comment_case("after_binary_before_unary", H + "task main(x: I64, y: I64) -> I64 effects [] {\n  return x - # minus\n  -(y);\n}\n", {"x": 1, "y": 2})
comment_case("after_let_equals", H + "task main() -> I64 effects [] {\n  let x: I64 = # value\n  5;\n  return x;\n}\n", {})
comment_case("comma_then_comment_then_nested_list", H + "task main() -> I64 effects [] {\n  let xs: List<List<I64>> = [[1, # a\n  2], # row\n  [3]];\n  return xs[0][1] + xs[1][0];\n}\n", {})

# ---------------------------------------------------------------- r2 bracket forms: 5 N1/N2 re-runs and 15 fresh forms (copied from probe_n12.py / probe_n12b.py)
fmt_case = base.fmt_case
fmt_case("N1", "unary_minus_paren", H + "task main(x: I64) -> I64 effects [] {\n  return -(x + 1);\n}\n", True,
         spaced=H + "task main(x: I64) -> I64 effects [] {\n  return - (x + 1);\n}\n", inputs={"x": 4})
fmt_case("N1", "unary_not_paren", H + "task main(b: Bool) -> Bool effects [] {\n  return !(b && true);\n}\n", True,
         spaced=H + "task main(b: Bool) -> Bool effects [] {\n  return ! (b && true);\n}\n", inputs={"b": True})
fmt_case("N2", "nested_list_literal", H + "task main() -> I64 effects [] {\n  let xs: List<List<I64>> = [[1], [2, 3]];\n  return list_len<I64>(xs[1]);\n}\n", True,
         spaced=H + "task main() -> I64 effects [] {\n  let xs: List<List<I64>> = [ [1], [2, 3]];\n  return list_len<I64>(xs[1]);\n}\n", inputs={})
fmt_case("N2", "triple_nested_list_literal", H + "task main() -> I64 effects [] {\n  let xs: List<List<List<I64>>> = [[[1]]];\n  return list_len<List<I64>>(xs[0]);\n}\n", True,
         spaced=H + "task main() -> I64 effects [] {\n  let xs: List<List<List<I64>>> = [ [ [1]]];\n  return list_len<List<I64>>(xs[0]);\n}\n", inputs={})
fmt_case("N1", "receipt_siblings", H + "task main(x: I64) -> I64 effects [] {\n  let ys: List<I64> = list_concat<I64>([1], [x]);\n  return ((x)) + ys[0] + -list_len<I64>([1]);\n}\n", True,
         spaced=H + "task main(x: I64) -> I64 effects [] {\n  let ys: List<I64> = list_concat<I64>( [1], [x]);\n  return ( (x)) + ys[0] + -list_len<I64>( [1]);\n}\n", inputs={"x": 4})
F = "r2-fresh-fmt"
fmt_case(F, "double_unary_paren", H + "task main(x: I64) -> I64 effects [] {\n  return -(-(x));\n}\n", True,
         spaced=H + "task main(x: I64) -> I64 effects [] {\n  return - ( - (x));\n}\n", inputs={"x": 4})
fmt_case(F, "double_not_paren", H + "task main(b: Bool) -> Bool effects [] {\n  return !(!(b));\n}\n", True,
         spaced=H + "task main(b: Bool) -> Bool effects [] {\n  return ! ( ! (b));\n}\n", inputs={"b": False})
fmt_case(F, "unary_before_list_literal_index", H + "task main() -> I64 effects [] {\n  return -[1, 2][0];\n}\n", True,
         spaced=H + "task main() -> I64 effects [] {\n  return - [1, 2][0];\n}\n", inputs={})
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
fmt_case(F, "generic_call_double_paren", H + "fn id<T>(v: T) -> T {\n  return v;\n}\n\ntask main() -> I64 effects [] {\n  return id<I64>((1)) + id<List<I64>>([(2)])[0];\n}\n", True,
         spaced=H + "fn id<T>(v: T) -> T {\n  return v;\n}\n\ntask main() -> I64 effects [] {\n  return id<I64>( (1)) + id<List<I64>>( [ (2)])[0];\n}\n", inputs={})
fmt_case(F, "comparison_with_paren_operand", H + "task main(a: I64, b: I64) -> Bool effects [] {\n  return a < (b) && (a) > -(b);\n}\n", True,
         spaced=H + "task main(a: I64, b: I64) -> Bool effects [] {\n  return a <(b) && (a)> - (b);\n}\n", inputs={"a": 1, "b": 2})
fmt_case(F, "paren_after_keywords", H + "task main(x: I64, b: Bool, xs: List<I64>) -> I64 effects [] {\n  let y: I64 = (x);\n  return if (b) {\n    return (y);\n  } else {\n    return match (xs) {\n      [] => 0,\n      [h, ..t] => (h)\n    };\n  };\n}\n", True,
         spaced=H + "task main(x: I64, b: Bool, xs: List<I64>) -> I64 effects [] {\n  let y: I64 = (x);\n  return if(b) {\n    return(y);\n  } else {\n    return match(xs) {\n      [] => 0,\n      [h, ..t] =>(h)\n    };\n  };\n}\n", inputs={"x": 2, "b": False, "xs": [9]})
fmt_case(F, "unary_after_binary_and_arrow", H + "task main(xs: List<I64>, y: I64) -> I64 effects [] {\n  return match xs {\n    [] => -(y),\n    [h, ..t] => h - -(y) * -(y)\n  };\n}\n", True,
         spaced=H + "task main(xs: List<I64>, y: I64) -> I64 effects [] {\n  return match xs {\n    [] => - (y),\n    [h, ..t] => h - - (y) * - (y)\n  };\n}\n", inputs={"xs": [1], "y": 2})
fmt_case(F, "unary_after_arrow_union", H + "union U { A, B(I64) }\n\ntask main(u: U) -> I64 effects [] {\n  return match u {\n    A() => -(1),\n    B(v) => -(v)\n  };\n}\n", True,
         spaced=H + "union U { A, B(I64) }\n\ntask main(u: U) -> I64 effects [] {\n  return match u {\n    A() => - (1),\n    B(v) => - (v)\n  };\n}\n", inputs={"u": {"$type": "probe::U", "tag": "B", "values": [3]}})

# ---------------------------------------------------------------- the eight documented sources are still canonical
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
# every tracked .prm under language/ outside benchmarks: does any line of any canonical rendering end with whitespace? (observation)
trailing_in_tree = []
for p in sorted((REPO / "language").rglob("*.prm")):
    if any(part in ("validation", "reports", "benchmarks") for part in p.parts):
        continue
    text = p.read_text(encoding="utf-8", errors="replace")
    if any(line != line.rstrip() for line in text.split("\n")):
        trailing_in_tree.append(str(p.relative_to(REPO)))
R.record("regress", "shipped_prm_files_with_trailing_whitespace", "observation", trailing_in_tree, "INFO")
print(json.dumps(R.counts()))
