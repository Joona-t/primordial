# Fresh adversarial pass for the VAL-X-SIMPLICITY revalidation: formatter and parser edge cases around
# the repaired rules, lock-document edge cases on both engines, concurrent minting, duplicated
# configuration paths across engines, and the surface-catalog/dead-code checks. Results: results_g.json.
# Reuses the binary compiled by probe_f.py (f/f3/notes-native) when present, else compiles one.
import json, os, re, shutil, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from problib import *

R = Results("results_g.json")
S = SCRATCH / "g"
if S.exists():
    shutil.rmtree(S)
S.mkdir(parents=True)
README = (REPO / "language/README.md").read_text(encoding="utf-8")
notes_src = re.findall(r"```[a-z]*\n(module notes;.*?)```", README, re.S)[0]
H = "module probe;\n\n"


def val(r):
    j = r["json"] if isinstance(r["json"], dict) else {}
    return j.get("result", j.get("value"))


def fmt_case(name, src, canonical, root=None, note=""):
    """canonical=True: `fmt --check` must report changed false. canonical=False: `fmt --check` must be
    E_FORMAT. In both cases the formatted text must be a fixed point and must check."""
    p = write(S / "fmt" / f"{name}.prm", src)
    rootargs = ["--root", root] if root else []
    r = cli("fmt", str(p), "--check", "--json", *rootargs)
    out = cli("fmt", str(p), *rootargs)
    changed = r["json"].get("changed") if isinstance(r["json"], dict) else None
    if out["exit"] == 0:
        p2 = write(S / "fmt" / f"{name}.formatted.prm", out["stdout_full"])
        again = cli("fmt", str(p2), *rootargs)
        fixed = again["stdout_full"] == out["stdout_full"]
        chk = cli("check", str(p2), "--json", *rootargs)
    else:
        fixed, chk = None, None
    if canonical is None:
        verdict = "INFO"
    elif canonical:
        verdict = "PASS" if changed is False and fixed and chk and chk["code"] is None else "FAIL"
    else:
        verdict = "PASS" if r["code"] == "E_FORMAT" and fixed and chk and chk["code"] is None else "FAIL"
    R.record("G-fmt", name, ("canonical: changed false" if canonical else "not canonical: E_FORMAT") + "; formatted text is a fixed point and checks",
             {"check": summary(r) if r["code"] else f"changed={changed}", "fixed_point": fixed, "formatted_checks": summary(chk) if chk else None},
             verdict, note=note, formatted=out["stdout_full"][:1500], result=r)
    return out["stdout_full"]


