# Independent validator probe for VAL-X-SIMPLICITY (lane simplicity_r1, 2026-10-27).
# Read-only against the product: every program is written under /private/tmp/simplicity_r1/
# and exercised through the public CLI (`python -m primordial`) and, where built, the compiled
# native binary. Expectations are computed from SPEC-v1.md and README.md by the validator,
# not copied from product tests. Results land in results.json beside this file.
import json, os, subprocess, sys, time, hashlib, shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PY = os.environ.get("PRIMORDIAL_PY", str(Path.home() / ".local/bin/python3.11"))
SCRATCH = Path("/private/tmp/simplicity_r1")
OUT = Path(__file__).resolve().parent
ENV = dict(os.environ, PYTHONPATH="language",
           PRIMORDIAL_CARGO_TARGET_DIR="/private/tmp/primordial-native-readiness/target")
ENV.pop("PRIMORDIAL_LIVE_TRIAL", None)
RESULTS = []
HOME = str(Path.home())


def tilde(s):
    return s.replace(HOME, "~")


def run(argv, cwd=REPO, timeout=600):
    t0 = time.time()
    p = subprocess.run(argv, cwd=str(cwd), env=ENV, capture_output=True, text=True, timeout=timeout)
    body = None
    try:
        body = json.loads(p.stdout)
    except ValueError:
        pass
    code = None
    message = None
    if isinstance(body, dict):
        diag = body.get("diagnostic") if isinstance(body.get("diagnostic"), dict) else body
        code = diag.get("code")
        message = diag.get("message")
    return {"argv": [tilde(a) for a in argv], "exit": p.returncode, "stdout": tilde(p.stdout[-4000:]),
            "stderr": tilde(p.stderr[-4000:]), "json": body if isinstance(body, (dict, list)) else None,
            "code": code, "message": message, "seconds": round(time.time() - t0, 3)}


def cli(*args, cwd=REPO):
    return run([PY, "-m", "primordial", *args], cwd=cwd)


def record(section, name, expected, observed, verdict, **extra):
    row = {"section": section, "name": name, "expected": expected, "observed": observed, "verdict": verdict}
    row.update(extra)
    RESULTS.append(row)
    print(f"[{verdict}] {section}/{name}: expected={expected} observed={observed}", flush=True)
    return verdict == "PASS"


def summary(r):
    if r["json"] is not None and isinstance(r["json"], dict):
        if r["code"]:
            return r["code"]
        return r["json"].get("status", "json")
    return f"exit={r['exit']}"


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


# ---------------------------------------------------------------- A. grammar inventory → parser
GRAMMAR_DIR = SCRATCH / "grammar"
OK = "checked"


def grammar_case(name, source, expected, note=""):
    path = write(GRAMMAR_DIR / f"{name}.prm", source)
    r = cli("check", str(path), "--json")
    obs = summary(r)
    if isinstance(expected, (set, frozenset)):
        ok = obs in expected
        exp = "|".join(sorted(expected))
    else:
        ok = obs == expected
        exp = expected
    record("A-grammar", name, exp, obs, "PASS" if ok else "FAIL", note=note, result=r)


