# SPDX-License-Identifier: AGPL-3.0-or-later
"""Host option grammar shared with the native CLI (native_src/src/cli.rs).

argparse's own conversions gave the reference a second grammar for the host options a compiled
binary parses by hand: `type=int` took `1_0` and fullwidth digits, refused `NaN` with usage text
and exit status 2, and a repeated option silently won by position. One rule now, with the
binary's codes and messages: budgets are text until each engine judges them beside its sign
checks (`counter`, `integer`, `deadline`), and a repeated option on a subcommand the binary also
implements is E_ARGUMENT "Duplicate option" (`Once`). Message prose follows cli.rs word for word.
"""
import argparse
import math
import re
from .frontend import Diagnostic

U64_MAX = 2 ** 64 - 1
I64 = range(-2 ** 63, 2 ** 63)
INTEGER = re.compile(r'[+-]?[0-9]+')
# Rust's `f64::from_str`: optional sign, `inf`/`infinity`/`nan` in any case, or decimal digits with
# an optional fraction and exponent. No whitespace, underscores or non-ASCII digits.
FLOAT = re.compile(r'[+-]?(?:inf|infinity|nan|(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?)', re.IGNORECASE)
# Rust's `str::trim` removes the Unicode `White_Space` property; Python's bare `str.strip()` removes `str.isspace()`,
# which also takes the C0 separators U+001C..U+001F (bidirectional classes B and S). `--fuel "\x1f5"` completed on the
# reference and was E_BUDGET on a binary (bench_scrutiny_r2_iter1_revalidation_r2 N1), so the set is spelled out.
WHITE_SPACE = '\t\n\x0b\x0c\r \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000'


def counter(text):
    """cli.rs `counter`: surrounding `White_Space` trimmed, one optional `+`, ASCII digits, saturating at u64::MAX."""
    raw = text.strip(WHITE_SPACE)
    if raw.startswith('+'):
        raw = raw[1:]
    if not raw or not raw.isascii() or not raw.isdigit():
        raise Diagnostic('E_BUDGET', 'Nonnegative integer budgets required')
    return min(int(raw), U64_MAX)


def integer(text):
    """cli.rs `integer` (`i64::from_str`): an optional sign and ASCII digits within I64."""
    if not INTEGER.fullmatch(text) or int(text) not in I64:
        raise Diagnostic('E_BUDGET', 'Integer budget required')
    return int(text)


def deadline(text):
    """cli.rs `--timeout`: `f64::from_str`, then finite and positive, judged at the parse point as cli.rs does (the
    Budget repeats the check with the same words for library callers)."""
    if not FLOAT.fullmatch(text):
        raise Diagnostic('E_BUDGET', 'Positive deadline required')
    seconds = float(text)
    if not math.isfinite(seconds) or seconds <= 0:
        raise Diagnostic('E_BUDGET', 'Positive deadline required')
    return seconds


class Once(argparse.Action):
    """Store an option's value (True for a flag declared with nargs=0) and refuse a repeat like the native CLI."""

    def __init__(self, option_strings, dest, nargs=None, **kwargs):
        if nargs == 0:
            kwargs['const'] = True
        super().__init__(option_strings, dest, nargs=nargs, **kwargs)

    def __call__(self, parser, namespace, values, option_string=None):
        seen = getattr(namespace, '_seen_options', None)
        if seen is None:
            seen = set()
            setattr(namespace, '_seen_options', seen)
        if self.dest in seen:
            raise Diagnostic('E_ARGUMENT', 'Duplicate option')
        seen.add(self.dest)
        setattr(namespace, self.dest, True if self.nargs == 0 else values)