# ---------------------------------------------------------------- formatter: bracket roles and layout
fmt_case("comparison_vs_generic", H + "fn lt(a: I64, b: I64) -> Bool {\n  return a < b;\n}\n\nfn id<T>(v: T) -> T {\n  return v;\n}\n\ntask main() -> Bool effects [] {\n  let xs: List<List<I64>> = [1];\n  return lt(id<I64>(1), 2) && 1 < 2 && 2 > 1;\n}\n".replace("List<List<I64>> = [1]", "List<I64> = [1]"), True, note="`a < b` spaced, `id<I64>(1)` tight")
fmt_case("nested_generic_type", H + "task main() -> I64 effects [] {\n  let xs: List<List<I64>> = [];\n  return list_len<List<I64>>(xs);\n}\n", True, note="`>>` closes two generics")
nested = fmt_case("nested_list_literal", H + "task main() -> I64 effects [] {\n  let xs: List<List<I64>> = [[1], [2, 3]];\n  return list_len<I64>(xs[1]);\n}\n", True, note="validator's reading of SPEC-v1: brackets are tight; `[[1], [2, 3]]`")
fmt_case("triple_nested_list_literal", H + "task main() -> I64 effects [] {\n  let xs: List<List<List<I64>>> = [[[1]]];\n  return 1;\n}\n", True)
fmt_case("list_of_calls_and_parens", H + "fn f(x: I64) -> I64 {\n  return x;\n}\n\ntask main() -> I64 effects [] {\n  let xs: List<I64> = [f(1), (2), -3, [4][0]];\n  return xs[0];\n}\n", True, note="observation of `[` before `(`, `-`, `[`")
fmt_case("comparison_spaced_from_tight", H + "task main() -> Bool effects [] {\n  return 1<2;\n}\n", False, note="a comparison written tight must be spaced")
fmt_case("generic_from_spaced", H + "fn id<T>(v: T) -> T {\n  return v;\n}\n\ntask main() -> I64 effects [] {\n  return id < I64 > (1);\n}\n", False, note="a generic call written spaced must become tight")
fmt_case("glued_ge_kept", H + "task main() -> I64 effects [] {\n  let xs: List<I64>= [];\n  return list_len<I64>(xs);\n}\n", True, note="SPEC-v1 discloses: `>=` glued is kept as written (two spellings pass --check for this one case)")
fmt_case("unglued_ge_kept", H + "task main() -> I64 effects [] {\n  let xs: List<I64> = [];\n  return list_len<I64>(xs);\n}\n", True)
fmt_case("ge_operator", H + "task main() -> Bool effects [] {\n  return 2 >= 1;\n}\n", True, note="real >= comparison")
fmt_case("unary_minus_literal_and_name", H + "task main(x: I64) -> I64 effects [] {\n  let a: I64 = -1;\n  let b: I64 = 3 - -1;\n  let c: I64 = -x;\n  return c - a + b;\n}\n", True)
fmt_case("unary_minus_paren", H + "task main(x: I64) -> I64 effects [] {\n  return -(x + 1);\n}\n", True, note="SPEC-v1: unary `-`/`!` tight")
fmt_case("unary_minus_call_and_index", H + "fn f(x: I64) -> I64 {\n  return x;\n}\n\ntask main(xs: List<I64>) -> I64 effects [] {\n  return -f(1) + -xs[0];\n}\n", True)
fmt_case("unary_not_paren", H + "task main(b: Bool) -> Bool effects [] {\n  return !(b && true);\n}\n", True, note="SPEC-v1: unary `-`/`!` tight")
fmt_case("unary_not_name_and_call", H + "task main(b: Bool, t: Text) -> Bool effects [] {\n  return !b || !text_contains(t, t);\n}\n", True)
fmt_case("paren_in_binary", H + "task main(a: I64, b: I64) -> I64 effects [] {\n  return (a + b) * (a - b);\n}\n", True)
fmt_case("comments_everywhere", H + "# leading comment\nrecord R { a: I64 }\n\n# before task\ntask main() -> I64 effects [] {\n  # inside block\n  let r: R = R { a: 1 };\n  return match Ok<I64>(r.a) {\n    # before an arm\n    Ok(v) => v,\n    Err(e) => 0\n  };\n}\n", None, note="observation: where comments land")
fmt_case("strings_with_braces", H + 'task main() -> Text effects [] {\n  return text_concat("{ # not a comment ; }", "a < b > c");\n}\n', True, note="lexeme identity: braces and # inside strings")
fmt_case("unicode_text", H + 'task main() -> I64 effects [] {\n  return text_len("🜂 héllo");\n}\n', True)
fmt_case("crlf_line_endings", (H + "task main() -> I64 effects [] {\n  return 1;\n}\n").replace("\n", "\r\n"), False, note="CRLF is not canonical")
fmt_case("trailing_whitespace", H + "task main() -> I64 effects [] {  \n  return 1;\n}\n", False)
fmt_case("no_final_newline", H + "task main() -> I64 effects [] {\n  return 1;\n}", False, note="validator's reading: canonical form ends with one newline")
fmt_case("two_final_newlines", H + "task main() -> I64 effects [] {\n  return 1;\n}\n\n", False)
fmt_case("tabs", H + "task main() -> I64 effects [] {\n\treturn 1;\n}\n", False)
fmt_case("missing_blank_between_decls", H + "fn f() -> I64 {\n  return 1;\n}\ntask main() -> I64 effects [] {\n  return f();\n}\n", False)
fmt_case("no_blank_after_module", "module probe;\ntask main() -> I64 effects [] {\n  return 1;\n}\n", False)
fmt_case("empty_record_literal_and_decl", H + "record Empty {}\n\ntask main() -> I64 effects [] {\n  let e: Empty = Empty {};\n  return 1;\n}\n", True, note="SPEC: `record Empty {}` when empty")
fmt_case("union_nullary_ctor", H + "union U { A(), B(I64) }\n\ntask main() -> I64 effects [] {\n  return match A() {\n    A() => 0,\n    B(n) => n\n  };\n}\n", True)
fmt_case("one_line_if_else", H + "task main(x: I64) -> I64 effects [] {\n  return if x > 0 { return 1; } else { return 0; };\n}\n", False, note="one-line if/else must unfold")
write(S / "fmt_root" / "pkg" / "util.prm", "module pkg.util;\n\nfn one() -> I64 {\n  return 1;\n}\n")
pq = write(S / "fmt_root" / "pkg" / "main.prm", "module pkg.main;\nimport pkg.util;\n\ntask main() -> I64 effects [] {\n  return pkg.util::one();\n}\n")
rq = cli("fmt", str(pq), "--root", str(S / "fmt_root"), "--check", "--json")
R.record("G-fmt", "qualified_names_in_root", "changed false (SPEC-v1 layout: import directly under module, blank line before declarations)", rq["json"].get("changed") if rq["json"] else summary(rq), "PASS" if rq["json"] and rq["json"].get("changed") is False else "FAIL", result=rq)
# malformed inputs to fmt
R.expect("G-fmt", "fmt_empty_file", "E_PARSE", cli("fmt", str(write(S / "fmt/empty.prm", "")), "--check", "--json"))
bad = S / "fmt/bad_utf8.prm"
bad.write_bytes(b"module probe;\n\ntask main() -> I64 effects [] {\n  return 1; # \xff\xfe\n}\n")
rb = cli("fmt", str(bad), "--check", "--json")
R.record("G-fmt", "fmt_invalid_utf8", "a stable diagnostic (E_ENCODING/E_HOST_IO/E_TOKEN), no traceback", (rb["code"], rb["exit"]), "PASS" if rb["code"] and "Traceback" not in rb["stderr"] else "FAIL", result=rb)
R.expect("G-fmt", "fmt_missing_file", {"E_HOST_IO", "E_SOURCE_MISSING"}, cli("fmt", str(S / "fmt/none.prm"), "--check", "--json"))
rx = cli("fmt", str(S / "fmt/comparison_vs_generic.prm"), "--check", "--write")
R.record("G-fmt", "fmt_check_write_exclusive", "argparse exit 2", rx["exit"], "PASS" if rx["exit"] == 2 else "FAIL")
# fmt --write: rewrites to the fixed point; a second --write reports no change; file identical to fmt stdout
pw = write(S / "fmt/write_me.prm", H + "task main() -> I64 effects [] { return 1; }\n")
w1 = cli("fmt", str(pw), "--write", "--json")
w2 = cli("fmt", str(pw), "--write", "--json")
R.record("G-fmt", "fmt_write_then_stable", "first changed true, second changed false", (w1["json"].get("changed") if w1["json"] else summary(w1), w2["json"].get("changed") if w2["json"] else summary(w2)),
         "PASS" if w1["json"] and w2["json"] and w1["json"].get("changed") is True and w2["json"].get("changed") is False else "FAIL")
