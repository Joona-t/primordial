# Follow-up probe: the composite inventory program corrected (`if` is an expression, so it
# sits behind `return`), trailing-comma tolerance site by site, nullary constructor spelling,
# and fmt on a block-bodied match arm. Appends to results2.json beside this file.
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import importlib.util
spec = importlib.util.spec_from_file_location("probe_lib", Path(__file__).resolve().parent / "probe.py")
# probe.py runs its sections on import; reuse only its helpers by copying the few needed here.
import os, subprocess, time
REPO = Path(__file__).resolve().parents[3]
PY = os.environ.get("PRIMORDIAL_PY", str(Path.home() / ".local/bin/python3.11"))
SCRATCH = Path("/private/tmp/simplicity_r1/grammar2")
SCRATCH.mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, PYTHONPATH="language")
ROWS = []
HOME = str(Path.home())


def cli(*args):
    p = subprocess.run([PY, "-m", "primordial", *args], cwd=str(REPO), env=ENV, capture_output=True, text=True)
    try:
        body = json.loads(p.stdout)
    except ValueError:
        body = None
    diag = body.get("diagnostic") if isinstance(body, dict) and isinstance(body.get("diagnostic"), dict) else (body or {})
    return {"argv": [a.replace(HOME, "~") for a in args], "exit": p.returncode, "code": diag.get("code") if isinstance(diag, dict) else None,
            "message": diag.get("message") if isinstance(diag, dict) else None, "status": body.get("status") if isinstance(body, dict) else None,
            "value": body.get("value") if isinstance(body, dict) else None, "stdout": p.stdout[-1500:].replace(HOME, "~"), "stderr": p.stderr[-500:]}


def case(name, source, expected, note=""):
    path = SCRATCH / f"{name}.prm"
    path.write_text(source, encoding="utf-8")
    r = cli("check", str(path), "--json")
    obs = r["code"] or r["status"]
    ok = obs == expected if isinstance(expected, str) else obs in expected
    ROWS.append({"name": name, "expected": expected if isinstance(expected, str) else "|".join(sorted(expected)), "observed": obs, "message": r["message"], "verdict": "PASS" if ok else ("INFO" if expected == "?" else "FAIL"), "note": note, "result": r})
    print(f"[{ROWS[-1]['verdict']}] {name}: expected={ROWS[-1]['expected']} observed={obs} {r['message'] or ''}")