HEAD = "module probe;\n"
# Documented constructs: every one must check.
grammar_case("doc_full_inventory", HEAD + """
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
fn choose(c: Bool) -> I64 { if c { return 1; } else { return 2; } }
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
""", OK, "SPEC-v1 inventory: records, unions, generics, fn/task, let, if/else, match on union/list/Bool, all operators, builtins, State")
grammar_case("doc_unannotated_let", HEAD + "fn f() -> I64 { let x = 1; return x; }\ntask main() -> I64 effects [] { return f(); }\n", OK, "`let name[: Type]` annotation optional")
grammar_case("doc_nested_shadowing", HEAD + "fn f(x: I64) -> I64 { return match Ok<I64>(x) { Ok(v) => if v > 0 { let x: I64 = 2; return x; } else { return 3; }, Err(e) => 0 }; }\ntask main() -> I64 effects [] { return f(1); }\n", OK, "nested shadowing permitted")
grammar_case("doc_host_ops_in_task", HEAD + "task main(t: Text) -> Receipt effects [store.read, store.write, outbox.write] { let a: Artifact<Text> = remember(t); let u: Unit = checkpoint(); return publish(a); }\n", OK, "host operations with declared effects type-check without a host")
grammar_case("doc_negative_literal_spellings", HEAD + "task main() -> I64 effects [] { let a: I64 = -5; let b: I64 = - 5; let c: I64 = -9223372036854775808; return a + b + c + 9223372036854775807; }\n", OK, "-N and - N both literals; I64 bounds")
# Spellings the parser tolerates that SPEC-v1 does not name: observed, then judged in the report.
grammar_case("tol_match_arm_block", HEAD + "task main() -> I64 effects [] { return match Ok<I64>(1) { Ok(v) => { let y: I64 = v + 1; return y; }, Err(e) => 0 }; }\n", OK, "arm body as block: used by apps/*.prm, not in SPEC-v1's `Found(value) => expression`")
grammar_case("tol_trailing_commas", HEAD + "record R { a: I64, }\nunion U { A(I64), B(), }\nfn f(x: I64,) -> I64 { return x; }\ntask main() -> I64 effects [] { let xs: List<I64> = [1, 2,]; let r: R = R { a: 1, }; return match U::A(1) { A(v) => v + f(xs[0],) + r.a, B() => 0, }; }\n".replace("U::A(1)", "A(1)"), OK, "trailing commas accepted everywhere; not in SPEC-v1")
grammar_case("tol_leading_zeros", HEAD + "task main() -> I64 effects [] { return 007 + 00 + -007; }\n", OK, "leading zeros accepted (`decimal I64 literals`)")
# Undocumented aliases, casts, macros, escapes: every one must be refused.
REJ = {"E_PARSE", "E_TOKEN", "E_TYPE", "E_MATCH", "E_DUPLICATE", "E_STRING", "E_CALL", "E_UNBOUND", "E_TYPE_ARITY", "E_EFFECT_DUPLICATE", "E_OVERFLOW", "E_FIELD", "E_EXHAUSTIVE", "E_NAME", "E_LIMIT"}
for name, body, note in [
    ("alias_else_if", "task main(c: Bool) -> I64 effects [] { if c { return 1; } else if c { return 2; } else { return 3; } }", "else-if chain"),
    ("alias_let_mut", "task main() -> I64 effects [] { let mut x: I64 = 1; return x; }", "mutable binding"),
    ("alias_assignment", "task main() -> I64 effects [] { let x: I64 = 1; x = 2; return x; }", "assignment"),
    ("alias_compound_assign", "task main() -> I64 effects [] { let x: I64 = 1; x += 2; return x; }", "+="),
    ("alias_while", "task main() -> I64 effects [] { while true { } return 1; }", "loop syntax"),
    ("alias_wildcard_pattern", "task main() -> I64 effects [] { return match Ok<I64>(1) { Ok(v) => v, _ => 0 }; }", "wildcard arm (SPEC: wildcard rejects)"),
    ("alias_hex_literal", "task main() -> I64 effects [] { return 0x10; }", "hex literal"),
    ("alias_underscore_digits", "task main() -> I64 effects [] { return 1_000; }", "digit separator"),
    ("alias_float_literal", "task main() -> I64 effects [] { return 1.5; }", "float"),
    ("alias_slash_comment", "task main() -> I64 effects [] { // c\n return 1; }", "// comment (only # is documented)"),
    ("alias_single_quote", "task main() -> Text effects [] { return 'x'; }", "single-quoted string"),
    ("alias_text_plus", "task main() -> Text effects [] { return \"a\" + \"b\"; }", "+ on Text (text_concat is the one way)"),
    ("alias_bool_int_cast", "task main() -> I64 effects [] { return 1 + true; }", "implicit Bool→I64"),
    ("alias_outcome_unwrap", "task main() -> I64 effects [] { return Ok<I64>(1) + 1; }", "implicit Outcome unwrap"),
    ("alias_generic_inference", "fn id<T>(v: T) -> T { return v; }\ntask main() -> I64 effects [] { return id(3); }", "inferred type args"),
    ("alias_missing_param_type", "fn f(x) -> I64 { return 1; }\ntask main() -> I64 effects [] { return f(1); }", "untyped parameter"),
    ("alias_missing_return_type", "fn f(x: I64) { return x; }\ntask main() -> I64 effects [] { return f(1); }", "inferred return type"),
    ("alias_task_without_effects", "task main() -> I64 { return 1; }", "task missing effects list"),
    ("alias_fn_with_effects", "fn f() -> I64 effects [] { return 1; }\ntask main() -> I64 effects [] { return f(); }", "fn with effects"),
    ("alias_if_without_else", "task main(c: Bool) -> I64 effects [] { if c { return 1; } return 2; }", "if without else"),
    ("alias_if_expression_branches", "task main(c: Bool) -> I64 effects [] { return if c { 1 } else { 2 }; }", "branches without return"),
    ("alias_two_returns", "task main() -> I64 effects [] { return 1; return 2; }", "two returns in one block"),
    ("alias_let_after_return", "task main() -> I64 effects [] { return 1; let x: I64 = 2; }", "let after return"),
    ("alias_missing_semicolon", "task main() -> I64 effects [] { let x: I64 = 1 return x; }", "missing ;"),
    ("alias_tuple", "task main() -> I64 effects [] { let p = (1, 2); return 1; }", "tuple"),
    ("alias_lambda", "task main() -> I64 effects [] { let f = |x| x; return 1; }", "closure"),
    ("alias_single_amp", "task main() -> Bool effects [] { return true & false; }", "bitwise/single &"),
    ("alias_unicode_ident", "task main() -> I64 effects [] { let é: I64 = 1; return é; }", "non-ASCII identifier"),
    ("alias_list_pattern_on_union", "task main() -> I64 effects [] { return match Ok<I64>(1) { [] => 0, [h, ..t] => 1 }; }", "earlier F3"),
    ("alias_ctor_pattern_on_list", "task main(xs: List<I64>) -> I64 effects [] { return match xs { nil() => 0, cons(h, t) => 1 }; }", "earlier F3"),
    ("alias_shadow_builtin_fn", "fn Ok(x: I64) -> I64 { return x; }\ntask main() -> I64 effects [] { return Ok(1); }", "earlier F2"),
    ("alias_shadow_builtin_let", "task main() -> I64 effects [] { let text_len: I64 = 1; return text_len; }", "reserved builtin as local"),
    ("alias_import_after_decl", "fn f() -> I64 { return 1; }\nimport util;\ntask main() -> I64 effects [] { return f(); }", "import after declaration"),
    ("alias_duplicate_effect", "task main() -> I64 effects [store.read, store.read] { return 1; }", "duplicate effect"),
    ("alias_comparison_chain", "task main() -> Bool effects [] { return 1 < 2 < 3; }", "chained comparison"),
    ("alias_bool_ordering", "task main() -> Bool effects [] { return true < false; }", "Bool ordering"),
    ("alias_text_arith", "task main() -> I64 effects [] { return text_len(\"a\") + \"b\"; }", "mixed operand types"),
    ("alias_lowercase_type", "record entry { a: I64 }\ntask main() -> I64 effects [] { return 1; }", "lowercase nominal type"),
    ("alias_keyword_binding", "task main() -> I64 effects [] { let match: I64 = 1; return 1; }", "keyword as name"),
    ("alias_semicolon_arm", "task main() -> I64 effects [] { return match Ok<I64>(1) { Ok(v) => v; Err(e) => 0 }; }", "; between arms"),
    ("alias_literal_overflow", "task main() -> I64 effects [] { return 9223372036854775808; }", "literal above I64"),
    ("alias_unary_plus", "task main() -> I64 effects [] { return +1; }", "unary +"),
    ("alias_string_escape_raw_newline", "task main() -> Text effects [] { return \"a\nb\"; }", "raw newline inside string"),
]:
    grammar_case(name, HEAD + body + "\n", REJ, note)

