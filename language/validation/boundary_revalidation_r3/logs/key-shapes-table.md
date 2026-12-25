| file (bytes) | native | reference 3.11.17 | reference 3.15.2 | exit | wall s (nat / 3.11 / 3.15) | engines agree | verdict vs my expectation |
|---|---|---|---|---|---|---|---|
| under16.json (16777215) | `complete` 16777207 | `complete` 16777207 | `complete` 16777207 | 0 | 0.04 / 0.173 / 0.192 | yes | PASS |
| exact16.json (16777216) | `complete` 16777208 | `complete` 16777208 | `complete` 16777208 | 0 | 0.029 / 0.176 / 0.188 | yes | PASS |
| over16.json (16777217) | `E_LIMIT` "Host input file exceeds 16 MiB" | `E_LIMIT` "Host input file exceeds 16 MiB" | `E_LIMIT` "Host input file exceeds 16 MiB" | 1 | 0.015 / 0.043 / 0.062 | yes | n/a (agreement only) |
| invalid-utf8.json (9) | `E_ENCODING` "Input file must be valid UTF-8" | `E_ENCODING` "Input file must be valid UTF-8" | `E_ENCODING` "Input file must be valid UTF-8" | 1 | 0.006 / 0.038 / 0.058 | yes | n/a (agreement only) |
| invalid-utf8-big.json (16777216) | `E_ENCODING` "Input file must be valid UTF-8" | `E_ENCODING` "Input file must be valid UTF-8" | `E_ENCODING` "Input file must be valid UTF-8" | 1 | 0.014 / 0.044 / 0.069 | yes | n/a (agreement only) |
| truncated-utf8-over.json (16777217) | `E_LIMIT` "Host input file exceeds 16 MiB" | `E_LIMIT` "Host input file exceeds 16 MiB" | `E_LIMIT` "Host input file exceeds 16 MiB" | 1 | 0.014 / 0.041 / 0.061 | yes | n/a (agreement only) |
| over16-link.json (None) | `E_LIMIT` "Host input file exceeds 16 MiB" | `E_LIMIT` "Host input file exceeds 16 MiB" | `E_LIMIT` "Host input file exceeds 16 MiB" | 1 | 0.006 / 0.041 / 0.061 | yes | PASS |
| loop.json (None) | `E_HOST_IO` "Too many levels of symbolic links (os er…" | `E_HOST_IO` "[Errno 62] Too many levels of symbolic l…" | `E_HOST_IO` "[Errno 62] Too many levels of symbolic l…" | 1 | 0.005 / 0.039 / 0.058 | yes | PASS |
| cycle-a.json (None) | `E_HOST_IO` "Too many levels of symbolic links (os er…" | `E_HOST_IO` "[Errno 62] Too many levels of symbolic l…" | `E_HOST_IO` "[Errno 62] Too many levels of symbolic l…" | 1 | 0.004 / 0.04 / 0.059 | yes | PASS |
| adir (None) | `E_HOST_IO` "Is a directory (os error 21)…" | `E_HOST_IO` "[Errno 21] Is a directory: '/private/tmp…" | `E_HOST_IO` "[Errno 21] Is a directory: '/private/tmp…" | 1 | 0.005 / 0.039 / 0.059 | yes | PASS |
| missing.json (None) | `E_HOST_IO` "No such file or directory (os error 2)…" | `E_HOST_IO` "[Errno 2] No such file or directory: '/p…" | `E_HOST_IO` "[Errno 2] No such file or directory: '/p…" | 1 | 0.005 / 0.038 / 0.059 | yes | PASS |
| /dev/zero (None) | `E_LIMIT` "Host input file exceeds 16 MiB" | `E_LIMIT` "Host input file exceeds 16 MiB" | `E_LIMIT` "Host input file exceeds 16 MiB" | 1 | 0.006 / 0.041 / 0.061 | yes | PASS |
| flood-open.json (16777216) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.014 / 0.059 / 0.076 | yes | PASS |
| flood-pairs.json (16777216) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.027 / 1.148 / 1.41 | yes | PASS |
| flood-string.json (16777216) | `complete` 16777208 | `complete` 16777208 | `complete` 16777208 | 0 | 0.037 / 0.184 / 0.199 | yes | PASS |
| m-nan.json (9) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.005 / 0.043 / 0.063 | yes | PASS |
| m-infinity.json (14) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.005 / 0.041 / 0.063 | yes | PASS |
| m-neg-infinity.json (15) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.005 / 0.044 / 0.061 | yes | PASS |
| m-exp999.json (11) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.005 / 0.042 / 0.064 | yes | PASS |
| m-exp-upper-400.json (11) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.005 / 0.042 / 0.062 | yes | PASS |
| m-exp-neg-999.json (12) | `E_INPUT_TYPE` "Runtime value does not match Text" | `E_INPUT_TYPE` "Runtime value does not match Text" | `E_INPUT_TYPE` "Runtime value does not match Text" | 1 | 0.005 / 0.041 / 0.062 | yes | PASS |
| m-lone-high-surrogate.json (14) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.005 / 0.041 / 0.063 | yes | PASS |
| m-lone-low-surrogate.json (14) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.005 / 0.042 / 0.068 | yes | PASS |
| m-surrogate-key.json (14) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.006 / 0.042 / 0.062 | yes | PASS |
| m-valid-pair.json (20) | `complete` 1 | `complete` 1 | `complete` 1 | 0 | 0.004 / 0.041 / 0.062 | yes | PASS |
| m-high-then-nonlow.json (20) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.005 / 0.042 / 0.061 | yes | PASS |
| m-escaped-backslash-u.json (15) | `complete` 6 | `complete` 6 | `complete` 6 | 0 | 0.005 / 0.042 / 0.069 | yes | PASS |
| m-nest-1000.json (2006) | `E_INPUT_TYPE` "Runtime value does not match Text" | `E_INPUT_TYPE` "Runtime value does not match Text" | `E_INPUT_TYPE` "Runtime value does not match Text" | 1 | 0.005 / 0.041 / 0.06 | yes | PASS |
| m-nest-2047.json (4100) | `E_INPUT_TYPE` "Runtime value does not match Text" | `E_INPUT_TYPE` "Runtime value does not match Text" | `E_INPUT_TYPE` "Runtime value does not match Text" | 1 | 0.005 / 0.04 / 0.06 | yes | PASS |
| m-nest-2048.json (4102) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.005 / 0.04 / 0.063 | yes | PASS |
| m-nest-2049.json (4104) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.004 / 0.044 / 0.063 | yes | PASS |
| m-nest-100k.json (200006) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.006 / 0.042 / 0.061 | yes | PASS |
| m-nest-objects-2048.json (12284) | `E_INPUT_TYPE` "Runtime value does not match Text" | `E_INPUT_TYPE` "Runtime value does not match Text" | `E_INPUT_TYPE` "Runtime value does not match Text" | 1 | 0.005 / 0.043 / 0.065 | yes | PASS |
| m-nest-objects-2049.json (12290) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.006 / 0.048 / 0.064 | yes | PASS |
| m-flat-3000-arrays.json (9007) | `E_INPUT_TYPE` "Runtime value does not match Text" | `E_INPUT_TYPE` "Runtime value does not match Text" | `E_INPUT_TYPE` "Runtime value does not match Text" | 1 | 0.005 / 0.044 / 0.063 | yes | PASS |
| m-brackets-in-string-100k.json (100008) | `complete` 100000 | `complete` 100000 | `complete` 100000 | 0 | 0.008 / 0.042 / 0.06 | yes | PASS |
| m-escaped-quote-then-brackets.json (3011) | `complete` 3002 | `complete` 3002 | `complete` 3002 | 0 | 0.007 / 0.042 / 0.064 | yes | PASS |
| m-unterminated-string-brackets.json (3006) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.005 / 0.041 / 0.063 | yes | PASS |
| m-nan-nested-2047.json (4101) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.005 / 0.043 / 0.068 | yes | PASS |
| m-surrogate-nested-2047.json (4106) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.005 / 0.042 / 0.064 | yes | PASS |
| m-deep-key-surrogate.json (20) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.005 / 0.046 / 0.064 | yes | PASS |
| m-duplicate-key.json (18) | `complete` 2 | `complete` 2 | `complete` 2 | 0 | 0.006 / 0.042 / 0.065 | yes | PASS |
| m-bigint-20.json (26) | `E_INPUT_TYPE` "Runtime value does not match Text" | `E_INPUT_TYPE` "Runtime value does not match Text" | `E_INPUT_TYPE` "Runtime value does not match Text" | 1 | 0.006 / 0.044 / 0.091 | yes | PASS |
| m-bigint-400.json (406) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT_TYPE` "Runtime value does not match Text" | `E_INPUT_TYPE` "Runtime value does not match Text" | 1 | 0.005 / 0.043 / 0.065 | **no** | n/a (agreement only) |
| m-bigint-5000.json (5006) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.004 / 0.042 / 0.07 | yes | n/a (agreement only) |
| m-control-raw.json (11) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.005 / 0.042 / 0.064 | yes | PASS |
| m-u0000.json (14) | `complete` 1 | `complete` 1 | `complete` 1 | 0 | 0.005 / 0.043 / 0.063 | yes | PASS |
| m-bom.json (12) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.006 / 0.043 / 0.062 | yes | PASS |
| m-whitespace-only.json (4) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.005 / 0.043 / 0.064 | yes | PASS |
| n-one.json (7) | `complete` 1 | `complete` 1 | `complete` 1 | 0 | 0.004 / 0.048 / 0.11 | yes | PASS |
| n-float-one.json (9) | `E_INPUT_TYPE` "Runtime value does not match I64" | `E_INPUT_TYPE` "Runtime value does not match I64" | `E_INPUT_TYPE` "Runtime value does not match I64" | 1 | 0.005 / 0.041 / 0.062 | yes | PASS |
| n-exp-100.json (9) | `E_INPUT_TYPE` "Runtime value does not match I64" | `E_INPUT_TYPE` "Runtime value does not match I64" | `E_INPUT_TYPE` "Runtime value does not match I64" | 1 | 0.005 / 0.044 / 0.061 | yes | PASS |
| n-underflow.json (12) | `E_INPUT_TYPE` "Runtime value does not match I64" | `E_INPUT_TYPE` "Runtime value does not match I64" | `E_INPUT_TYPE` "Runtime value does not match I64" | 1 | 0.005 / 0.046 / 0.063 | yes | PASS |
| n-neg-zero.json (8) | `E_INPUT_TYPE` "Runtime value does not match I64" | `complete` 0 | `complete` 0 | 0/1 | 0.005 / 0.044 / 0.066 | **no** | FAIL: [False, True, True] |
| n-max.json (25) | `complete` 9223372036854775807 | `complete` 9223372036854775807 | `complete` 9223372036854775807 | 0 | 0.005 / 0.041 / 0.062 | yes | PASS |
| n-max-plus-one.json (25) | `E_INPUT_TYPE` "Runtime value does not match I64" | `E_INPUT_TYPE` "Runtime value does not match I64" | `E_INPUT_TYPE` "Runtime value does not match I64" | 1 | 0.005 / 0.041 / 0.06 | yes | PASS |
| n-min.json (26) | `complete` -9223372036854775808 | `complete` -9223372036854775808 | `complete` -9223372036854775808 | 0 | 0.005 / 0.044 / 0.067 | yes | PASS |
| n-min-minus-one.json (26) | `E_INPUT_TYPE` "Runtime value does not match I64" | `E_INPUT_TYPE` "Runtime value does not match I64" | `E_INPUT_TYPE` "Runtime value does not match I64" | 1 | 0.005 / 0.042 / 0.062 | yes | PASS |
| n-two-pow-64.json (26) | `E_INPUT_TYPE` "Runtime value does not match I64" | `E_INPUT_TYPE` "Runtime value does not match I64" | `E_INPUT_TYPE` "Runtime value does not match I64" | 1 | 0.007 / 0.066 / 0.068 | yes | PASS |
| n-bigint-400.json (406) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT_TYPE` "Runtime value does not match I64" | `E_INPUT_TYPE` "Runtime value does not match I64" | 1 | 0.18 / 0.044 / 0.065 | **no** | n/a (agreement only) |
| n-exp-400.json (11) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.005 / 0.041 / 0.061 | yes | PASS |
| n-nan.json (9) | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | `E_INPUT` "Inputs must be valid JSON" | 1 | 0.005 / 0.045 / 0.066 | yes | PASS |

agreeing files with byte-identical stdout JSON: 12 ; agreeing files whose JSON differs in some field: 69
differing fields among agreeing error rows: ['message', 'source']