# fmt --write on a parse error must not touch the file
pbad = write(S / "fmt/write_bad.prm", H + "task main() -> I64 effects [] { return 1 }\n")
before = pbad.read_bytes()
wb = cli("fmt", str(pbad), "--write", "--json")
R.record("G-fmt", "fmt_write_parse_error_leaves_file", "E_PARSE and bytes unchanged", (wb["code"], pbad.read_bytes() == before), "PASS" if wb["code"] == "E_PARSE" and pbad.read_bytes() == before else "FAIL")
# v0.1 grammar through fmt (remembrance.prm is the shipped v0.1 example): still canonical after the rewrite
rv = cli("fmt", "language/examples/remembrance.prm", "--check", "--json")
R.record("G-fmt", "fmt_v01_shipped", "changed false", rv["json"].get("changed") if rv["json"] else summary(rv), "PASS" if rv["json"] and rv["json"].get("changed") is False else "FAIL")
# formatted program evaluates to the same value as the unformatted one
ug = write(S / "fmt/ugly.prm", "module probe;\nfn   f(x:I64)->I64{return x*2;}\ntask main(n:I64)->I64 effects []{let a:I64=f(n);return match Ok<I64>(a){Ok(v)=>v+1,Err(e)=>0};}\n")
ru = cli("run", str(ug), "--inputs", '{"n": 20}', "--json")
fo = cli("fmt", str(ug))
pf = write(S / "fmt/ugly.formatted.prm", fo["stdout_full"])
rf = cli("run", str(pf), "--inputs", '{"n": 20}', "--json")
R.record("G-fmt", "formatted_program_same_value", "41 both", (val(ru), val(rf)), "PASS" if val(ru) == val(rf) == 41 else "FAIL", formatted=fo["stdout_full"])
R.record("G-fmt", "formatted_program_new_closure_hash", "closure hash differs (bytes changed)", (ru["json"].get("closure_hash") != rf["json"].get("closure_hash")) if ru["json"] and rf["json"] else None,
         "PASS" if ru["json"] and rf["json"] and ru["json"].get("closure_hash") != rf["json"].get("closure_hash") else "FAIL")

# ---------------------------------------------------------------- parser: around the repaired rules
def chk(name, src, expected, note=""):
    p = write(S / "parse" / f"{name}.prm", src)
    return R.expect("G-parse", name, expected, cli("check", str(p), "--json"), note=note)