# Modules: documented spelling `a.b::f` through a rooted import.
MOD = SCRATCH / "modules"
write(MOD / "util" / "math.prm", "module util.math;\nfn twice(x: I64) -> I64 { return x * 2; }\n")
write(MOD / "main.prm", "module main;\nimport util.math;\ntask main(n: I64) -> I64 effects [] { return util.math::twice(n); }\n")
r = cli("run", str(MOD / "main.prm"), "--root", str(MOD), "--inputs", '{"n":21}', "--json")
record("A-grammar", "doc_module_qualified_call", "complete:42", f"{summary(r)}:{(r['json'] or {}).get('value')}", "PASS" if r["json"] and r["json"].get("value") == 42 else "FAIL", result=r)
write(MOD / "alias.prm", "module alias;\nimport util.math;\ntask main(n: I64) -> I64 effects [] { return util.math.twice(n); }\n")
r = cli("check", str(MOD / "alias.prm"), "--root", str(MOD), "--json")
record("A-grammar", "alias_dot_qualified_call", "rejected", summary(r), "PASS" if r["code"] in REJ else "FAIL", note="`a.b.f` instead of `a.b::f`", result=r)
write(MOD / "alias2.prm", "module alias2;\nimport util.math;\ntask main(n: I64) -> I64 effects [] { return twice(n); }\n")
r = cli("check", str(MOD / "alias2.prm"), "--root", str(MOD), "--json")
record("A-grammar", "alias_unqualified_import_use", "rejected", summary(r), "PASS" if r["code"] in REJ else "FAIL", note="imported name must be qualified", result=r)

