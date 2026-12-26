# SPDX-License-Identifier: AGPL-3.0-or-later
"""A bounded grammar and static checker; never evaluates host language code."""

from dataclasses import dataclass
import hashlib
import json
import re

MAX_SOURCE_BYTES = 1024 * 1024
MAX_STEPS = 1000
EFFECTS = frozenset({"store.read", "store.write", "model.call", "outbox.write"})
ABSENCE_STATES = frozenset({
    "unknown", "not_generated", "not_invoked", "invalid", "withheld",
    "pruned_recoverable", "deleted", "unresolved",
})
KEYWORDS = frozenset({"task", "effects", "let", "require", "checkpoint", "return"})
ARTIFACT = "Artifact<Text>"
RECOVERY = "Recovery<Text>"
OUTCOME = "Outcome<Artifact<Text>>"


class Diagnostic(Exception):
    def __init__(self, code, message, line=0, column=0):
        super().__init__(message)
        self.code, self.message, self.line, self.column = code, message, line, column

    def as_dict(self):
        from .diagnostics import diagnostic_dict
        return diagnostic_dict(self)


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int
    column: int


@dataclass(frozen=True)
class Argument:
    literal: bool
    value: str
    token: Token


@dataclass(frozen=True)
class Step:
    op: str
    name: str
    args: tuple[Argument, ...]
    required: bool
    result_type: str
    token: Token


@dataclass(frozen=True)
class Program:
    name: str
    effects: frozenset[str]
    steps: tuple[Step, ...]
    source_hash: str


# argument types, return type, effects
SIGNATURES = {
    "remember": (("Text",), ARTIFACT, {"store.write"}),
    "derive": ((ARTIFACT,), ARTIFACT, {"store.read", "store.write", "model.call"}),
    "compact": ((ARTIFACT,), RECOVERY, {"store.read"}),
    "recover": ((RECOVERY,), OUTCOME, {"store.read"}),
    "publish": ((ARTIFACT,), "Receipt", {"store.read", "outbox.write"}),
    "absent": (("Text", "Text"), "Knowledge<Text>", set()),
}


def error(code, message, token):
    raise Diagnostic(code, message, token.line, token.column)


def lex(source):
    try:
        size = len(source.encode("utf-8"))
    except UnicodeEncodeError as exc:
        raise Diagnostic("E_ENCODING", "Source must be valid UTF-8") from exc
    if size > MAX_SOURCE_BYTES:
        raise Diagnostic("E_LIMIT", "Source exceeds 1 MiB")
    tokens = []
    pos, line, column = 0, 1, 1
    pattern = re.compile(r'[A-Za-z_][A-Za-z_0-9]*')
    while pos < len(source):
        char = source[pos]
        if char.isspace():
            if char == "\n":
                line, column = line + 1, 1
            else:
                column += 1
            pos += 1
            continue
        if char == "#":
            end = source.find("\n", pos)
            end = len(source) if end == -1 else end
            column += end - pos
            pos = end
            continue
        token = Token(char, char, line, column)
        if char == '"':
            try:
                value, length = json.JSONDecoder().raw_decode(source[pos:])
                # Reject lone surrogates, which cannot be persisted as UTF-8 text.
                value.encode("utf-8")
            except (ValueError, UnicodeEncodeError) as exc:
                error("E_STRING", f"Invalid JSON string: {exc}", token)
            tokens.append(Token("string", value, line, column))
        elif char in "[]{}(),;=.":
            length = 1
            tokens.append(token)
        else:
            match = pattern.match(source, pos)
            if not match:
                error("E_TOKEN", f"Unexpected character {char!r}", token)
            value = match.group()
            length = len(value)
            tokens.append(Token("identifier", value, line, column))
        pos += length
        column += length
    tokens.append(Token("eof", "", line, column))
    return tokens