H = "module probe;\n"
case("doc_full_inventory_fixed", H + """
record Entry { title: Text, hits: I64 }
union Result<T> { Found(T), Missing(Text) }
fn identity<T>(value: T) -> T { return value; }
fn hits(entry: Entry) -> I64 { return entry.hits; }
fn total(values: List<I64>) -> I64 {
  return match values { [] => 0, [head, ..tail] => head + total(tail) };
}
fn flag(b: Bool) -> I64 { return match b { true => 1, false => 0 }; }
fn ops(a: I64, b: I64) -> Bool {
  let s: I64 = a + b - a * b / (b + 1) % 3;
  let n: I64 = -s;
  let t: Bool = !(a == b) && (a != b || a < b) && (a <= b) == (a >= b) && a > b;
  return t || n == 0;
}
fn text(a: Text, b: Text) -> Bool { return a < b && text_contains(text_concat(a, b), a); }
fn outcome(x: Text) -> I64 {
  return match parse_i64(x) { Ok(n) => n, Err(reason) => text_len(reason) };
}
fn lists(xs: List<I64>) -> I64 {
  let e: List<I64> = [];
  let p: List<I64> = list_push<I64>(e, 1);
  return list_len<I64>(list_concat<I64>(xs, p)) + xs[0];
}
fn unit_value() -> Unit { return unit; }
fn choose(c: Bool) -> I64 { return if c { return 1; } else { return 2; }; }
fn states() -> Bool {
  let s: State = State { knowledge: Known(), storage: Resident(), access: Allowed() };
  return state_available(state_join(s, s));
}
task main(input: List<I64>) -> I64 effects [] {
  let first: I64 = input[0];
  let found: Result<I64> = Found<I64>(first);
  let entry: Entry = Entry { title: "x", hits: 1 };
  return match found { Found(v) => identity<I64>(v) + hits(entry) + total(input) + flag(true) + lists(input) + choose(ops(1, 2)) + outcome("3"), Missing(m) => text_len(m) };
}
""", "checked", "SPEC-v1 inventory, `if` placed behind return as the spec's expression grammar requires")
case("if_as_statement", H + "fn choose(c: Bool) -> I64 { if c { return 1; } else { return 2; } }\ntask main() -> I64 effects [] { return choose(true); }\n", {"E_PARSE"}, "if is an expression, not a statement; one spelling")
case("nullary_ctor_without_parens", H + "task main() -> Bool effects [] { let s: State = State { knowledge: Known, storage: Resident(), access: Allowed() }; return state_available(s); }\n", {"E_PARSE", "E_UNBOUND", "E_TYPE", "E_CALL"}, "`Known` vs `Known()`: only one spelling should check")
case("nullary_ctor_with_parens", H + "task main() -> Bool effects [] { let s: State = State { knowledge: Known(), storage: Resident(), access: Allowed() }; return state_available(s); }\n", "checked")
# trailing commas, one site each
case("tc_list", H + "task main() -> I64 effects [] { let xs: List<I64> = [1, 2,]; return xs[0]; }\n", "?", "trailing comma in list literal")
case("tc_record_ctor", H + "record R { a: I64 }\ntask main() -> I64 effects [] { let r: R = R { a: 1, }; return r.a; }\n", "?", "trailing comma in record construction")
case("tc_record_decl", H + "record R { a: I64, }\ntask main() -> I64 effects [] { return 1; }\n", "?", "trailing comma in record declaration")
case("tc_union_decl", H + "union U { A(I64), B(), }\ntask main() -> I64 effects [] { return 1; }\n", "?", "trailing comma in union declaration")
case("tc_params", H + "fn f(x: I64,) -> I64 { return x; }\ntask main() -> I64 effects [] { return f(1); }\n", "?", "trailing comma in parameter list")
case("tc_call_args", H + "fn f(x: I64) -> I64 { return x; }\ntask main() -> I64 effects [] { return f(1,); }\n", "?", "trailing comma in call arguments")
case("tc_match_arms", H + "task main() -> I64 effects [] { return match Ok<I64>(1) { Ok(v) => v, Err(e) => 0, }; }\n", "?", "trailing comma after last match arm")
case("tc_type_args", H + "fn id<T>(v: T) -> T { return v; }\ntask main() -> I64 effects [] { return id<I64,>(1); }\n", "?", "trailing comma in type arguments")
case("tc_effects", H + "task main() -> I64 effects [store.read,] { return 1; }\n", "?", "trailing comma in effects list")
case("tc_type_params", H + "fn id<T,>(v: T) -> T { return v; }\ntask main() -> I64 effects [] { return id<I64>(1); }\n", "?", "trailing comma in type parameters")
case("tc_pattern_bindings", H + "union P { Pair(I64, I64) }\ntask main() -> I64 effects [] { return match Pair(1, 2) { Pair(a, b,) => a }; }\n", "?", "trailing comma in pattern bindings")
# block-bodied arm through fmt
src = H + "task main() -> I64 effects [] { return match Ok<I64>(1) { Ok(v) => { let y: I64 = v + 1; return y; }, Err(e) => 0 }; }\n"
p = SCRATCH / "block_arm.prm"; p.write_text(src)
r = cli("fmt", str(p))
ROWS.append({"name": "fmt_block_arm", "expected": "canonical text", "observed": r["stdout"], "verdict": "INFO", "note": "fmt keeps the block-bodied arm; SPEC-v1 names only `Pattern => expression`"})
print("[INFO] fmt_block_arm:\n" + r["stdout"])
# `--entry` with a non-task fn: one entry rule?
case_src = H + "fn helper(n: I64) -> I64 { return n; }\ntask main(n: I64) -> I64 effects [] { return helper(n); }\n"
p = SCRATCH / "entry.prm"; p.write_text(case_src)
r1 = cli("run", str(p), "--entry", "helper", "--inputs", '{"n":4}', "--json")
ROWS.append({"name": "entry_fn_not_task", "expected": "?", "observed": r1["code"] or f"{r1['status']}:{r1['value']}", "verdict": "INFO", "note": "may a pure fn be an entry? SPEC-v1 does not say", "result": r1})
print(f"[INFO] entry_fn_not_task: {ROWS[-1]['observed']} {r1['message'] or ''}")
(Path(__file__).resolve().parent / "results2.json").write_text(json.dumps(ROWS, indent=1, ensure_ascii=True), encoding="utf-8")
print("TOTAL", len(ROWS), {v: sum(1 for x in ROWS if x["verdict"] == v) for v in ("PASS", "FAIL", "INFO")})