chk("list_only_comma", H + "task main() -> I64 effects [] {\n  let xs: List<I64> = [,];\n  return 0;\n}\n", "E_PARSE")
chk("list_double_comma", H + "task main() -> I64 effects [] {\n  let xs: List<I64> = [1,,2];\n  return 0;\n}\n", "E_PARSE")
chk("list_leading_comma", H + "task main() -> I64 effects [] {\n  let xs: List<I64> = [,1];\n  return 0;\n}\n", "E_PARSE")
chk("empty_list_ok", H + "task main() -> I64 effects [] {\n  let xs: List<I64> = [];\n  return list_len<I64>(xs);\n}\n", "checked")
chk("record_literal_double_comma", H + "record R { a: I64, b: I64 }\n\ntask main() -> I64 effects [] {\n  let r: R = R { a: 1,, b: 2 };\n  return r.a;\n}\n", "E_PARSE")
chk("params_empty_ok", H + "fn f() -> I64 {\n  return 1;\n}\n\ntask main() -> I64 effects [] {\n  return f();\n}\n", "checked")
chk("match_empty_arms", H + "task main() -> I64 effects [] {\n  return match Ok<I64>(1) {};\n}\n", {"E_PARSE", "E_EXHAUSTIVE", "E_MATCH"})
chk("match_single_arm_trailing", H + "task main() -> I64 effects [] {\n  return match true {\n    true => 1,\n  };\n}\n", "E_PARSE")
chk("effects_empty_ok", H + "task main() -> I64 effects [] {\n  return 1;\n}\n", "checked")
chk("effects_double_comma", H + "task main() -> I64 effects [store.read,, store.write] {\n  return 1;\n}\n", "E_PARSE")
chk("neg_space_leading_zero", H + "task main() -> I64 effects [] {\n  return - 007;\n}\n", "E_PARSE")
chk("neg_space_zero", H + "task main() -> I64 effects [] {\n  return - 0;\n}\n", "checked")
chk("double_neg_zero", H + "task main() -> I64 effects [] {\n  return --0;\n}\n", "checked", note="two unary minuses")
chk("zero_zero_tokens", H + "task main() -> I64 effects [] {\n  return 0 0;\n}\n", "E_PARSE")
chk("float_literal", H + "task main() -> I64 effects [] {\n  return 1.5;\n}\n", {"E_PARSE", "E_TOKEN"})
chk("hex_literal", H + "task main() -> I64 effects [] {\n  return 0x10;\n}\n", {"E_PARSE", "E_TOKEN"}, note="`0x10` must not slip through as `0` followed by identifier")
chk("binary_literal", H + "task main() -> I64 effects [] {\n  return 0b1;\n}\n", {"E_PARSE", "E_TOKEN"})
chk("exp_literal", H + "task main() -> I64 effects [] {\n  return 1e3;\n}\n", {"E_PARSE", "E_TOKEN"})
chk("underscore_literal", H + "task main() -> I64 effects [] {\n  return 1_000;\n}\n", {"E_PARSE", "E_TOKEN"})
chk("plus_literal", H + "task main() -> I64 effects [] {\n  return +1;\n}\n", {"E_PARSE", "E_TOKEN"})
chk("i64_min_literal", H + "task main() -> I64 effects [] {\n  return -9223372036854775808;\n}\n", {"checked", "E_OVERFLOW"}, note="observation: whether I64 min is spellable as a literal")
chk("i64_min_plus_zero_digit", H + "task main() -> I64 effects [] {\n  return 09223372036854775807;\n}\n", "E_PARSE", note="leading zero refused before range check")
chk("twenty_digits_leading_zero", H + "task main() -> I64 effects [] {\n  return 00000000000000000009;\n}\n", "E_PARSE")
chk("block_arm_without_return", H + "task main() -> I64 effects [] {\n  return match Ok<I64>(1) {\n    Ok(v) => {\n      let w: I64 = v;\n    },\n    Err(e) => 0\n  };\n}\n", "E_PARSE")
chk("block_arm_two_returns", H + "task main() -> I64 effects [] {\n  return match Ok<I64>(1) {\n    Ok(v) => {\n      return v;\n      return v;\n    },\n    Err(e) => 0\n  };\n}\n", "E_PARSE")
chk("block_as_plain_expression", H + "task main() -> I64 effects [] {\n  return { return 1; };\n}\n", "E_PARSE", note="blocks are not expressions outside arms/if")
chk("if_block_arm_mix", H + "task main(x: I64) -> I64 effects [] {\n  return match Ok<I64>(x) {\n    Ok(v) => {\n      return if v > 0 {\n        return v;\n      } else {\n        return 0;\n      };\n    },\n    Err(e) => 0\n  };\n}\n", "checked")
# the same programs through the native checker: compile --emit-ir then verify (checker parity for accepted forms)
acc = write(S / "parse/accepted.prm", H + "fn f(x: I64) -> I64 {\n  return x;\n}\n\ntask main() -> I64 effects [] {\n  let xs: List<I64> = [1, 2];\n  return match Ok<I64>(xs[0]) {\n    Ok(v) => {\n      let w: I64 = f(v) + -0;\n      return w;\n    },\n    Err(e) => 0\n  };\n}\n")
rc = cli("compile", str(acc), "--output", str(S / "parse/acc-native"), "--no-notices", "--json")
R.expect("G-parse", "accepted_forms_compile", "compiled", rc)
if rc["status"] == "compiled":
    rn = run([str(S / "parse/acc-native")])
    rr = cli("run", str(acc), "--json")
    R.record("G-parse", "accepted_forms_same_value_both_engines", "1 / 1", (val(rn), val(rr)), "PASS" if val(rn) == val(rr) == 1 else "FAIL")

