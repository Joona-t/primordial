# Follow-up to probe_n12.py: two of its fresh fixtures used integer patterns in `match`, which the grammar
# does not have (both spellings were E_PARSE "Expected identifier": validator fixture error, rows retained in
# results_n12.json). The same two questions re-asked with list/union patterns, plus a byte-level look at the
# comment-inside-brackets renderings (trailing whitespace?). Results: results_n12b.json; log: logs/probe_n12b.log.
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from problib import *
import fmtlib as base  # fmt_case of probe_n12.py, lifted verbatim

R = base.R = Results("results_n12b.json")
base.S = SCRATCH / "n12b"
base.S.mkdir(parents=True, exist_ok=True)
H = "module probe;\n\n"
F = "fresh-fmt-retry"
base.fmt_case(F, "paren_after_keywords", H + "task main(x: I64, b: Bool, xs: List<I64>) -> I64 effects [] {\n  let y: I64 = (x);\n  return if (b) {\n    return (y);\n  } else {\n    return match (xs) {\n      [] => 0,\n      [h, ..t] => (h)\n    };\n  };\n}\n", True,
              spaced=H + "task main(x: I64, b: Bool, xs: List<I64>) -> I64 effects [] {\n  let y: I64 = (x);\n  return if(b) {\n    return(y);\n  } else {\n    return match(xs) {\n      [] => 0,\n      [h, ..t] =>(h)\n    };\n  };\n}\n", inputs={"x": 2, "b": False, "xs": [9]},
              note="`(` after `if`, `return`, `match`, `=>` is spaced: a keyword is not a callable")
base.fmt_case(F, "unary_after_binary_and_arrow", H + "task main(xs: List<I64>, y: I64) -> I64 effects [] {\n  return match xs {\n    [] => -(y),\n    [h, ..t] => h - -(y) * -(y)\n  };\n}\n", True,
              spaced=H + "task main(xs: List<I64>, y: I64) -> I64 effects [] {\n  return match xs {\n    [] => - (y),\n    [h, ..t] => h - - (y) * - (y)\n  };\n}\n", inputs={"xs": [1], "y": 2})
base.fmt_case(F, "unary_after_arrow_union", H + "union U { A, B(I64) }\n\ntask main(u: U) -> I64 effects [] {\n  return match u {\n    A() => -(1),\n    B(v) => !(false) && true\n  };\n}\n".replace("!(false) && true", "-(v)"), True,
              spaced=H + "union U { A, B(I64) }\n\ntask main(u: U) -> I64 effects [] {\n  return match u {\n    A() => - (1),\n    B(v) => - (v)\n  };\n}\n", inputs={"u": {"$type": "probe::U", "tag": "B", "values": [3]}})

# byte-level look at the two comment renderings from probe_n12 (observations there)
for name in ("comment_inside_nested_list_observation", "comment_after_unary_observation"):
    text = (SCRATCH / "n12/fresh-fmt" / f"{name}.formatted.prm").read_text()
    trailing = [i + 1 for i, line in enumerate(text.split("\n")) if line != line.rstrip()]
    R.record("fresh-fmt-retry", f"{name}_trailing_whitespace", "observation: does the canonical rendering carry trailing whitespace?",
             {"lines_with_trailing_whitespace": trailing, "text": text}, "INFO" if not trailing else "FAIL",
             note="a canonical form with trailing whitespace would be one `fmt --check` demands while SPEC-v1 lists trailing whitespace among the things it removes")
print(json.dumps(R.counts()))