# fmt: is there one canonical spelling for the tolerated forms?
for name, src in [("fmt_trailing_comma", HEAD + "task main() -> I64 effects [] { let xs: List<I64> = [1, 2,]; return xs[0]; }\n"),
                  ("fmt_leading_zeros", HEAD + "task main() -> I64 effects [] { return 007; }\n")]:
    path = write(GRAMMAR_DIR / f"{name}.prm", src)
    r = cli("fmt", str(path))
    canon = write(GRAMMAR_DIR / f"{name}.canonical.prm", r["stdout"])
    r2 = cli("fmt", str(canon), "--check", "--json")
    record("A-fmt", name, "fmt output", r["stdout"].strip().replace("\n", " | "), "INFO", note="does the canonical form keep the tolerated spelling?", check_after=summary(r2))

# ---------------------------------------------------------------- B. repair trials (SPEC-v1 table only)
REP = SCRATCH / "repair"


def trial(name, before_src, before_args, expect_code, after_src, after_args, expect_value, note):
    b = write(REP / f"{name}.before.prm", before_src)
    r1 = cli(*[a.replace("FILE", str(b)) for a in before_args])
    a = write(REP / f"{name}.after.prm", after_src)
    r2 = cli(*[a_.replace("FILE", str(a)) for a_ in after_args])
    got = (r2["json"] or {}).get("value", (r2["json"] or {}).get("status")) if r2["json"] else summary(r2)
    ok = r1["code"] == expect_code and got == expect_value
    record("B-repair", name, f"{expect_code} then {expect_value}", f"{summary(r1)} then {got}", "PASS" if ok else "FAIL", note=note, before=r1, after=r2)


trial("exhaustive", HEAD + "task main(n: I64) -> I64 effects [] { return match Ok<I64>(n) { Ok(v) => v }; }\n", ["run", "FILE", "--inputs", '{"n":12}', "--json"], "E_EXHAUSTIVE",
      HEAD + "task main(n: I64) -> I64 effects [] { return match Ok<I64>(n) { Ok(v) => v, Err(reason) => 0 }; }\n", ["run", "FILE", "--inputs", '{"n":12}', "--json"], 12, "row: add an Err arm")
trial("type_arity", HEAD + "fn id<T>(v: T) -> T { return v; }\ntask main(n: I64) -> I64 effects [] { return id(n); }\n", ["run", "FILE", "--inputs", '{"n":3}', "--json"], "E_TYPE_ARITY",
      HEAD + "fn id<T>(v: T) -> T { return v; }\ntask main(n: I64) -> I64 effects [] { return id<I64>(n); }\n", ["run", "FILE", "--inputs", '{"n":3}', "--json"], 3, "row: supply explicit type arguments")