# ---------------------------------------------------------------- lock documents: further edge cases, both engines
N = SCRATCH / "f" / "f3"
BIN = N / "notes-native"
if not BIN.exists():
    N.mkdir(parents=True, exist_ok=True)
    write(N / "notes.prm", notes_src)
    cli("lock", "notes.prm", "--json", cwd=N)
    cli("compile", "notes.prm", "--output", "notes-native", "--no-notices", "--json", cwd=N)
lock = json.loads((N / "primordial.lock").read_text())
bargs = ["--entry", "persist", "--inputs", '{"title":"groceries","body":"milk"}', "--allow", "store.read,store.write,outbox.write"]
LD = S / "lock"
LD.mkdir()
shutil.copy(N / "notes.prm", LD / "notes.prm")
(LD / "st").mkdir()


def canonical(v):
    return json.dumps(v, sort_keys=True, ensure_ascii=True, separators=(",", ":"))


def relock(doc):
    import hashlib
    body = {k: v for k, v in doc.items() if k != "lock_hash"}
    d = dict(body)
    d["lock_hash"] = hashlib.sha256(canonical(body).encode()).hexdigest()
    return d


def both(name, doc_text, expect_native, expect_ref, note=""):
    p = write(LD / f"{name}.lock", doc_text)
    nb = run([str(BIN), *bargs, "--store", f"st/{name}.sqlite", "--run-id", "l-1", "--lock", str(p)], cwd=LD)
    nr = cli("run", "notes.prm", *bargs, "--store", f"st/{name}-ref.sqlite", "--run-id", "l-1", "--lock", str(p), "--json", cwd=LD)
    R.expect("G-lock", f"{name}_native", expect_native, nb, note=note)
    R.expect("G-lock", f"{name}_reference", expect_ref, nr, note=note)
    agree = summary(nb) == summary(nr)
    R.record("G-lock", f"{name}_agree", "same outcome", {"native": (nb["code"], nb["message"], nb["status"]), "ref": (nr["code"], nr["message"], nr["status"])}, "PASS" if agree else "INFO", note=note)
    for f in LD.glob(f"st/{name}*"):
        f.unlink()
    return nb, nr


both("whitespace_reformatted", json.dumps(lock, indent=4, sort_keys=False), "paused", "paused", note="same document, different whitespace/order: hash is over canonical form")
both("unicode_escaped_path_rehashed", canonical(relock({**lock, "entry_path": "nötes.prm"})), {"paused", "E_LOCK_MISMATCH", "E_LOCK_INVALID"}, {"E_LOCK_ENTRY", "E_LOCK_INVALID", "E_LOCK_MISMATCH"},
     note="entry_path is a source-level check: the reference compares it with the entry file, the binary has no file")
both("bytes_float_rehashed", canonical(relock({**lock, "modules": {k: {**v, "bytes": float(v["bytes"])} for k, v in lock["modules"].items()}})), "E_LOCK_INVALID", "E_LOCK_INVALID")
both("bytes_bool_rehashed", canonical(relock({**lock, "modules": {k: {**v, "bytes": True} for k, v in lock["modules"].items()}})), "E_LOCK_INVALID", "E_LOCK_INVALID")
both("bytes_wrong_int_rehashed", canonical(relock({**lock, "modules": {k: {**v, "bytes": v["bytes"] + 1} for k, v in lock["modules"].items()}})), {"paused", "E_LOCK_MISMATCH"}, "E_LOCK_MISMATCH",
     note="module byte count edited and rehashed: the reference re-reads the module; the binary carries no sources (README/SPEC-v1 disclose this)")
both("sha_wrong_rehashed", canonical(relock({**lock, "modules": {k: {**v, "sha256": "a" * 64} for k, v in lock["modules"].items()}})), {"paused", "E_LOCK_MISMATCH"}, "E_LOCK_MISMATCH",
     note="module hash edited and rehashed: same disclosed limit")
both("imports_not_list_rehashed", canonical(relock({**lock, "modules": {k: {**v, "imports": "x"} for k, v in lock["modules"].items()}})), {"paused", "E_LOCK_INVALID", "E_LOCK_MISMATCH"}, {"E_LOCK_INVALID", "E_LOCK_MISMATCH", "paused"}, note="observation: is the imports field type-checked?")
both("semantics_wrong_rehashed", canonical(relock({**lock, "semantics": "primordial-general-0"})), "E_LOCK_SCHEMA", "E_LOCK_SCHEMA")
both("duplicate_key_json", canonical(lock)[:-1] + ',"schema":"primordial-lock-1"}', {"paused", "E_LOCK_INVALID"}, {"paused", "E_LOCK_INVALID"}, note="duplicate JSON key: parsers differ in which value wins; both must refuse or both accept")
both("nan_in_bytes", canonical(lock).replace(f'"bytes":{lock["modules"]["notes"]["bytes"]}', '"bytes":NaN'), "E_LOCK_INVALID", "E_LOCK_INVALID", note="Python json accepts NaN by default; the lock reader must still refuse")
for power in (70, 62, 40):
    nb, nr = both(f"bytes_2pow{power}_rehashed", canonical(relock({**lock, "modules": {k: {**v, "bytes": 2 ** power} for k, v in lock["modules"].items()}})), {"E_LOCK_INVALID", "E_LOCK_MISMATCH", "paused"}, {"E_LOCK_INVALID", "E_LOCK_MISMATCH"},
                  note="a byte count the file cannot have: both engines must answer with a diagnostic, never a traceback")
    R.record("G-lock", f"bytes_2pow{power}_reference_no_traceback", "JSON diagnostic, no Python traceback", {"traceback": "Traceback" in nr["stderr"], "stderr_tail": nr["stderr"][-200:]}, "PASS" if "Traceback" not in nr["stderr"] else "FAIL")
