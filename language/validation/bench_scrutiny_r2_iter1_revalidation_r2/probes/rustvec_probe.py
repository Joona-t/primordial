# SPDX-License-Identifier: Apache-2.0
"""bench_scrutiny_r2_iter1_revalidation_r1: the repair's `rust_vec` emitter change (every `Vec` rendered as
`Vec::from([..])` / `Vec::new()`, six former `vec!` sites: types, inline generic type arguments, list literals, union
payloads, static tables). Programs exercising each site through the shipped `compile`, compared with the reference:
empty and nested-empty list literals, zero-payload and multi-payload union variants, inline generic type arguments of
nested list types, a 128-deep list literal with two elements per level, and source nesting near the parser bound 256
(parentheses, unary minus, nested if, nested calls) to find any rustc acceptance bound the generated code still has.
Usage: python3 rustvec_probe.py <results.json>"""
import json, pathlib, sys, hashlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import *
out = sys.argv[1]; records = []; notes = {}
def lit2(k):  # k-deep list literal, two elements per level (deep branch + empty list)
    s = "[1, 2]"
    for _ in range(k - 1): s = "[" + s + ", []]"
    return s
def deep_type(k, leaf="I64"): return "List<" * k + leaf + ">" * k
RV = """module rv;

union Shape { Circle(I64), Rect(I64, I64), Empty() }
union Wrap { Many(List<List<I64>>, Text, Bool), Nothing() }
record Pair { a: List<I64>, b: List<List<Text>> }

fn area(s: Shape) -> I64 { return match s { Circle(r) => r * r * 3, Rect(w, h) => w * h, Empty() => 0 }; }
fn un(w: Wrap) -> I64 { return match w { Many(xs, t, b) => list_len<List<I64>>(xs) + text_len(t) + (if b { return 1; } else { return 0; }), Nothing() => -1 }; }
fn leaf(n: I64) -> I64 { return n; }

task e0() -> List<I64> effects [] { return []; }
task e1() -> List<List<I64>> effects [] { return [[], [1], []]; }
task e2() -> List<List<List<Text>>> effects [] { return [[[], ["a", "é"]], []]; }
task shapes() -> List<I64> effects [] { return [area(Empty()), area(Circle(3)), area(Rect(2, 5)), area(Rect(-2, 5))]; }
task wraps(t: Text) -> List<I64> effects [] { return [un(Nothing()), un(Many([[], [1, 2]], t, true)), un(Many([], "", false))]; }
task pair(p: Pair) -> I64 effects [] { return list_len<I64>(p.a) + list_len<List<Text>>(p.b); }
task inline() -> I64 effects [] { return list_len<List<List<I64>>>([[[1]], [], [[], [2, 3]]]) + list_len<List<Text>>(list_concat<List<Text>>([[], ["x"]], [["y", "z"]])); }
task getnest() -> Outcome<List<List<I64>>> effects [] { return list_get<List<List<I64>>>([[[1, 2], []], [[]]], 1); }
task getout() -> Outcome<List<List<I64>>> effects [] { return list_get<List<List<I64>>>([[[1, 2], []], [[]]], 2); }
task lit128() -> %s effects [] { return %s; }
task lit127() -> %s effects [] { return %s; }
task overflow(n: I64) -> I64 effects [] { return area(Rect(n, 2)); }
""" % (deep_type(128), lit2(128), deep_type(127), lit2(127))
prm = PROGRAMS / "rv.prm"; prm.write_text(RV)
rc, chk, err = check(prm); notes["rv_check"] = {"exit": rc, "status": (chk or {}).get("status"), "diag": (chk or {}).get("diagnostic")}
print("rv check", notes["rv_check"], flush=True)
b, receipt, crc = compile_native(prm, "rv")
notes["rv_compile"] = {"status": (receipt or {}).get("status"), "exit": crc, "binary_sha256": (receipt or {}).get("binary_sha256"), "diag": (receipt or {}).get("diagnostic")}
print("rv compile", json.dumps(notes["rv_compile"])[:300], flush=True)
MAX = 2**63 - 1; MIN = -2**63
if (receipt or {}).get("status") == "compiled":
    def inp(d): return ["--inputs", json.dumps(d, ensure_ascii=False)]
    pair = {"$type": "rv::Pair", "fields": {"a": [], "b": [[], ["a"], []]}}
    for cid, entry, args in [("e0", "e0", []), ("e1", "e1", []), ("e2", "e2", []), ("shapes", "shapes", []), ("wraps", "wraps", inp({"t": "é\U0001f600"})), ("wraps-empty", "wraps", inp({"t": ""})),
                             ("pair", "pair", inp({"p": pair})), ("inline", "inline", []), ("getnest", "getnest", []), ("getout", "getout", []), ("lit128", "lit128", []), ("lit127", "lit127", []),
                             ("overflow-max", "overflow", inp({"n": MAX})), ("overflow-half", "overflow", inp({"n": MAX // 2 + 1})), ("overflow-exact", "overflow", inp({"n": MAX // 2})), ("overflow-min", "overflow", inp({"n": MIN})), ("overflow-min-half", "overflow", inp({"n": MIN // 2}))]:
        rec = compare("rv-" + cid, prm, b, args + ["--entry", entry]); records.append(rec)
        print("  ", rec["id"], "equal" if rec["equal"] else "UNEQUAL", (rec["reference"]["normalized"] or "")[:120], "|", (rec["native"]["normalized"] or "")[:120], flush=True)
# source nesting near the parser bound 256: each shape at several depths; check, compile, run on both engines
def parens(n): return "(" * n + "1" + ")" * n
def negs(n): return "-" * n + "(1)" if False else "-(" * n + "1" + ")" * n
def calls(n): return "leaf(" * n + "1" + ")" * n
def ifs(n):
    s = "1"
    for _ in range(n): s = "if true { return %s; } else { return 0; }" % s
    return s
def lists_sum(n):  # nested list literal reduced by list_len: keeps type nesting <= 128 but source nesting high via calls
    return "list_len<I64>(" * 0 + "leaf(" * n + "1" + ")" * n
for shape, gen in (("parens", parens), ("negs", negs), ("calls", calls), ("ifs", ifs)):
    for n in (60, 120, 200, 250, 253, 254, 255, 256, 257):
        name = "sn_%s_%d" % (shape, n)
        src = "module %s;\nfn leaf(n: I64) -> I64 { return n; }\ntask main() -> I64 effects [] { return %s; }\n" % (name, gen(n))
        p = PROGRAMS / (name + ".prm"); p.write_text(src)
        rc, chk, err = check(p); diag = (chk or {}).get("diagnostic") or {}
        entry = {"check_exit": rc, "check_status": (chk or {}).get("status"), "check_code": diag.get("code"), "check_message": diag.get("message")}
        if rc == 0:
            bb, rcpt, crc = compile_native(p, name)
            entry["compile_status"] = (rcpt or {}).get("status"); entry["compile_code"] = ((rcpt or {}).get("diagnostic") or {}).get("code"); entry["compile_message"] = (((rcpt or {}).get("diagnostic") or {}).get("message") or "")[:300]
            if entry["compile_status"] == "compiled":
                rec = compare(name, p, bb, ["--entry", "main"]); records.append(rec); entry["run_equal"] = rec["equal"]; entry["reference"] = (rec["reference"]["normalized"] or "")[:160]; entry["native"] = (rec["native"]["normalized"] or "")[:160]
        notes[name] = entry; print(name, json.dumps(entry)[:400], flush=True)
summary = write_results(out, records, {"notes": notes}); print(json.dumps(summary, indent=1, default=str)[:3000])