trial("fields", HEAD + "record E { a: I64, b: Text }\ntask main() -> I64 effects [] { let e: E = E { a: 1 }; return e.a; }\n", ["run", "FILE", "--json"], "E_FIELDS",
      HEAD + "record E { a: I64, b: Text }\ntask main() -> I64 effects [] { let e: E = E { a: 1, b: \"x\" }; return e.a; }\n", ["run", "FILE", "--json"], 1, "row: supply exactly the record's fields")
trial("effect_missing", HEAD + "fn f(t: Text) -> Artifact<Text> { return remember(t); }\ntask main(t: Text) -> I64 effects [] { let a: Artifact<Text> = f(t); return 1; }\n", ["check", "FILE", "--json"], "E_EFFECT_MISSING",
      HEAD + "task main(t: Text) -> I64 effects [store.write] { let a: Artifact<Text> = remember(t); return 1; }\n", ["check", "FILE", "--json"], "checked", "row: move the call into a declared task")
trial("input_type_walkthrough", REPO.joinpath("language/examples/general/collections.prm").read_text(), ["run", "FILE", "--inputs", '{"input":[1,true,3]}', "--json"], "E_INPUT_TYPE",
      REPO.joinpath("language/examples/general/collections.prm").read_text(), ["run", "FILE", "--inputs", '{"input":[1,2,3]}', "--json"], 6, "SPEC-v1 public walkthrough")
# E_HOST_REQUIRED row: "pass --store and --run-id with grants". Follow it literally.
host_src = HEAD + "task main(t: Text) -> Receipt effects [store.read, store.write, outbox.write] { let a: Artifact<Text> = remember(t); return publish(a); }\n"
hp = write(REP / "host.prm", host_src)
(REP / "out").mkdir(exist_ok=True)
r0 = cli("run", str(hp), "--inputs", '{"t":"x"}', "--json")
r1 = cli("run", str(hp), "--inputs", '{"t":"x"}', "--store", str(REP / "out/host.sqlite"), "--run-id", "host-1", "--allow", "store.read,store.write,outbox.write", "--json")
store_after_r1 = (REP / "out/host.sqlite").exists()
record("B-repair", "host_required_row_literal", "E_HOST_REQUIRED then complete (SPEC-v1 repair row)", f"{summary(r0)} then {summary(r1)} (store created: {store_after_r1})",
       "PASS" if r0["code"] == "E_HOST_REQUIRED" and r1["json"] and r1["json"].get("status") == "complete" else "FAIL",
       note="the repair table's E_HOST_REQUIRED row does not mention --lock", before=r0, after=r1)
r_lock = cli("lock", str(hp), "--output", str(REP / "host.lock"), "--json")
r2 = cli("run", str(hp), "--inputs", '{"t":"x"}', "--store", str(REP / "out/host.sqlite"), "--run-id", "host-1", "--allow", "store.read,store.write,outbox.write", "--lock", str(REP / "host.lock"), "--json")
r3 = cli("run", str(hp), "--inputs", '{"t":"x"}', "--store", str(REP / "out/host.sqlite"), "--run-id", "host-1", "--allow", "store.read,store.write,outbox.write", "--json")
record("B-repair", "host_required_with_lock_then_resume_without", "complete then complete (resume unchanged without --lock)", f"{summary(r2)} then {summary(r3)}",
       "PASS" if (r2["json"] or {}).get("status") == "complete" and (r3["json"] or {}).get("status") == "complete" else "FAIL", lock=r_lock, with_lock=r2, resume=r3)
