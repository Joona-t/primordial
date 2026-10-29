# SPDX-License-Identifier: Apache-2.0
"""General language semantics1; v0.1 finite workflows remain independent."""
from .model import Type, Intrinsic, Program, Expr, Decl, Token, Pattern, SEMANTICS, I64, BOOL, TEXT, UNIT
from .parser import parse, lex
from .checker import load, check_source, defaults
from .evaluator import evaluate, validate_value, tagged
