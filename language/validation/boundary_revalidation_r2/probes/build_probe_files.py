# SPDX-License-Identifier: Apache-2.0
"""boundary_revalidation_r2 (copied from boundary_revalidation_r1, unchanged logic): build every probe file the validator uses, from scratch, with sizes checked.

Usage: python3 build_probe_files.py <probe dir>
Writes {"x":"aaa..."} JSON objects of exactly 16 MiB-1 / 16 MiB / 16 MiB+1 bytes, a 16 MiB object plus one
trailing newline, a 16 MiB+1 file whose extra byte is inside the string (still valid JSON if read whole),
an invalid-UTF-8 object, an object whose string holds a multi-byte scalar straddling nothing (valid), a
UTF-8 BOM-prefixed object, an empty file, a directory, capability files of exactly 1 MiB and 1 MiB+1,
source files of exactly 1 MiB and 1 MiB+1 (valid module padded with a comment), and main.prm.
"""
import json, os, sys, pathlib
d = pathlib.Path(sys.argv[1]); d.mkdir(parents=True, exist_ok=True)
MIB = 1048576; LIMIT = 16 * MIB
ENV = b'{"x":""}'
def obj(total, pad=b'a'):
    body = ENV[:6] + pad * (total - len(ENV)) + ENV[6:]
    assert len(body) == total, (len(body), total)
    return body
files = {
    "under16.json": obj(LIMIT - 1),
    "exact16.json": obj(LIMIT),
    "over16.json": obj(LIMIT + 1),
    "over16-ws.json": obj(LIMIT) + b"\n",                 # valid JSON + trailing newline = LIMIT + 1 bytes
    "exact16-ws.json": obj(LIMIT - 1) + b"\n",            # valid JSON + newline = exactly LIMIT bytes
    "exact16-multibyte.json": ENV[:6] + "é".encode() * ((LIMIT - len(ENV)) // 2) + ENV[6:],  # 2-byte scalars, exactly LIMIT bytes
    "over16-multibyte.json": ENV[:6] + "é".encode() * ((LIMIT - len(ENV)) // 2) + b"a" + ENV[6:],  # LIMIT + 1 bytes
    "invalid-utf8.json": b'{"x":"\xff"}',
    "invalid-utf8-big.json": ENV[:6] + b"a" * (LIMIT - len(ENV) - 1) + b"\xff" + ENV[6:],  # exactly LIMIT bytes, last string byte invalid
    "truncated-utf8-over.json": ENV[:6] + b"a" * (LIMIT - len(ENV)) + b"\xc3" + ENV[6:],   # LIMIT + 1 bytes; byte LIMIT+1 is a lead byte
    "bom.json": b"\xef\xbb\xbf" + b'{"x":"a"}',
    "empty.json": b"",
    "small.json": b'{"x":"abcde"}',
    "not-json.json": b"{",
    "caps-1mib.json": b'{"grants":{}}' + b" " * (MIB - len(b'{"grants":{}}')),
    "caps-1mib+1.json": b'{"grants":{}}' + b" " * (MIB + 1 - len(b'{"grants":{}}')),
    "main.prm": b"module main;\ntask main(x:Text)->I64 effects[]{return text_len(x);}\n",
}
src = b"module main;\ntask main(x:Text)->I64 effects[]{return text_len(x);}\n// "
files["source-exact.prm"] = src + b"p" * (MIB - len(src) - 1) + b"\n"
files["source-over.prm"] = src + b"p" * (MIB - len(src)) + b"\n"
for name, body in files.items():
    (d / name).write_bytes(body)
(d / "adir").mkdir(exist_ok=True)
sizes = {name: os.path.getsize(d / name) for name in files}
assert sizes["exact16.json"] == LIMIT and sizes["over16.json"] == LIMIT + 1 and sizes["under16.json"] == LIMIT - 1
assert sizes["exact16-ws.json"] == LIMIT and sizes["over16-ws.json"] == LIMIT + 1
assert sizes["exact16-multibyte.json"] == LIMIT and sizes["over16-multibyte.json"] == LIMIT + 1
assert sizes["invalid-utf8-big.json"] == LIMIT and sizes["truncated-utf8-over.json"] == LIMIT + 1
assert sizes["caps-1mib.json"] == MIB and sizes["caps-1mib+1.json"] == MIB + 1
assert sizes["source-exact.prm"] == MIB and sizes["source-over.prm"] == MIB + 1
# expected values for the text_len task: number of scalars in x
expected = {"under16.json": LIMIT - 1 - len(ENV), "exact16.json": LIMIT - len(ENV), "exact16-ws.json": LIMIT - 1 - len(ENV),
            "exact16-multibyte.json": (LIMIT - len(ENV)) // 2, "small.json": 5}
json.dump({"sizes": sizes, "expected_values": expected}, open(d / "manifest.json", "w"), indent=1)
print(json.dumps({"sizes": sizes, "expected_values": expected}, indent=1))