# E_PERMISSION row with a lock present.
r4 = cli("run", str(hp), "--inputs", '{"t":"y"}', "--store", str(REP / "out/host.sqlite"), "--run-id", "host-2", "--lock", str(REP / "host.lock"), "--json")
r5 = cli("run", str(hp), "--inputs", '{"t":"y"}', "--store", str(REP / "out/host.sqlite"), "--run-id", "host-2", "--lock", str(REP / "host.lock"), "--allow", "store.read,store.write,outbox.write", "--json")
record("B-repair", "permission_row", "E_PERMISSION then complete", f"{summary(r4)} then {summary(r5)}", "PASS" if r4["code"] == "E_PERMISSION" and (r5["json"] or {}).get("status") == "complete" else "FAIL", before=r4, after=r5)
# E_IMPORT row
write(MOD / "bad" / "helper.prm", "module helper;\nfn one() -> I64 { return 1; }\n")
write(MOD / "bad" / "main.prm", "module main;\nimport bad.helper;\ntask main() -> I64 effects [] { return bad.helper::one(); }\n")
r6 = cli("check", str(MOD / "bad/main.prm"), "--root", str(MOD), "--json")
write(MOD / "bad" / "helper.prm", "module bad.helper;\nfn one() -> I64 { return 1; }\n")
r7 = cli("run", str(MOD / "bad/main.prm"), "--root", str(MOD), "--json")
record("B-repair", "import_row", "E_IMPORT then 1", f"{summary(r6)} then {(r7['json'] or {}).get('value')}", "PASS" if r6["code"] == "E_IMPORT" and (r7["json"] or {}).get("value") == 1 else "FAIL", before=r6, after=r7)

# ---------------------------------------------------------------- C. README walkthrough, literally
W = SCRATCH / "readme"
(W / "out").mkdir(parents=True, exist_ok=True)
r = cli("check", "language/examples/general/collections.prm", "--json")
record("C-readme", "check_collections", "checked", summary(r), "PASS" if summary(r) == "checked" else "FAIL", result=r)
r = cli("run", "language/examples/general/collections.prm", "--inputs", '{"input":[1,2,3]}', "--json")
record("C-readme", "run_collections", 6, (r["json"] or {}).get("value"), "PASS" if (r["json"] or {}).get("value") == 6 else "FAIL", result=r)
NOTES = """module notes;

fn render(title: Text, body: Text) -> Text {
  return text_concat(text_concat(title, ": "), body);
}

task main(title: Text, body: Text) -> Text effects [] {
  return render(title, body);
}

task persist(title: Text, body: Text) -> Receipt effects [store.read, store.write, outbox.write] {
  let evidence: Artifact<Text> = remember(render(title, body));
  let paused: Unit = checkpoint();
  return publish(evidence);
}
"""
notes = write(W / "notes.prm", NOTES)
readme_args = ["run", str(notes), "--entry", "persist", "--inputs", '{"title":"groceries","body":"milk"}', "--store", str(W / "out/notes.sqlite"), "--run-id", "notes-1", "--allow", "store.read,store.write,outbox.write", "--json"]
r = cli(*readme_args)
record("C-readme", "durable_walkthrough_as_written", "paused, exit 0 (README 'Durable general programs')", f"{summary(r)}, exit {r['exit']}, store exists: {(W / 'out/notes.sqlite').exists()}",
       "PASS" if (r["json"] or {}).get("status") == "paused" and r["exit"] == 0 else "FAIL", result=r)
r = cli("run", str(notes), "--entry", "persist", "--inputs", '{"title":"groceries","body":"milk"}', "--store", str(W / "out/notes.sqlite"), "--run-id", "notes-1", "--json")
record("C-readme", "durable_without_grants", "E_PERMISSION 'Host has not granted: outbox.write, store.read, store.write' (README)", f"{summary(r)}: {r['message']}",
       "PASS" if r["code"] == "E_PERMISSION" and "outbox.write, store.read, store.write" in str(r["message"]) else "FAIL", result=r)
rl = cli("lock", str(notes), "--output", str(W / "notes.lock"), "--json")
seq = []
for i in range(3):
    seq.append(cli(*readme_args, "--lock", str(W / "notes.lock")))
