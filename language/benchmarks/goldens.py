# SPDX-License-Identifier: AGPL-3.0-or-later
"""Deterministic inputs and independently computed goldens for VAL-C-BENCH.

Standard library only. Nothing here reads a candidate's output: goldens are
computed in plain Python from the generated inputs, with explicit 64-bit range
checks, the workload's tokenizer rules and the runtime's canonical artifact
envelope. See design/benchmarks.md.
"""
import hashlib
import json

SEED = 26026
I64_MIN = -(2 ** 63)
I64_MAX = 2 ** 63 - 1
VALUE_BOUND = 2 ** 40
FAMILIES = ("ints", "lists", "text", "durable")
FAMILY_TAGS = {"ints": 1, "lists": 2, "text": 3, "durable": 4}
PROTOCOL_SIZES = {"ints": (1000, 10000, 100000), "lists": (1000, 10000, 100000),
                  "text": (1000, 10000, 100000), "durable": (10, 100, 1000)}
TINY_SIZES = {"ints": (8, 32), "lists": (8, 32), "text": (4, 16), "durable": (2, 4)}
STUB_PREFIX = 240
OPS_PER_EVENT = 5  # remember, derive, compact, recover, publish

VOCABULARY = ("forge", "anvil", "ember", "quiet", "river", "stone", "lantern", "ledger", "proof",
              "café", "naïve", "façade", "Ærø", "straße", "Ωμέγα", "λόγος", "東京", "京都", "日本語",
              "Москва", "Київ", "मुम्बई", "🜂", "😀", "🧭", "étoile", "ﬁord", "Ⅷ", "x²",
              "ten", "10", "-7", "0", "a", "I")
SEPARATORS = (" ", " ", " ", "  ", "\t", "\n", "\r\n", " ")


class SplitMix64:
    """Self-contained PRNG so inputs do not depend on Python's random module."""

    MASK = (1 << 64) - 1

    def __init__(self, seed):
        self.state = seed & self.MASK

    def next_u64(self):
        self.state = (self.state + 0x9E3779B97F4A7C15) & self.MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & self.MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & self.MASK
        return z ^ (z >> 31)

    def below(self, n):
        # Rejection sampling: unbiased for any n < 2**64.
        limit = (1 << 64) - ((1 << 64) % n)
        while True:
            value = self.next_u64()
            if value < limit:
                return value % n

    def int_range(self, low, high):
        return low + self.below(high - low + 1)

    def choice(self, items):
        return items[self.below(len(items))]


def family_rng(family):
    return SplitMix64(SEED * 1000003 + FAMILY_TAGS[family])


def generate_ints(n, family="ints"):
    rng = family_rng(family)
    return [rng.int_range(-VALUE_BOUND, VALUE_BOUND) for _ in range(n)]


def generate_text(n):
    rng = family_rng("text")
    ids, texts = [], []
    for i in range(n):
        count = rng.int_range(3, 12)
        parts = []
        for j in range(count):
            if j:
                parts.append(rng.choice(SEPARATORS))
            parts.append(rng.choice(VOCABULARY))
        ids.append("rec-%06d" % i)
        texts.append("".join(parts))
    return {"ids": ids, "texts": texts, "query": "🜂"}


def generate_events(n):
    rng = family_rng("durable")
    events = []
    for i in range(n):
        count = rng.int_range(20, 60)
        words = [rng.choice(VOCABULARY) for _ in range(count)]
        events.append("event %d: %s" % (i, " ".join(words)))
    return events


def generate(family, n):
    if family in ("ints", "lists"):
        return {"values": generate_ints(n, family)}
    if family == "text":
        return generate_text(n)
    if family == "durable":
        return {"events": generate_events(n)}
    raise ValueError(family)


# ---------------------------------------------------------------- goldens

def checked(value):
    if value < I64_MIN or value > I64_MAX:
        raise OverflowError
    return value


def golden_ints(values):
    total = 0
    try:
        for value in values:
            total = checked(total + value)
    except OverflowError:
        return {"status": "error", "code": "E_OVERFLOW"}
    return {"status": "complete", "value": total}


def golden_lists(values):
    mapped = []
    try:
        for value in values:
            if value % 3 != 0 and value != 0:  # Python % differs in sign; truncated remainder is zero iff divisible
                mapped.append(checked(checked(value * 2) - 1))
        total = 0
        for value in mapped:
            total = checked(total + value)
    except OverflowError:
        return {"status": "error", "code": "E_OVERFLOW"}
    return {"status": "complete", "value": {"kept": len(mapped), "total": total}}


