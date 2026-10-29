# SPDX-License-Identifier: Apache-2.0
"""bench_scrutiny_r2_iter1_revalidation_r2 (copied from validation/bench_scrutiny_r2_iter1_revalidation_r1/probes/core_parity.py, unchanged logic; only this docstring line differs): adversarial reference/native parity — checked I64 boundaries, truncated division and
remainder, division by zero, list bounds, non-ASCII text (comparison, split, join, contains, parse_i64), host
input encoding, 16 Mi text / 1 000 000 list limits at the exact edge, and the runtime value-nesting edge (depth 128)
that the new scalar_list_valid fast path touches. Every outcome is computed independently in `expect` where it is
a plain fact and recorded for the reader; agreement of the two engines is the verdict.
Usage: python3 core_parity.py <results.json>"""
import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import *
out = sys.argv[1]; records = []; notes = {}
MAX, MIN = 2**63 - 1, -(2**63)
def inputs(d): return ["--inputs", json.dumps(d, ensure_ascii=False)]
def input_file(name, text_or_bytes):
    p = SCRATCH / "inputs" / name; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text_or_bytes if isinstance(text_or_bytes, bytes) else text_or_bytes.encode("utf-8")); return ["--input-file", str(p)]
bins = {}
for name in ("arith", "bounds", "text", "limits"):
    prm = PROGRAMS / (name + ".prm"); b, receipt, rc = compile_native(prm, name)
    notes["compile_" + name] = {"status": receipt.get("status") if receipt else None, "binary_sha256": receipt.get("binary_sha256") if receipt else None, "exit": rc}
    bins[name] = (prm, b)
    print("compiled", name, notes["compile_" + name], flush=True)