both("bytes_negative_rehashed", canonical(relock({**lock, "modules": {k: {**v, "bytes": -1} for k, v in lock["modules"].items()}})), {"E_LOCK_INVALID", "E_LOCK_MISMATCH", "paused"}, {"E_LOCK_INVALID", "E_LOCK_MISMATCH"})
both("bom_prefixed", "﻿" + canonical(lock), {"paused", "E_LOCK_INVALID"}, {"paused", "E_LOCK_INVALID"}, note="UTF-8 BOM before the JSON")
both("exact_4mib", canonical(lock) + " " * (4 * 1048576 - len(canonical(lock))), "paused", "paused", note="exactly 4 MiB is within the limit")
both("4mib_plus_1", canonical(lock) + " " * (4 * 1048576 - len(canonical(lock)) + 1), "E_LOCK_INVALID", "E_LOCK_INVALID")
# compile --lock with the same tampered documents refuses the build before cargo (reference side only)
for name in ("sha_wrong_rehashed", "semantics_wrong_rehashed"):
    rcl = cli("compile", "notes.prm", "--output", f"never-{name}", "--no-notices", "--lock", f"{name}.lock", "--json", cwd=LD)
    R.expect("G-lock", f"compile_refuses_{name}", {"E_LOCK_MISMATCH", "E_LOCK_SCHEMA"}, rcl)
    R.record("G-lock", f"compile_refuses_{name}_no_output", "no binary", (LD / f"never-{name}").exists(), "PASS" if not (LD / f"never-{name}").exists() else "FAIL")