SEPARATOR_CHARS = " \t\n\r\x0b\x0c"


def tokens(text):
    out, current = [], []
    for ch in text:
        if ch in SEPARATOR_CHARS:
            if current:
                out.append("".join(current))
                current = []
        else:
            current.append(ch)
    if current:
        out.append("".join(current))
    return out


def golden_text(ids, texts, query):
    summary = {"records": 0, "tokens": 0, "scalars": 0, "matches": 0, "first_match": "", "longest": 0}
    for record_id, text in zip(ids, texts):
        words = tokens(text)
        summary["records"] += 1
        summary["tokens"] += len(words)
        summary["scalars"] += len(text)
        if query in words:
            summary["matches"] += 1
            if summary["first_match"] == "":
                summary["first_match"] = record_id
        summary["longest"] = max(summary["longest"], len(words))
    return {"status": "complete", "value": summary}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def artifact_id(text, sources=()):
    return "sha256:" + hashlib.sha256(canonical({"text": text, "sources": list(sources)}).encode("utf-8")).hexdigest()


def golden_durable(events):
    derived, outbox, artifacts = [], [], set()
    for text in events:
        source = artifact_id(text)
        prefix = text[:STUB_PREFIX]
        child = artifact_id(prefix, [source])
        artifacts.update((source, child))
        derived.append(child)
        outbox.append(prefix)
    return {"status": "complete", "value": derived, "store": {
        "artifacts": len(artifacts), "events": OPS_PER_EVENT * len(events),
        "intents": len(events), "outbox_texts": outbox}}


def golden(family, inputs):
    if family == "ints":
        return golden_ints(inputs["values"])
    if family == "lists":
        return golden_lists(inputs["values"])
    if family == "text":
        return golden_text(inputs["ids"], inputs["texts"], inputs["query"])
    if family == "durable":
        return golden_durable(inputs["events"])
    raise ValueError(family)


# ---------------------------------------------------------------- cases

def edge_cases():
    """Protocol-required non-timed cases: empty, negative, overflow/error, Unicode."""
    cases = [
        ("ints", "empty", {"values": []}),
        ("ints", "negative", {"values": [-5, -1, -(2 ** 40), -3]}),
        ("ints", "overflow-max", {"values": [I64_MAX, 1]}),
        ("ints", "overflow-min", {"values": [I64_MIN, -1]}),
        ("ints", "boundary-exact", {"values": [I64_MAX - 1, 1, -1, I64_MIN + 1]}),
        ("lists", "empty", {"values": []}),
        ("lists", "negative", {"values": [-3, -4, -5, -6, -7]}),
        ("lists", "overflow-map", {"values": [I64_MAX]}),
        ("lists", "overflow-reduce", {"values": [2 ** 62, 2 ** 62, 2 ** 62]}),
        ("text", "empty", {"ids": [], "texts": [], "query": "forge"}),
        ("text", "whitespace", {"ids": ["w1", "w2", "w3"], "texts": ["", "  \t\n", "\r\n\x0b\x0c "], "query": "forge"}),
        ("text", "unicode", {"ids": ["u1", "u2", "u3", "u4"],
                             "texts": ["\x7f forge\x7f", "a\U0001F702b 🜂", "é é", "forge, forgery forge"],
                             "query": "forge"}),
        ("durable", "empty", {"events": []}),
        ("durable", "unicode", {"events": ["𝔘𝔫𝔦𝔠𝔬𝔡𝔢 \"quoted\" back\\slash \x7f tab\t newline\n 🜂 " + "x" * 300]}),
    ]
    return [{"family": f, "name": n, "size": len(next(iter(i.values()))), "timed": False, "inputs": i}
            for f, n, i in cases]


def timed_cases(sizes):
    cases = []
    for family in FAMILIES:
        for n in sizes[family]:
            cases.append({"family": family, "name": "n%d" % n, "size": n, "timed": True, "inputs": generate(family, n)})
        cases.append({"family": family, "name": "startup", "size": 0, "timed": True, "startup": True,
                      "inputs": generate(family, 0)})
    return cases


def catalog(mode="protocol"):
    sizes = PROTOCOL_SIZES if mode == "protocol" else TINY_SIZES
    cases = timed_cases(sizes) + edge_cases()
    for case in cases:
        case.setdefault("startup", False)
        case["id"] = "%s-%s" % (case["family"], case["name"])
        case["golden"] = golden(case["family"], case["inputs"])
        encoded = json.dumps(case["inputs"], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        case["input_bytes"] = encoded
        case["input_sha256"] = hashlib.sha256(encoded).hexdigest()
    return cases