statuses = [summary(x) for x in seq]
record("C-readme", "durable_walkthrough_with_lock", "paused, complete, complete", ", ".join(statuses), "PASS" if statuses == ["paused", "complete", "complete"] else "FAIL", lock=rl, runs=seq)
r = cli(*[a.replace('"milk"', '"bread"') for a in readme_args], "--lock", str(W / "notes.lock"))
record("C-readme", "changed_input_same_run_id", "E_RUN_MISMATCH", summary(r), "PASS" if r["code"] == "E_RUN_MISMATCH" else "FAIL", result=r)
# Four read-only views of one store: how much do they overlap?
views = {
    "store-info": cli("store-info", "--store", str(W / "out/notes.sqlite"), "--json"),
    "runtime-inspect": cli("runtime-inspect", "--store", str(W / "out/notes.sqlite"), "--run-id", "notes-1", "--json"),
    "trace": cli("trace", "--store", str(W / "out/notes.sqlite"), "--run-id", "notes-1", "--json"),
    "trace-text": cli("trace", "--store", str(W / "out/notes.sqlite"), "--run-id", "notes-1"),
    "inspect(legacy)": cli("inspect", "--store", str(W / "out/notes.sqlite"), "--run-id", "notes-1", "--json"),
}
keys = {k: sorted((v["json"] or {}).keys()) if isinstance(v["json"], dict) else summary(v) for k, v in views.items()}
record("C-views", "read_only_views_of_one_run", "inspect rejects schema-2 (E_STORE_SCHEMA); others succeed", {k: (summary(v) if not isinstance(v["json"], dict) or v["code"] else "ok") for k, v in views.items()},
       "PASS" if views["inspect(legacy)"]["code"] == "E_STORE_SCHEMA" and all(views[k]["exit"] == 0 for k in ("store-info", "runtime-inspect", "trace", "trace-text")) else "FAIL", keys=keys, results=views)
# --json semantics: pretty vs compact on `check`, text vs JSON on `trace`.
a = cli("check", "language/examples/general/collections.prm")
b = cli("check", "language/examples/general/collections.prm", "--json")
record("C-flags", "json_flag_meaning_on_check", "both outputs parse as JSON (flag toggles indentation only)", f"plain parses={a['json'] is not None} json parses={b['json'] is not None} equal={a['json'] == b['json']}", "INFO", plain=a, json=b)
record("C-flags", "json_flag_meaning_on_trace", "text vs JSON", f"plain parses={views['trace-text']['json'] is not None} json parses={views['trace']['json'] is not None}", "INFO")
# Unknown option / legacy option paths
r = cli("run", "language/examples/general/collections.prm", "--bogus")
record("C-flags", "unknown_option_reference", "argparse exit 2", f"exit={r['exit']} json={r['json'] is not None}", "INFO", result=r)
r = cli("run", "language/examples/general/collections.prm", "--stop-after", "1", "--inputs", '{"input":[1]}', "--json")
record("C-flags", "legacy_stop_after_on_general", "E_ARGUMENT", summary(r), "PASS" if r["code"] == "E_ARGUMENT" else "FAIL", result=r)
r = cli("run", "language/examples/general/collections.prm", "--allow", "store.read", "--capabilities", "language/apps/fixtures/capabilities.json", "--store", str(W / "out/x.sqlite"), "--run-id", "x", "--inputs", '{"input":[1]}', "--json")
record("C-flags", "allow_and_capabilities_together", "E_CONFIG (one way to grant)", summary(r), "PASS" if r["code"] == "E_CONFIG" else "FAIL", result=r)
r = cli("fmt", "language/examples/general/collections.prm", "--check", "--json")
record("C-readme", "fmt_check_shipped_example", "exit 0 or E_FORMAT", summary(r), "INFO", result=r)
r = cli("fmt", "language/examples/general/collections.prm", "--check", "--write", "--json")
record("C-flags", "fmt_check_and_write_exclusive", "argparse exit 2", f"exit={r['exit']}", "PASS" if r["exit"] == 2 else "FAIL", result=r)
# --no-notices on the CLI (owner decision; README says it is not wired yet)
r = cli("compile", str(notes), "--output", str(W / "never"), "--no-notices")
record("C-flags", "compile_no_notices_accepted", "owner decision names --no-notices; README says not yet wired", f"exit={r['exit']} stderr_tail={r['stderr'].strip().splitlines()[-1] if r['stderr'].strip() else ''}", "INFO", result=r)

# ---------------------------------------------------------------- D. both engines on one error path
N = SCRATCH / "native"
N.mkdir(exist_ok=True)
native_bin = N / "collections-native"
if native_bin.exists():
    native_bin.unlink()
    shutil.rmtree(N / "collections-native.notices", ignore_errors=True)