# ---------------------------------------------------------------- concurrency: two processes mint the same new identity at once
C = S / "conc"
C.mkdir()
shutil.copy(N / "notes.prm", C / "notes.prm")
shutil.copy(N / "primordial.lock", C / "primordial.lock")
for label, cmds in (("native_native", [[str(BIN)], [str(BIN)]]), ("ref_native", [[PY, "-m", "primordial", "run", "notes.prm"], [str(BIN)]]), ("ref_ref", [[PY, "-m", "primordial", "run", "notes.prm"], [PY, "-m", "primordial", "run", "notes.prm"]])):
    store = f"{label}.sqlite"
    procs = [subprocess.Popen([*c, *bargs, "--store", store, "--run-id", "c-1", "--lock", "primordial.lock", "--json"], cwd=str(C), env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for c in cmds]
    outs = [p.communicate(timeout=120) for p in procs]
    codes = [p.returncode for p in procs]
    parsed = []
    for o, e in outs:
        try:
            j = json.loads(o)
        except ValueError:
            j = {"raw": o[-300:], "stderr": e[-300:]}
        parsed.append(j)
    statuses = [j.get("status") for j in parsed]
    diags = [(j.get("diagnostic") or {}).get("code") if isinstance(j.get("diagnostic"), dict) else j.get("code") for j in parsed]
    crash = any("Traceback" in (e or "") for _, e in outs) or "E_NATIVE_PANIC" in diags or "E_INTERNAL" in diags
    # afterwards a single resume must complete and both engines must agree on the result
    after_n = run([str(BIN), *bargs, "--store", store, "--run-id", "c-1"], cwd=C)
    after_r = cli("run", "notes.prm", *bargs, "--store", store, "--run-id", "c-1", "--json", cwd=C)
    ok = not crash and all(s in ("paused", "complete", "error") for s in statuses) and after_r["status"] == "complete" and after_n["status"] == "complete" and val(after_n) == val(after_r)
    R.record("G-conc", f"concurrent_mint_{label}", "no crash/panic; each process ends paused, complete or with a diagnostic; a later resume completes identically on both engines",
             {"statuses": statuses, "codes": diags, "exits": codes, "after_native": summary(after_n), "after_ref": summary(after_r), "same_result": val(after_n) == val(after_r)},
             "PASS" if ok else "FAIL", stderr=[tilde(e[-300:]) for _, e in outs])
# concurrency against the refusal path: two lock-less processes on a fresh store must both refuse and create nothing
procs = [subprocess.Popen([str(BIN), *bargs, "--store", "nolock.sqlite", "--run-id", "n-1", "--json"], cwd=str(C), env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(2)]
outs = [p.communicate(timeout=60)[0] for p in procs]
codes = []
for o in outs:
    try:
        codes.append(json.loads(o)["diagnostic"]["code"])
    except Exception:
        codes.append(o[-200:])
R.record("G-conc", "concurrent_refusal_no_store", "both E_LOCK_REQUIRED, no nolock.sqlite", {"codes": codes, "file": (C / "nolock.sqlite").exists()}, "PASS" if codes == ["E_LOCK_REQUIRED"] * 2 and not (C / "nolock.sqlite").exists() else "FAIL")

# ---------------------------------------------------------------- duplicated configuration paths across engines
D = S / "dup"
D.mkdir()
shutil.copy(N / "notes.prm", D / "notes.prm")
shutil.copy(N / "primordial.lock", D / "primordial.lock")
write(D / "caps.json", json.dumps({"grants": {"store.read": ["default"], "store.write": ["default"], "outbox.write": ["default"]}}))
write(D / "in.json", '{"title":"groceries","body":"milk"}')
pairs = {
    "allow_and_capabilities": ["--entry", "persist", "--inputs", '{"title":"a","body":"b"}', "--allow", "store.read", "--capabilities", "caps.json", "--store", "d.sqlite", "--run-id", "d-1", "--lock", "primordial.lock"],
    "inputs_and_input_file": ["--entry", "persist", "--inputs", '{"title":"a","body":"b"}', "--input-file", "in.json", "--allow", "store.read,store.write,outbox.write", "--store", "d.sqlite", "--run-id", "d-2", "--lock", "primordial.lock"],
    "store_without_run_id": ["--entry", "persist", "--inputs", '{"title":"a","body":"b"}', "--allow", "store.read", "--store", "d.sqlite", "--lock", "primordial.lock"],
    "run_id_without_store": ["--entry", "persist", "--inputs", '{"title":"a","body":"b"}', "--allow", "store.read", "--run-id", "d-3", "--lock", "primordial.lock"],
    "lock_without_store_pure": ["--inputs", '{"title":"a","body":"b"}', "--lock", "primordial.lock"],
    "input_file_via_capabilities_file_grants": ["--entry", "persist", "--input-file", "in.json", "--capabilities", "caps.json", "--store", "e.sqlite", "--run-id", "e-1", "--lock", "primordial.lock"],
}
for name, args in pairs.items():
    nb = run([str(BIN), *args], cwd=D)
    nr = cli("run", "notes.prm", *[a.replace("e.sqlite", "e-ref.sqlite") for a in args], "--json", cwd=D)
    if summary(nb) == summary(nr):
        verdict, exp = "PASS", "both engines: same code or same status"
    elif nr["exit"] == 2 and nb["code"] == "E_ARGUMENT":
        verdict, exp = "INFO", "reference argparse usage error (exit 2) vs binary E_ARGUMENT: the argparse class README discloses for unknown options, not named for this pair"
    else:
        verdict, exp = "FAIL", "both engines: same code or same status"
    R.record("G-dup", name, exp, {"native": (nb["code"], nb["message"], nb["status"], nb["exit"]), "ref": (nr["code"], nr["message"], nr["status"], nr["exit"], nr["stderr"][-160:])}, verdict)
R.record("G-dup", "no_store_from_config_errors", "d.sqlite absent", (D / "d.sqlite").exists(), "PASS" if not (D / "d.sqlite").exists() else "FAIL")
# --json on the binary changes nothing (README); on the reference it toggles indentation only for JSON-always commands
nj1 = run([str(BIN), "--inputs", '{"title":"a","body":"b"}'], cwd=D)
nj2 = run([str(BIN), "--inputs", '{"title":"a","body":"b"}', "--json"], cwd=D)
R.record("G-dup", "binary_json_flag_noop", "identical stdout", nj1["stdout_full"] == nj2["stdout_full"], "PASS" if nj1["stdout_full"] == nj2["stdout_full"] else "FAIL")
rj1 = cli("check", "notes.prm", cwd=D)
rj2 = cli("check", "notes.prm", "--json", cwd=D)
R.record("G-dup", "reference_json_flag_meaning_on_check", "observation: both outputs are JSON; --json changes indentation only (S3 from r1)", {"plain_is_json": rj1["json"] is not None, "same_value": rj1["json"] == rj2["json"], "byte_identical": rj1["stdout_full"] == rj2["stdout_full"]}, "INFO")
rt1 = cli("trace", "--store", str(N / "native/n.sqlite"), "--run-id", "native-1")
rt2 = cli("trace", "--store", str(N / "native/n.sqlite"), "--run-id", "native-1", "--json")
R.record("G-dup", "reference_json_flag_meaning_on_trace", "observation: text without --json, JSON with it", {"plain_is_json": rt1["json"] is not None, "json_is_json": rt2["json"] is not None}, "INFO")
# unknown option: argparse exit 2 vs binary E_ARGUMENT (disclosed in README)
ru = cli("run", "notes.prm", "--inputs", '{"title":"a","body":"b"}', "--bogus", cwd=D)
nu = run([str(BIN), "--inputs", '{"title":"a","body":"b"}', "--bogus"], cwd=D)
R.record("G-dup", "unknown_option_both_engines", "reference exit 2 (argparse), binary E_ARGUMENT exit 1: disclosed in README", {"ref_exit": ru["exit"], "native": (nu["code"], nu["message"], nu["exit"])},
         "PASS" if ru["exit"] == 2 and nu["code"] == "E_ARGUMENT" and "README" and "an unknown option is `E_ARGUMENT`" in README else "FAIL")

# ---------------------------------------------------------------- registry, dead code, stray files, catalog
reg_path = REPO / "language/design/editor/diagnostic-codes.json"
regdoc = json.loads(reg_path.read_text())
R.record("G-surface", "registry_valid_sorted_154", "valid JSON, 154 codes, sorted", {"count": len(regdoc["codes"]), "sorted": list(regdoc["codes"]) == sorted(regdoc["codes"])}, "PASS" if len(regdoc["codes"]) == 154 and list(regdoc["codes"]) == sorted(regdoc["codes"]) else "FAIL")
lock_rs = (REPO / "language/primordial/native_src/src/lock.rs").read_text()
lock_codes = sorted(set(re.findall(r"\bE_[A-Z_]+\b", lock_rs)))
R.record("G-surface", "lock_rs_codes_registered", "every E_* in lock.rs registered", {"codes": lock_codes, "unregistered": [c for c in lock_codes if c not in regdoc["codes"]]}, "PASS" if all(c in regdoc["codes"] for c in lock_codes) else "FAIL")
src_all = "\n".join(p.read_text() for p in (REPO / "language/primordial").rglob("*.py")) + "\n".join(p.read_text() for p in (REPO / "language/primordial/native_src/src").rglob("*.rs"))
R.record("G-surface", "E_NATIVE_UNAVAILABLE_still_never_emitted", "observation (r1 S7)", "E_NATIVE_UNAVAILABLE" in src_all, "INFO")
tests_all = "\n".join(p.read_text() for p in (REPO / "language/tests").rglob("*.py"))
R.record("G-surface", "admit_url_still_unreferenced", "observation (r1 S7)", {"in_product_outside_def": len(re.findall(r"\badmit_url\b", src_all)), "in_tests": len(re.findall(r"\badmit_url\b", tests_all))}, "INFO")
R.record("G-surface", "stray_orig_file", "observation: language/primordial/__main__.py.orig (another lane's patch artefact, named in the repair receipt)", (REPO / "language/primordial/__main__.py.orig").exists(), "INFO")
cat = (REPO / "ops/surface-catalog.md").read_text()
R.record("G-surface", "catalog_documented_commands_claim", "catalog says fmt/trace/lock/contract/reconciliation 'have documented commands'; README now names them", {"reconcile_in_readme": "primordial reconcile" in README, "contract_prove_in_readme": "prove" in README, "fmt_in_readme": "primordial fmt" in README}, "PASS" if "primordial reconcile" in README and "primordial fmt" in README else "FAIL")
# cargo check: warnings would be dead Rust code
# CARGO_TARGET_DIR must point outside the crate: a `target/` inside native_src holds generated `.rs` files that
# native_backend.runtime_hash counts and the staging copy ignores, which makes every later `compile` fail
# E_NATIVE_RESOURCES (observed in this session's first run of this probe; see report.md).
cc = run(["cargo", "check", "--offline", "--locked", "--all-targets"], cwd=REPO / "language/primordial/native_src", timeout=900,
         env=dict(ENV, CARGO_TARGET_DIR=str(SCRATCH / "cargo-target")))
warnings = len(re.findall(r"^warning:", cc["stderr"], re.M))
(OUT / "logs/cargo-check.log").write_text(cc["stderr"] + cc["stdout"])
R.record("G-surface", "cargo_check_warnings", "0 warnings, exit 0", {"exit": cc["exit"], "warnings": warnings}, "PASS" if cc["exit"] == 0 and warnings == 0 else "FAIL")
# diagnostic-codes registry kinds for the five lock codes + E_FORMAT*
R.record("G-surface", "lock_and_format_codes_kinds", "observation", {c: regdoc["codes"].get(c) for c in ("E_LOCK_REQUIRED", "E_LOCK_MISMATCH", "E_LOCK_MISSING", "E_LOCK_INVALID", "E_LOCK_SCHEMA", "E_FORMAT", "E_FORMAT_INTERNAL", "E_PARSE")}, "INFO")

print(json.dumps(R.counts()))