# --- arith: checked I64 at the boundaries; truncated / and %; division by zero; negation of MIN
A = bins["arith"]
arith_cases = [
    ("add-max-plus-1", 0, MAX, 1, "E_OVERFLOW"), ("add-max-exact", 0, MAX - 1, 1, MAX), ("add-min-minus-1", 0, MIN, -1, "E_OVERFLOW"),
    ("sub-min-minus-1", 1, MIN, 1, "E_OVERFLOW"), ("sub-min-exact", 1, MIN + 1, 1, MIN), ("sub-max-plus", 1, MAX, -1, "E_OVERFLOW"),
    ("mul-overflow", 2, MAX, 2, "E_OVERFLOW"), ("mul-min-neg1", 2, MIN, -1, "E_OVERFLOW"), ("mul-exact", 2, 3037000499, 3037000499, 3037000499 * 3037000499),
    ("mul-exact-neg", 2, MIN // 2, 2, MIN), ("div-by-zero", 3, 1, 0, "E_DIV_ZERO"), ("rem-by-zero", 4, 1, 0, "E_DIV_ZERO"),
    ("div-min-neg1", 3, MIN, -1, "E_OVERFLOW"), ("rem-min-neg1", 4, MIN, -1, "E_OVERFLOW"),
    ("div-trunc-neg-pos", 3, -7, 2, -3), ("rem-trunc-neg-pos", 4, -7, 2, -1), ("div-trunc-pos-neg", 3, 7, -2, -3), ("rem-trunc-pos-neg", 4, 7, -2, 1),
    ("div-trunc-neg-neg", 3, -7, -2, 3), ("rem-trunc-neg-neg", 4, -7, -2, -1), ("div-min-by-2", 3, MIN, 2, MIN // 2), ("rem-min-by-3", 4, MIN, 3, -2),
    ("div-max-by-neg1", 3, MAX, -1, -MAX), ("rem-zero-by-neg", 4, 0, -5, 0),
    ("neg-min", 5, MIN, 0, "E_OVERFLOW"), ("neg-max", 5, MAX, 0, -MAX), ("neg-zero", 5, 0, 0, 0),
]
for cid, op, a, b, expect in arith_cases:
    rec = compare("arith-" + cid, A[0], A[1], inputs({"op": op, "a": a, "b": b}), note={"expect": expect}); records.append(rec)
for cid, a, b in [("cmp-eq", 5, 5), ("cmp-lt", MIN, MAX), ("cmp-gt", MAX, MIN), ("cmp-neg", -1, 0)]:
    records.append(compare("arith-" + cid, A[0], A[1], inputs({"a": a, "b": b}) + ["--entry", "cmp"]))
# malformed numbers at the host boundary (must be the same refusal in both engines)
for cid, raw in [("input-i64-too-big", '{"op":0,"a":9223372036854775808,"b":0}'), ("input-i64-too-small", '{"op":0,"a":-9223372036854775809,"b":0}'),
                 ("input-float", '{"op":0,"a":1.0,"b":0}'), ("input-nan", '{"op":0,"a":NaN,"b":0}'), ("input-bool-for-i64", '{"op":0,"a":true,"b":0}'),
                 ("input-missing-key", '{"op":0,"a":1}'), ("input-extra-key", '{"op":0,"a":1,"b":2,"c":3}'), ("input-duplicate-key", '{"op":0,"a":1,"b":2,"b":3}'),
                 ("input-exp-notation", '{"op":0,"a":1e2,"b":0}'), ("input-leading-zero", '{"op":0,"a":01,"b":0}')]:
    records.append(compare("arith-" + cid, A[0], A[1], input_file(cid + ".json", raw)))

# --- bounds
B = bins["bounds"]
xs = [10, 20, 30]
for cid, i in [("idx-neg1", -1), ("idx-0", 0), ("idx-last", 2), ("idx-len", 3), ("idx-huge", 2**62), ("idx-min", MIN), ("idx-max", MAX)]:
    records.append(compare("bounds-" + cid, B[0], B[1], inputs({"xs": xs, "i": i})))
    records.append(compare("bounds-get-" + cid, B[0], B[1], inputs({"xs": xs, "i": i}) + ["--entry", "get"]))
records.append(compare("bounds-empty-0", B[0], B[1], inputs({"xs": [], "i": 0})))
records.append(compare("bounds-get-empty-0", B[0], B[1], inputs({"xs": [], "i": 0}) + ["--entry", "get"]))
for cid, i, j in [("nested-ok", 1, 1), ("nested-inner-oob", 1, 2), ("nested-outer-oob", 2, 0), ("nested-inner-neg", 0, -1)]:
    records.append(compare("bounds-" + cid, B[0], B[1], inputs({"xss": [[1, 2], [3, 4]], "i": i, "j": j}) + ["--entry", "nested"]))

# --- text: non-ASCII orderings, separators, parse_i64, encoding of the host input
T = bins["text"]
text_cases = [
    ("e-acute-vs-z", "é", "z", ","), ("z-vs-e-acute", "z", "é", ","), ("ffff-vs-10000", "￿", "\U00010000", "x"), ("10000-vs-ffff", "\U00010000", "￿", "x"),
    ("nfc-vs-nfd", "é", "é", "e"), ("nul-suffix", "a", "a\u0000", "a"), ("prefix", "ab", "abc", "b"), ("empty-both", "", "", "-"),
    ("cjk-split", "東京,京都,,日本語", "東京", ","), ("emoji-sep", "a\U0001f600b\U0001f600", "a\U0001f600b\U0001f600", "\U0001f600"),
    ("multiscalar-sep", "xéyéz", "é", "é"), ("combining-sep", "aéb", "é", "é"), ("sep-is-whole", "abc", "abc", "abc"), ("sep-longer-than-text", "ab", "abcd", "abcd"),
    ("greek", "Ωμέγα λόγος", "Ωμέγα", " "), ("bidi", "אב ג", "א", " "), ("surrogate-pair-sep", "\U0001f600\U0001f601\U0001f600", "\U0001f601", "\U0001f601"),
    ("overlapping-sep", "aaaa", "aa", "aa"), ("tab-newline", "a\tb\nc", "b", "\n"), ("control-chars", "\u0001\u001f\u007f", "\u0080", "\u001f"),
    ("case", "A", "a", "A"), ("upper-plane", "\U0010ffff", "\U0010fffe", "\U0010fffe"),
]
for cid, a, b, sep in text_cases:
    records.append(compare("text-" + cid, T[0], T[1], inputs({"a": a, "b": b, "sep": sep})))
records.append(compare("text-empty-sep", T[0], T[1], inputs({"a": "abc", "b": "x", "sep": ""}), note={"expect": "E_ARGUMENT"}))
for cid, t in [("p-ok", "123"), ("p-neg", "-123"), ("p-zero", "0"), ("p-neg-zero", "-0"), ("p-leading-zero", "007"), ("p-plus", "+1"), ("p-max", str(MAX)), ("p-min", str(MIN)),
               ("p-max-plus", str(MAX + 1)), ("p-min-minus", str(MIN - 1)), ("p-21-digits", "1" * 21), ("p-20-digits", "1" * 20), ("p-arabic-indic", "١٢٣"),
               ("p-fullwidth", "１２"), ("p-space", " 1"), ("p-trailing-newline", "1\n"), ("p-empty", ""), ("p-minus-only", "-"), ("p-underscore", "1_000")]:
    records.append(compare("text-" + cid, T[0], T[1], inputs({"t": t}) + ["--entry", "parse"]))
for cid, n in [("r-min", MIN), ("r-max", MAX), ("r-zero", 0), ("r-neg", -42)]:
    records.append(compare("text-" + cid, T[0], T[1], inputs({"n": n}) + ["--entry", "render"]))
# host input encoding: invalid UTF-8, lone surrogate escapes, overlong, BOM, NUL byte
for cid, raw in [("invalid-utf8", b'{"a":"\xff\xfe","b":"x","sep":","}'), ("overlong-utf8", b'{"a":"\xc0\xaf","b":"x","sep":","}'), ("lone-high-surrogate", b'{"a":"\\ud800","b":"x","sep":","}'),
                 ("lone-low-surrogate", b'{"a":"\\udc00","b":"x","sep":","}'), ("valid-surrogate-pair-escape", b'{"a":"\\ud83d\\ude00","b":"x","sep":","}'), ("bom-prefixed", b'\xef\xbb\xbf{"a":"a","b":"x","sep":","}'),
                 ("raw-nul-in-string", b'{"a":"a\x00b","b":"x","sep":","}'), ("escaped-nul", b'{"a":"a\\u0000b","b":"\\u0000","sep":"\\u0000"}'), ("utf16-file", '{"a":"a","b":"x","sep":","}'.encode("utf-16")),
                 ("truncated-json", b'{"a":"a","b":"x"'), ("empty-file", b""), ("array-not-object", b'[1,2]')]:
    records.append(compare("text-" + cid, T[0], T[1], input_file(cid + ".json", raw)))

# --- limits at the exact edge (byte-first fast paths in text_concat / text_join; split and list bounds)
L = bins["limits"]
MI = 16 * 1048576
lim = [
    ("concat-a24-plus-empty", "concat_limit", {"seed": "a", "k": 24, "extra": ""}, MI), ("concat-a24-plus-x", "concat_limit", {"seed": "a", "k": 24, "extra": "x"}, "E_VALUE_LIMIT allocation"),
    ("concat-eacute23-plus-empty", "concat_limit", {"seed": "é", "k": 23, "extra": ""}, 8 * 1048576), ("concat-eacute24-plus-empty", "concat_limit", {"seed": "é", "k": 24, "extra": ""}, "E_VALUE_LIMIT Text exceeds16MiB (result)"),
    ("concat-eacute23-a23", "concat2", {"s1": "é", "k1": 23, "s2": "a", "k2": 23}, "E_VALUE_LIMIT Text exceeds16MiB (result, 24 MiB bytes, 16Mi scalars)"),
    ("concat-eacute23-a22", "concat2", {"s1": "é", "k1": 23, "s2": "a", "k2": 22}, "E_VALUE_LIMIT Text exceeds16MiB (20 MiB bytes)"),
    ("concat-a23-a23", "concat2", {"s1": "a", "k1": 23, "s2": "a", "k2": 23}, MI), ("concat-a23-a23-plus", "concat2", {"s1": "a", "k1": 23, "s2": "ab", "k2": 23}, "E_VALUE_LIMIT allocation"),
    ("join-a23-empty-sep", "join_limit", {"seed": "a", "k": 23, "sep": ""}, MI), ("join-a23-sep-x", "join_limit", {"seed": "a", "k": 23, "sep": "x"}, "E_VALUE_LIMIT Joined"),
    ("join-eacute22-empty", "join_limit", {"seed": "é", "k": 22, "sep": ""}, 8 * 1048576), ("join-eacute23-empty", "join_limit", {"seed": "é", "k": 23, "sep": ""}, "E_VALUE_LIMIT Text exceeds16MiB (result)"),
    ("join-eacute22-sep-eacute", "join_limit", {"seed": "é", "k": 22, "sep": "é"}, 8 * 1048576 + 1),
    ("split-999999-commas", "split_limit", {"t": "," * 999999, "sep": ","}, 1000000), ("split-1000000-commas", "split_limit", {"t": "," * 1000000, "sep": ","}, "E_VALUE_LIMIT Split"),
    ("split-multiscalar-999999", "split_limit", {"t": "é" * 999999, "sep": "é"}, 1000000), ("split-multiscalar-1000000", "split_limit", {"t": "é" * 1000000, "sep": "é"}, "E_VALUE_LIMIT Split"),
    ("concat-lists-exact", "concat_lists", {"xs": [1] * 999999, "ys": [2]}, 1000000), ("concat-lists-over", "concat_lists", {"xs": [1] * 1000000, "ys": [2]}, "E_VALUE_LIMIT List"),
    ("concat-lists-over-input", "concat_lists", {"xs": [1] * 1000001, "ys": []}, "E_VALUE_LIMIT at input"),
    ("push-exact", "push", {"xs": [1] * 999999, "y": 2}, 1000000), ("push-over", "push", {"xs": [1] * 1000000, "y": 2}, "E_VALUE_LIMIT List"),
]
for cid, entry, inp, expect in lim:
    args = input_file("lim-" + cid + ".json", json.dumps(inp, ensure_ascii=False)) + ["--entry", entry, "--fuel", "100000000"]
    rec = compare("limits-" + cid, L[0], L[1], args, timeout=900, note={"expect": expect}); records.append(rec)
    print(cid, "equal" if rec["equal"] else "UNEQUAL", rec["reference"]["seconds"], rec["native"]["seconds"], (rec["native"]["normalized"] or "")[:160], flush=True)

# --- runtime value nesting at the 128 edge: the native fast path validates a list of scalars in one pass and must
# refuse exactly where the reference's recursion does. A record field annotation List^k<I64> keeps every type
# annotation within the checker's bound while the runtime value nests k+1 (record) or k+2 (inside Outcome/List).
def nested_type(k): return "List<" * k + "I64" + ">" * k
def nested_value(k, leaf=[1, 2]):
    v = leaf
    for _ in range(k - 1): v = [v]
    return v
for k in (120, 125, 126, 127, 128, 129):
    src = ("module nest%d;\nrecord R { xs: %s }\n" % (k, nested_type(k)) +
           "task main(r: R) -> Outcome<R> effects [] { return list_get<R>([r], 0); }\n" +
           "task cat(r: R) -> List<R> effects [] { return list_concat<R>([r], [r]); }\n" +
           "task plain(r: R) -> R effects [] { return r; }\n" +
           "task inner(r: R) -> I64 effects [] { return list_len<%s>(r.xs); }\n" % nested_type(k - 1))
    prm = PROGRAMS / ("nest%d.prm" % k); prm.write_text(src)
    rc, chk, err = check(prm)
    notes["nest%d_check" % k] = {"exit": rc, "status": (chk or {}).get("status"), "code": ((chk or {}).get("diagnostic") or {}).get("code"), "message": ((chk or {}).get("diagnostic") or {}).get("message")}
    print("nest", k, notes["nest%d_check" % k], flush=True)
    if rc != 0: continue
    b, receipt, crc = compile_native(prm, "nest%d" % k)
    notes["nest%d_compile" % k] = {"status": (receipt or {}).get("status"), "code": ((receipt or {}).get("diagnostic") or {}).get("code"), "exit": crc}
    print("nest", k, "compile", notes["nest%d_compile" % k], flush=True)
    if (receipt or {}).get("status") != "compiled": continue
    val = {"$type": "nest%d::R" % k, "fields": {"xs": nested_value(k)}}
    for entry in ("plain", "inner", "main", "cat"):
        rec = compare("nest%d-%s" % (k, entry), prm, b, input_file("nest%d.json" % k, json.dumps({"r": val})) + ["--entry", entry], note={"value_nesting": "record at 0, innermost list at depth %d, scalars at depth %d (+1 inside Outcome/List)" % (k, k + 1)})
        records.append(rec); print("  ", rec["id"], "equal" if rec["equal"] else "UNEQUAL", (rec["reference"]["normalized"] or "")[:140], "|", (rec["native"]["normalized"] or "")[:140], flush=True)
summary = write_results(out, records, {"notes": notes})
print(json.dumps(summary, indent=1, default=str))
