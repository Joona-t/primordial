# SPDX-License-Identifier: AGPL-3.0-or-later
"""Versioned, bounded IR. Verification never trusts frontend-inferred result types."""

import struct

from .frontend import Diagnostic, MAX_STEPS, ABSENCE_STATES

MAGIC = b"PRM\x01"
MAX_IR_BYTES = 2 * 1024 * 1024
EFFECT_ORDER = ("store.read", "store.write", "model.call", "outbox.write")
OPS = ("remember", "derive", "compact", "recover", "publish", "absent", "checkpoint", "return")
# Operand types, inferred result, required effect mask. 0=text, 1=artifact,
# 2=recovery, 3=outcome, 4=receipt, 5=knowledge, 6=unit.
RULES = (((0,), 1, 2), ((1,), 1, 7), ((1,), 2, 1), ((2,), 3, 1),
         ((1,), 4, 9), ((0, 0), 5, 0), ((), 6, 0), ((-1,), -1, 0))


def lower(program):
    mask = sum(1 << i for i, effect in enumerate(EFFECT_ORDER) if effect in program.effects)
    data = bytearray(MAGIC + bytes([mask]) + struct.pack("<H", len(program.steps)))
    slots = {}
    for index, step in enumerate(program.steps):
        data.extend((OPS.index(step.op), int(step.required), len(step.args)))
        for arg in step.args:
            if arg.literal:
                raw = arg.value.encode("utf-8")
                data.extend(b"\x00" + struct.pack("<I", len(raw)) + raw)
            else:
                data.extend(b"\x01" + struct.pack("<H", slots[arg.value]))
        if step.name:
            slots[step.name] = index
    result = bytes(data)
    verify(result)
    return result


def invalid(message):
    raise Diagnostic("E_IR", message)


def verify(data):
    """Independent IR walk: types, consumption, arity, effects and control shape."""
    if not isinstance(data, bytes) or len(data) > MAX_IR_BYTES:
        invalid("Invalid IR size or input type")
    offset = 0

    def take(size):
        nonlocal offset
        if offset + size > len(data):
            invalid("Truncated IR")
        result = data[offset:offset + size]
        offset += size
        return result

    def integer(size):
        return int.from_bytes(take(size), "little")

    if take(4) != MAGIC:
        invalid("Unsupported IR magic/version")
    effects, count = integer(1), integer(2)
    if effects & ~15 or not 1 <= count <= MAX_STEPS:
        invalid("Invalid effect mask or instruction count")
    types, consumed = [], set()
    for index in range(count):
        op, required, argc = integer(1), integer(1), integer(1)
        if op >= len(RULES) or required > 1:
            invalid("Unknown instruction or flags")
        expected, result, needed = RULES[op]
        if argc != len(expected) or needed & ~effects:
            invalid("Instruction arity/effect mismatch")
        if required and op != 3:
            invalid("require applies only to recover")
        args, argtypes = [], []
        for _ in range(argc):
            tag = integer(1)
            if tag == 0:
                raw = take(integer(4))
                try:
                    text = raw.decode("utf-8")
                except UnicodeDecodeError:
                    invalid("Invalid UTF-8 literal")
                if len(raw) > 1024 * 1024:
                    invalid("Text exceeds 1 MiB")
                args.append((tag, text))
                argtypes.append(0)
            elif tag == 1:
                slot = integer(2)
                if slot >= index or slot in consumed or types[slot] == 6:
                    invalid("Unknown, consumed or unbound operand")
                args.append((tag, slot))
                argtypes.append(types[slot])
            else:
                invalid("Unknown operand tag")
        for actual, wanted in zip(argtypes, expected):
            if wanted != -1 and actual != wanted:
                invalid("Operand type mismatch")
        if (op == 7) != (index == count - 1):
            invalid("Exactly one final return is required")
        if op == 7:
            if args[0][0] != 1:
                invalid("Return must reference a binding")
            result = argtypes[0]
        if op == 5:
            if (any(tag != 0 for tag, _ in args) or args[0][1] not in ABSENCE_STATES
                    or not args[1][1].strip()):
                invalid("Invalid literal absence state or reason")
        if op == 2:
            consumed.add(args[0][1])
        types.append(1 if required else result)
    if offset != len(data):
        invalid("Trailing IR bytes")
    return {"status": "verified", "ir_version": 1, "steps": count,
            "effects": [effect for i, effect in enumerate(EFFECT_ORDER) if effects & (1 << i)]}