class Parser:
    def __init__(self, source):
        self.source, self.tokens, self.index = source, lex(source), 0
        self.bindings, self.consumed = {}, set()

    @property
    def current(self):
        return self.tokens[self.index]

    def take(self, value):
        token = self.current
        if token.value != value or token.kind == "string":
            error("E_PARSE", f"Expected {value!r}, found {token.value!r}", token)
        self.index += 1
        return token

    def identifier(self):
        token = self.current
        if token.kind != "identifier" or token.value in KEYWORDS:
            error("E_PARSE", "Expected a non-keyword identifier", token)
        self.index += 1
        return token

    def argument(self):
        token = self.current
        if token.kind == "string":
            self.index += 1
            return Argument(True, token.value, token)
        return Argument(False, self.identifier().value, token)

    def type_of(self, arg):
        if arg.literal:
            return "Text"
        if arg.value in self.consumed:
            error("E_CONSUMED", f"{arg.value!r} was consumed by compact", arg.token)
        if arg.value not in self.bindings:
            error("E_UNBOUND", f"Unknown binding {arg.value!r}", arg.token)
        return self.bindings[arg.value]

    def parse(self):
        self.take("task")
        name = self.identifier().value
        self.take("effects")
        self.take("[")
        effects = set()
        if self.current.value != "]":
            while True:
                token = self.identifier()
                self.take(".")
                effect = token.value + "." + self.identifier().value
                if effect not in EFFECTS:
                    error("E_EFFECT_UNKNOWN", f"Unknown effect {effect!r}", token)
                if effect in effects:
                    error("E_EFFECT_DUPLICATE", f"Duplicate effect {effect!r}", token)
                effects.add(effect)
                if self.current.value != ",":
                    break
                self.take(",")
        self.take("]")
        self.take("{")
        steps = []
        returned = False
        while self.current.value != "}":
            if len(steps) >= MAX_STEPS:
                error("E_LIMIT", "Task exceeds 1,000 statements", self.current)
            token = self.current
            if returned:
                error("E_RETURN", "Return must be the final statement", token)
            if token.value == "checkpoint":
                self.take("checkpoint")
                steps.append(Step("checkpoint", "", (), False, "Unit", token))
            elif token.value == "return":
                self.take("return")
                arg = self.argument()
                if arg.literal:
                    error("E_RETURN", "Return a named binding", arg.token)
                steps.append(Step("return", "", (arg,), False, self.type_of(arg), token))
                returned = True
            else:
                self.take("let")
                binding = self.identifier()
                if binding.value in self.bindings:
                    error("E_DUPLICATE", f"Binding {binding.value!r} already exists", binding)
                self.take("=")
                required = self.current.value == "require"
                if required:
                    self.take("require")
                op = self.identifier()
                if op.value not in SIGNATURES:
                    error("E_OPERATION", f"Unknown operation {op.value!r}", op)
                self.take("(")
                args = []
                if self.current.value != ")":
                    while True:
                        args.append(self.argument())
                        if self.current.value != ",":
                            break
                        self.take(",")
                self.take(")")
                expected, result_type, needed = SIGNATURES[op.value]
                if len(args) != len(expected):
                    error("E_ARITY", f"{op.value} expects {len(expected)} arguments", op)
                for arg, wanted in zip(args, expected):
                    actual = self.type_of(arg)
                    if actual != wanted:
                        error("E_TYPE", f"Expected {wanted}, received {actual}", arg.token)
                if not needed <= effects:
                    error("E_EFFECT_MISSING", f"Declare effects: {', '.join(sorted(needed - effects))}", op)
                if required:
                    if result_type != OUTCOME:
                        error("E_REQUIRE", "require expects an Outcome", op)
                    result_type = ARTIFACT
                if op.value == "absent":
                    if not all(arg.literal for arg in args):
                        error("E_ABSENCE", "absent requires literal state and reason", op)
                    if args[0].value not in ABSENCE_STATES or not args[1].value.strip():
                        error("E_ABSENCE", "Use a canonical absence state and nonempty reason", op)
                if op.value == "compact":
                    self.consumed.add(args[0].value)
                self.bindings[binding.value] = result_type
                steps.append(Step(op.value, binding.value, tuple(args), required, result_type, op))
            self.take(";")
        self.take("}")
        if not returned:
            error("E_RETURN", "Task requires a final return", self.current)
        if self.current.kind != "eof":
            error("E_PARSE", "Unexpected content after task", self.current)
        return Program(name, frozenset(effects), tuple(steps),
                       hashlib.sha256(self.source.encode("utf-8")).hexdigest())


def check(source):
    return Parser(source).parse()