rc = cli("compile", "language/examples/general/collections.prm", "--output", str(native_bin), "--json")
record("D-native", "compile_collections", "compiled", summary(rc) if rc["code"] else (rc["json"] or {}).get("status"), "PASS" if rc["exit"] == 0 and native_bin.exists() else "FAIL", seconds=rc["seconds"],
       notices_dir_exists=(N / "collections-native.notices").exists(), result={k: v for k, v in rc.items() if k != "json"}, compile_json_keys=sorted((rc["json"] or {}).keys()))
if native_bin.exists():
    for name, inputs, ref_key in [("value", '{"input":[1,2,3]}', "value"), ("input_type", '{"input":[1,true,3]}', "code"), ("bounds", '{"input":[]}', "code"), ("wrong_param", '{"inputs":[1]}', "code")]:
        ref = cli("run", "language/examples/general/collections.prm", "--inputs", inputs, "--json")
        nat = run([str(native_bin), "--inputs", inputs])
        rv = ref["code"] or (ref["json"] or {}).get("value")
        nv = nat["code"] or (nat["json"] or {}).get("value")
        record("D-native", f"agree_{name}", f"reference == native", f"reference={rv} native={nv} exits={ref['exit']}/{nat['exit']}", "PASS" if rv == nv and ref["exit"] == nat["exit"] else "FAIL", reference=ref, native=nat)
    for name, extra in [("depth_limit_257", ["--depth-limit", "257"]), ("fuel_0", ["--fuel", "0"]), ("entry_missing", ["--entry", "nope"])]:
        ref = cli("run", "language/examples/general/collections.prm", "--inputs", '{"input":[1]}', *extra, "--json")
        nat = run([str(native_bin), "--inputs", '{"input":[1]}', *extra])
        record("D-native", f"agree_{name}", "same code", f"reference={ref['code']} native={nat['code']}", "PASS" if ref["code"] == nat["code"] else "FAIL", reference=ref, native=nat)
    ref = cli("run", "language/examples/general/collections.prm", "--inputs", '{"input":[1]}', "--bogus")
    nat = run([str(native_bin), "--inputs", '{"input":[1]}', "--bogus"])
    record("D-native", "unknown_option_both_engines", "README: reference argparse exit 2, native E_ARGUMENT", f"reference exit={ref['exit']} native={nat['code']} exit={nat['exit']}", "INFO", reference=ref, native=nat)
    # Durable new identity without --lock: reference refuses (owner decision); the native binary?
    nn = N / "notes-native"
    if nn.exists():
        nn.unlink(); shutil.rmtree(N / "notes-native.notices", ignore_errors=True)
    rc2 = cli("compile", str(notes), "--output", str(nn), "--json")
    if nn.exists():
        nat = run([str(nn), "--entry", "persist", "--inputs", '{"title":"groceries","body":"milk"}', "--store", str(N / "notes-native.sqlite"), "--run-id", "notes-1", "--allow", "store.read,store.write,outbox.write"])
        ref = cli("run", str(notes), "--entry", "persist", "--inputs", '{"title":"groceries","body":"milk"}', "--store", str(N / "notes-ref.sqlite"), "--run-id", "notes-1", "--allow", "store.read,store.write,outbox.write", "--json")
        record("D-native", "new_identity_without_lock_both_engines", "one error path across engines", f"reference={summary(ref)} (store: {(N / 'notes-ref.sqlite').exists()}) native={summary(nat)} (store: {(N / 'notes-native.sqlite').exists()})",
               "PASS" if summary(ref) == summary(nat) else "FAIL", reference=ref, native=nat, note="durable_policy_r1 receipt discloses that the native binary does not enforce E_LOCK_REQUIRED")
    else:
        record("D-native", "compile_notes", "compiled", summary(rc2), "INCOMPLETE", result={k: v for k, v in rc2.items() if k != "json"})

(OUT / "results.json").write_text(json.dumps(RESULTS, indent=1, ensure_ascii=True, default=str), encoding="utf-8")
counts = {}
for row in RESULTS:
    counts[row["verdict"]] = counts.get(row["verdict"], 0) + 1
print("TOTAL", len(RESULTS), counts)
