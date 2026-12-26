# SPDX-License-Identifier: AGPL-3.0-or-later
"""Typed model results on the reference engine (design/typed-derive-research.md, B1):
`derive_i64`, `derive_bool`, `derive_choice` validate the answer at the boundary, journal a
rejected answer as an `invalid-answer` marker, re-issue the call up to MAX_INVALID times in the
same run, return Err("E_MODEL_SHAPE") after that, never coerce, and replay the typed value."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

LANGUAGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LANGUAGE))

from primordial.capabilities import Capabilities  # noqa: E402
from primordial.concurrency import Budget  # noqa: E402
from primordial.frontend import Diagnostic  # noqa: E402
from primordial.general import check_source  # noqa: E402
from primordial.general_runtime import MAX_INVALID, execute_general, holder_alive, inspect_general, runtime_intrinsics  # noqa: E402
from primordial.providers import OfflineProvider, ProviderResult  # noqa: E402

EFFECTS = ["store.write", "store.read", "model.call"]
I64 = 'module main; task main(q: Text) -> Outcome<I64> effects [store.write, store.read, model.call] { return derive_i64(remember(q)); }'
BOOL = 'module main; task main(q: Text) -> Outcome<Bool> effects [store.write, store.read, model.call] { return derive_bool(remember(q)); }'
CHOICE = 'module main; task main(q: Text) -> Outcome<Text> effects [store.write, store.read, model.call] { return derive_choice(remember(q), ["crash", "docs", "perf"]); }'
BAD_CHOICE = 'module main; task main(q: Text) -> Outcome<Text> effects [store.write, store.read, model.call] { return derive_choice(remember(q), ["a", "a"]); }'


FAULT = object()  # a scripted provider failure before any response


class Scripted(OfflineProvider):
    identity = "typed-derive-fixture-v1"

    def __init__(self, answers):
        self.answers = list(answers)
        self.prompts = []
        self.schemas = []

    def derive(self, text, **kw):
        self.prompts.append(text)
        self.schemas.append(kw.get("schema"))
        answer = self.answers.pop(0)
        if answer is FAULT:
            raise Diagnostic("E_PROVIDER_EXIT", "Provider exited with code 1")
        return ProviderResult(answer, {"fixture": True})


class TypedDeriveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "store.sqlite"

    def tearDown(self):
        self.tmp.cleanup()

    def run_program(self, source, answers, q="question", budget=None, run_id="run"):
        adapter = Scripted(answers)
        program = check_source(source, intrinsics=runtime_intrinsics())
        kwargs = {"adapter": adapter}
        if budget:
            kwargs["budget"] = budget
        result = execute_general(program, {"q": q}, self.db, run_id, Capabilities.unrestricted_names(EFFECTS), **kwargs)
        return result, adapter

    def test_i64_valid_answer_is_typed_and_the_prompt_carries_the_shape(self):
        result, adapter = self.run_program(I64, [" 550 "])
        self.assertEqual(result["result"], {"$type": "Outcome<I64>", "tag": "Ok", "values": [550]})
        self.assertTrue(adapter.prompts[0].endswith("Reply with a single integer and nothing else."))
        state = inspect_general(self.db, "run")
        self.assertEqual(state["retries"], [])
        receipt = json.loads(state["provider_receipts"][0]["body"])
        self.assertEqual(receipt["shape"], "Ok")
        self.assertTrue(receipt["answer_artifact"].startswith("sha256:"))

    def test_invalid_answers_are_journaled_reissued_and_never_coerced(self):
        answers = ["3.50 + 2.00 = 5.50 → 550\n\n550", "550 cents", "550"]
        result, adapter = self.run_program(I64, answers)
        self.assertEqual(result["result"]["values"], [550])
        self.assertEqual(len(adapter.prompts), 3)
        state = inspect_general(self.db, "run")
        self.assertEqual([json.loads(r["identity"])["kind"] for r in state["retries"]], ["invalid-answer", "invalid-answer"])
        self.assertEqual([json.loads(r["identity"])["attempt"] for r in state["retries"]], [2, 3])
        self.assertIn("550 cents", json.loads(state["retries"][1]["identity"])["text"])
        self.assertEqual(state["uncertain"], [])
        self.assertEqual(json.loads(state["provider_receipts"][0]["body"])["shape"], "Ok")

    def test_exhausted_bound_is_err_model_shape_and_replays(self):
        answers = ["one", "two", "three"]
        result, adapter = self.run_program(I64, answers)
        self.assertEqual(result["result"], {"$type": "Outcome<I64>", "tag": "Err", "values": ["E_MODEL_SHAPE"]})
        self.assertEqual(len(adapter.prompts), MAX_INVALID + 1)
        state = inspect_general(self.db, "run")
        # Two markers for the two re-issues; the last rejected answer lives in the receipt (review 2, F5).
        self.assertEqual(len(state["retries"]), 2)
        receipt = json.loads(state["provider_receipts"][0]["body"])
        self.assertEqual((receipt["shape"], receipt["reason"]), ("Err", "not a single integer"))
        again, adapter2 = self.run_program(I64, ["99"])
        self.assertEqual(again["result"]["tag"], "Err")
        self.assertEqual(adapter2.prompts, [], "replay makes no call and keeps the recorded Err")

    def test_reissues_count_against_the_call_budget(self):
        with self.assertRaises(Diagnostic) as caught:
            self.run_program(I64, ["x", "y", "z"], budget=Budget(calls=2))
        self.assertEqual(caught.exception.code, "E_BUDGET")

    def test_invalid_answer_bound_zero_is_err_at_once(self):
        result, adapter = self.run_program(I64, ["nope", "7"], budget=Budget(calls=5, invalid_answers=0))
        self.assertEqual(result["result"]["tag"], "Err")
        self.assertEqual(len(adapter.prompts), 1)
        state = inspect_general(self.db, "run")
        self.assertEqual(state["retries"], [], "the only rejected answer is not re-issued, so it is in the receipt, not a marker")
        self.assertEqual(json.loads(state["provider_receipts"][0]["body"])["reason"], "not a single integer")

    def test_bool_and_choice_accept_case_insensitively_and_reject_otherwise(self):
        result, _ = self.run_program(BOOL, ["TRUE"])
        self.assertEqual(result["result"]["values"], [True])
        result, adapter = self.run_program(CHOICE, ["Docs."[:-1].upper()], run_id="c1")
        self.assertEqual(result["result"]["values"], ["docs"])
        result, adapter = self.run_program(CHOICE, ["wrong-output", "maybe", "perf"], run_id="c2")
        self.assertEqual(result["result"]["values"], ["perf"])
        self.assertEqual(len(adapter.prompts), 3)
        self.assertTrue(adapter.prompts[0].endswith("nothing else: crash, docs, perf."))

    def test_typed_calls_hand_the_adapter_a_schema_and_accept_its_structured_answer(self):
        # Provider-side half (B1): the schema names one object with an `answer` member; the CLI
        # returns that object as JSON text in `result`, which validates like plain text does.
        result, adapter = self.run_program(I64, ['{"answer": 550}'])
        self.assertEqual(result["result"]["values"], [550])
        self.assertEqual(adapter.schemas, [{"type": "object", "properties": {"answer": {"type": "integer"}}, "required": ["answer"], "additionalProperties": False}])
        result, adapter = self.run_program(CHOICE, ['{"answer": "Docs"}'], run_id="c3")
        self.assertEqual(result["result"]["values"], ["docs"])
        self.assertEqual(adapter.schemas[0]["properties"]["answer"], {"type": "string", "enum": ["crash", "docs", "perf"]})
        result, adapter = self.run_program(I64, ['{"answer": "550"}', '{"answer": 5.5}', '{"answer": 42}'], run_id="c4")
        self.assertEqual(result["result"]["values"], [42], "a string or a float in the answer member is not an I64")
        self.assertEqual(len(adapter.prompts), 3)

    def test_a_provider_fault_does_not_consume_an_invalid_answer_slot(self):
        # Review finding 1 (2026-11-05): faults and invalid answers have separate bounds; a fault
        # between an invalid answer and a valid one must not end the call early.
        result, adapter = self.run_program(I64, ["x", FAULT, "7"], budget=Budget(calls=10, invalid_answers=1))
        self.assertEqual(result["result"]["values"], [7], result)
        kinds = [json.loads(r["identity"])["kind"] for r in inspect_general(self.db, "run")["retries"]]
        self.assertEqual(kinds, ["invalid-answer", "provider-fault"])
        result, adapter = self.run_program(I64, [FAULT, "5"], budget=Budget(calls=10, invalid_answers=0), run_id="z")
        self.assertEqual(result["result"]["values"], [5], "no invalid slots still allows the provider-fault re-issue")
        result, adapter = self.run_program(I64, [FAULT, FAULT, "x", "7"], run_id="w")
        self.assertEqual(result["result"]["values"], [7])

    def test_trimming_is_the_language_whitespace_set_only(self):
        result, _ = self.run_program(I64, [" \t7\r\n"])
        self.assertEqual(result["result"]["values"], [7])
        result, _ = self.run_program(I64, ["\x1f7", "\u00a07", "7"], run_id="c")
        self.assertEqual(result["result"]["values"], [7], "control and non-breaking spaces are not trimmed")
        kinds = [json.loads(r["identity"])["kind"] for r in inspect_general(self.db, "c")["retries"]]
        self.assertEqual(kinds, ["invalid-answer", "invalid-answer"])
        self.assertTrue(all(holder_alive({"pid": p, "token": "t"}) for p in (2**31, 2**32 + 1, 2**63 - 1)), "pids the platform cannot express are alive (review 2, F4)")
        result, _ = self.run_program(I64, ['{"answer": NaN}', "{\"answer\": 7}"], run_id="n")  # noqa
        self.assertEqual(result["result"]["values"], [7])
        self.assertEqual(json.loads(inspect_general(self.db, "n")["retries"][0]["identity"])["reason"], "not a JSON object")

    def test_every_marker_is_charged_and_the_final_answer_costs_nothing(self):
        # Three rejected answers need the intent plus two re-issue markers: a budget of three
        # completes with Err; a budget of two refuses the second re-issue with E_BUDGET.
        result, adapter = self.run_program(I64, ["a", "b", "c"], budget=Budget(calls=3))
        self.assertEqual(result["result"]["tag"], "Err")
        self.assertEqual(len(inspect_general(self.db, "run")["retries"]), 2)
        with self.assertRaises(Diagnostic) as caught:
            self.run_program(I64, ["a", "b", "c"], budget=Budget(calls=2), run_id="two")
        self.assertEqual(caught.exception.code, "E_BUDGET")

    def test_a_provider_fault_under_an_exhausted_budget_is_e_budget(self):
        # Review 2, F1: the marker's budget refusal must not be rewrapped as uncertain.
        with self.assertRaises(Diagnostic) as caught:
            self.run_program(I64, [FAULT, "7"], budget=Budget(calls=1))
        self.assertEqual(caught.exception.code, "E_BUDGET")
        state = inspect_general(self.db, "run")
        self.assertEqual((len(state["intents"]), state["retries"], len(state["uncertain"])), (1, [], 1))

    def test_option_validation_uses_the_language_whitespace_set(self):
        # Review 2, F2: an option wrapped in a control character is a valid, distinct option on both engines.
        src = 'module main; task main(q: Text) -> Outcome<Text> effects [store.write, store.read, model.call] { return derive_choice(remember(q), ["\\u001cdocs", "perf"]); }'
        result, _ = self.run_program(src, ["perf"])
        self.assertEqual(result["result"]["values"], ["perf"])

    def test_a_live_holder_in_this_process_is_never_duplicated(self):
        # Review finding f: the "runner may be alive" rule had no test. Host A blocks inside its
        # call; host B on the same run in this process sees A's live token and refuses.
        import threading
        program = check_source(I64, intrinsics=runtime_intrinsics())
        caps = Capabilities.unrestricted_names(EFFECTS)
        started, release = threading.Event(), threading.Event()

        class Blocking(OfflineProvider):
            identity = "typed-derive-fixture-v1"

            def derive(self, text, **kw):
                started.set()
                release.wait(10)
                return ProviderResult("7", {"fixture": True})
        outcome = {}

        def first():
            outcome["a"] = execute_general(program, {"q": "q"}, self.db, "run", caps, adapter=Blocking())
        worker = threading.Thread(target=first)
        worker.start()
        self.assertTrue(started.wait(10))
        with self.assertRaises(Diagnostic) as caught:
            execute_general(program, {"q": "q"}, self.db, "run", caps, adapter=Blocking())
        self.assertEqual(caught.exception.code, "E_EFFECT_UNCERTAIN")
        release.set()
        worker.join(10)
        self.assertEqual(outcome["a"]["result"]["values"], [7])
        self.assertEqual(inspect_general(self.db, "run")["retries"], [])

    def test_choice_options_are_checked(self):
        with self.assertRaises(Diagnostic) as caught:
            self.run_program(BAD_CHOICE, ["a"])
        self.assertEqual(caught.exception.code, "E_ARGUMENT")

    def test_restart_after_lost_receipt_retries_and_journals_both_kinds_of_marker(self):
        program = check_source(I64, intrinsics=runtime_intrinsics())
        caps = Capabilities.unrestricted_names(EFFECTS)

        def lose(phase, address):
            if phase == "after_response":
                raise RuntimeError("lost")
        with self.assertRaises(Diagnostic) as caught:
            execute_general(program, {"q": "q"}, self.db, "run", caps, adapter=Scripted(["7"]), fault=lose)
        self.assertEqual(caught.exception.code, "E_EFFECT_UNCERTAIN")
        result = execute_general(program, {"q": "q"}, self.db, "run", caps, adapter=Scripted(["nope", "8"]))
        self.assertEqual(result["result"]["values"], [8])
        kinds = [json.loads(r["identity"])["kind"] for r in inspect_general(self.db, "run")["retries"]]
        self.assertEqual(kinds, ["retry", "invalid-answer"])


if __name__ == "__main__":
    unittest.main()
