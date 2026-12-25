# SPDX-License-Identifier: Apache-2.0
"""boundary_revalidation_r3: build every probe file from scratch with sizes asserted, two probe programs, their native binaries and lockfiles.

Usage: python3 build_probe_files.py <probe dir> <language dir> <python for compile/lock>
Writes manifest.json (sizes, expected outcomes computed here, not read from any receipt).
"""
import json, os, pathlib, subprocess, sys
d = pathlib.Path(sys.argv[1]); lang = pathlib.Path(sys.argv[2]); py = sys.argv[3]
d.mkdir(parents=True, exist_ok=True)
MIB16 = 16 * 1048576
def w(name, data):
    p = d / name
    p.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8")); return p.stat().st_size
sizes, expected = {}, {}
def text_payload(total_bytes, ch=b"a"):
    body = total_bytes - len(b'{"x":""}')
    return b'{"x":"' + ch * body + b'"}'
# --- the 16 MiB boundary (ASCII: value = bytes - 8 code points)
for name, n in (("under16.json", MIB16 - 1), ("exact16.json", MIB16), ("over16.json", MIB16 + 1)):
    sizes[name] = w(name, text_payload(n)); assert sizes[name] == n, (name, sizes[name])
expected["under16.json"] = MIB16 - 1 - 8; expected["exact16.json"] = MIB16 - 8
# exactly 16 MiB whose last string byte is invalid UTF-8; and a 9-byte invalid file
bad = text_payload(MIB16); bad = bad[:-3] + b"\xff" + bad[-2:]; sizes["invalid-utf8-big.json"] = w("invalid-utf8-big.json", bad); assert sizes["invalid-utf8-big.json"] == MIB16
sizes["invalid-utf8.json"] = w("invalid-utf8.json", b'{"x":"\xff"}')
# over 16 MiB where the extra byte is a lone UTF-8 lead byte: size is judged before encoding
sizes["truncated-utf8-over.json"] = w("truncated-utf8-over.json", text_payload(MIB16) + b"\xc3"); assert sizes["truncated-utf8-over.json"] == MIB16 + 1
# brackets floods of exactly 16 MiB: invalid JSON, bounded work expected on both engines
sizes["flood-open.json"] = w("flood-open.json", b"[" * MIB16)
sizes["flood-pairs.json"] = w("flood-pairs.json", b"[]" * (MIB16 // 2))
sizes["flood-string.json"] = w("flood-string.json", b'{"x":"' + b"[" * (MIB16 - 8) + b'"}'); expected["flood-string.json"] = MIB16 - 8
# symlinks: to the over-limit file, a self loop, a two-link cycle
for link, target in (("over16-link.json", "over16.json"), ("loop.json", "loop.json"), ("cycle-a.json", "cycle-b.json"), ("cycle-b.json", "cycle-a.json")):
    p = d / link
    if p.is_symlink() or p.exists(): p.unlink()
    p.symlink_to(target)
(d / "adir").mkdir(exist_ok=True)
# --- malformed / strict-parser shapes for main.prm (x: Text)
def nested(n): return '{"x":' + "[" * n + "]" * n + "}"
shapes = {
    "nan": '{"x":NaN}', "infinity": '{"x":Infinity}', "neg-infinity": '{"x":-Infinity}', "exp999": '{"x":1e999}', "neg-exp999": '{"x":-1e999}',
    "exp-upper-400": '{"x":1E400}', "exp-neg-999": '{"x":1e-999}', "float": '{"x":1.5}', "neg-zero-float": '{"x":-0.0}', "int-for-text": '{"x":1}',
    "bigint-20": '{"x":' + "9" * 20 + "}", "bigint-400": '{"x":' + "9" * 400 + "}", "bigint-5000": '{"x":' + "9" * 5000 + "}",
    "lone-high-surrogate": '{"x":"\\ud800"}', "lone-low-surrogate": '{"x":"\\udc00"}', "surrogate-key": '{"\\ud800":"a"}',
    "valid-pair": '{"x":"\\ud83d\\ude00"}', "high-then-nonlow": '{"x":"\\ud800\\u0041"}', "escaped-backslash-u": '{"x":"\\\\ud800"}',
    "nest-1000": nested(1000), "nest-2047": nested(2047), "nest-2048": nested(2048), "nest-2049": nested(2049), "nest-100k": nested(100000),
    "nest-objects-2048": '{"x":' * 2047 + '{}' + "}" * 2047, "nest-objects-2049": '{"x":' * 2048 + '{}' + "}" * 2048,
    "flat-3000-arrays": '{"x":[' + ",".join(["[]"] * 3000) + "]}",
    "brackets-in-string-100k": '{"x":"' + "[" * 100000 + '"}', "escaped-quote-then-brackets": '{"x":"a\\"' + "[" * 3000 + '"}',
    "escaped-backslash-then-quote": '{"x":"a\\\\","y":"' + "[" * 3000 + '"}', "unterminated-string-brackets": '{"x":"' + "[" * 3000,
    "duplicate-key": '{"x":"a","x":"bb"}', "control-raw": '{"x":"a\x01b"}', "u0000": '{"x":"\\u0000"}', "trailing-garbage": '{"x":"a"} x',
    "two-values": '{"x":"a"}{"x":"b"}', "bom": "﻿" + '{"x":"a"}', "whitespace-only": " \n\t ", "null": "null", "array": "[]", "empty-object": "{}",
    "extra-key": '{"x":"a","y":1}', "leading-plus": '{"x":+1}', "leading-zero": '{"x":01}', "trailing-dot": '{"x":1.}', "leading-dot": '{"x":.5}',
    "hex": '{"x":0x10}', "single-quotes": "{'x':'a'}", "unquoted-key": '{x:"a"}', "comment": '/*c*/{"x":"a"}', "infinity-in-array": '{"x":[Infinity]}',
    "nan-nested-2047": '{"x":' + "[" * 2046 + "NaN" + "]" * 2046 + "}", "surrogate-nested-2047": '{"x":' + "[" * 2046 + '"\\ud800"' + "]" * 2046 + "}",
    "trailing-comma": '{"x":"a",}', "tab-in-string": '{"x":"a\tb"}', "deep-key-surrogate": '{"x":[{"\\ud800":1}]}',
}
for name, text in shapes.items():
    sizes["m-" + name + ".json"] = w("m-" + name + ".json", text)
# my own expected outcomes (status/code or value) for main.prm
E = {"E_INPUT": {"status": "error", "code": "E_INPUT", "message": "Inputs must be valid JSON"}, "E_INPUT_TYPE": {"status": "error", "code": "E_INPUT_TYPE"},
     "E_LIMIT": {"status": "error", "code": "E_LIMIT", "message": "Host input file exceeds 16 MiB"}, "E_ENCODING": {"status": "error", "code": "E_ENCODING", "message": "Input file must be valid UTF-8"},
     "E_HOST_IO": {"status": "error", "code": "E_HOST_IO"}}
exp_shape = {
    "nan": "E_INPUT", "infinity": "E_INPUT", "neg-infinity": "E_INPUT", "exp999": "E_INPUT", "neg-exp999": "E_INPUT", "exp-upper-400": "E_INPUT",
    "exp-neg-999": "E_INPUT_TYPE", "float": "E_INPUT_TYPE", "neg-zero-float": "E_INPUT_TYPE", "int-for-text": "E_INPUT_TYPE",
    "bigint-20": "E_INPUT_TYPE", "bigint-400": None, "bigint-5000": None,  # None: outcome not predicted, agreement is what is judged
    "lone-high-surrogate": "E_INPUT", "lone-low-surrogate": "E_INPUT", "surrogate-key": "E_INPUT", "valid-pair": 1, "high-then-nonlow": "E_INPUT",
    "escaped-backslash-u": 6, "nest-1000": "E_INPUT_TYPE", "nest-2047": "E_INPUT_TYPE", "nest-2048": "E_INPUT", "nest-2049": "E_INPUT", "nest-100k": "E_INPUT",
    "nest-objects-2048": "E_INPUT_TYPE", "nest-objects-2049": "E_INPUT", "flat-3000-arrays": "E_INPUT_TYPE", "brackets-in-string-100k": 100000,
    "escaped-quote-then-brackets": 3002, "escaped-backslash-then-quote": "E_INPUT", "unterminated-string-brackets": "E_INPUT", "duplicate-key": 2,
    "control-raw": "E_INPUT", "u0000": 1, "trailing-garbage": "E_INPUT", "two-values": "E_INPUT", "bom": "E_INPUT", "whitespace-only": "E_INPUT", "null": "E_INPUT",
    "array": "E_INPUT", "empty-object": "E_INPUT", "extra-key": "E_INPUT", "leading-plus": "E_INPUT", "leading-zero": "E_INPUT", "trailing-dot": "E_INPUT",
    "leading-dot": "E_INPUT", "hex": "E_INPUT", "single-quotes": "E_INPUT", "unquoted-key": "E_INPUT", "comment": "E_INPUT", "infinity-in-array": "E_INPUT",
    "nan-nested-2047": "E_INPUT", "surrogate-nested-2047": "E_INPUT", "trailing-comma": "E_INPUT", "tab-in-string": "E_INPUT", "deep-key-surrogate": "E_INPUT",
}
for name, e in exp_shape.items():
    expected["m-" + name + ".json"] = E[e] if isinstance(e, str) else ({"status": "complete", "value": e} if e is not None else None)
# --- numeric shapes for num.prm (n: I64)
nums = {"one": '{"n":1}', "float-one": '{"n":1.0}', "exp-100": '{"n":1e2}', "underflow": '{"n":1e-999}', "neg-zero": '{"n":-0}', "max": '{"n":9223372036854775807}',
        "max-plus-one": '{"n":9223372036854775808}', "min": '{"n":-9223372036854775808}', "min-minus-one": '{"n":-9223372036854775809}', "two-pow-64": '{"n":18446744073709551616}',
        "bigint-400": '{"n":' + "9" * 400 + "}", "exp-400": '{"n":1E400}', "nan": '{"n":NaN}'}
exp_num = {"one": 1, "float-one": "E_INPUT_TYPE", "exp-100": "E_INPUT_TYPE", "underflow": "E_INPUT_TYPE", "neg-zero": 0, "max": 9223372036854775807,
           "max-plus-one": "E_INPUT_TYPE", "min": -9223372036854775808, "min-minus-one": "E_INPUT_TYPE", "two-pow-64": "E_INPUT_TYPE", "bigint-400": None, "exp-400": "E_INPUT", "nan": "E_INPUT"}
for name, text in nums.items():
    sizes["n-" + name + ".json"] = w("n-" + name + ".json", text)
    e = exp_num[name]; expected["n-" + name + ".json"] = E[e] if isinstance(e, str) else ({"status": "complete", "value": e} if e is not None else None)
# --- programs, native binaries, lockfiles
(d / "main.prm").write_text("module main;\ntask main(x:Text)->I64 effects[]{return text_len(x);}\n")
(d / "num.prm").write_text("module num;\ntask main(n:I64)->I64 effects[]{return n;}\n")
env = dict(os.environ); env.pop("PYTHONPATH", None)
build = {}
for prog in ("main", "num"):
    r = subprocess.run([py, "-m", "primordial", "compile", str(d / f"{prog}.prm"), "--json", "--no-notices", "--output", str(d / f"{prog}-native")], cwd=str(lang), env=env, capture_output=True, text=True)
    build[prog + "-compile"] = {"exit": r.returncode, "stdout": r.stdout[-600:], "stderr": r.stderr[-300:]}
    r = subprocess.run([py, "-m", "primordial", "lock", str(d / f"{prog}.prm"), "--json", "--output", str(d / f"{prog}.lock")], cwd=str(lang), env=env, capture_output=True, text=True)
    build[prog + "-lock"] = {"exit": r.returncode, "stdout": r.stdout[-400:], "stderr": r.stderr[-300:]}
HOME = str(pathlib.Path.home())
json.dump({"sizes": sizes, "expected": expected, "build": build}, open(d / "manifest.json", "w"), indent=1, default=str)
print(json.dumps({"files": len(sizes), "expected": sum(v is not None for v in expected.values()), "build": {k: v["exit"] for k, v in build.items()}}).replace(HOME, "~"))
for k, v in build.items():
    if v["exit"] != 0: print(k, v)
