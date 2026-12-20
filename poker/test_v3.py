"""Offline v3 protocol, concurrency, recovery and reporting checks."""
import json
import tempfile
import threading
import time
import unittest
from collections import Counter
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

from . import accounting, native, v3
from .benchmark import DATA, ROOT, oracle, read_rows, write_rows
from .journal import request_key
from .plan import load_config, manifest, plan
from .run import run
from .score import parse
from .semantic import diagnose

GOOD = '{"win":0.33333333,"tie":0.16666667,"lose":0.50000000}'
WRONG = '{"win":1,"tie":0,"lose":0}'
PROGRAM = "var model = function(){ return hands[0].outcome; };"
OUT = "RESULT_JSON:" + GOOD
USAGE = {"prompt_tokens": 13, "completion_tokens": 7}


def reply(text=PROGRAM, usage=USAGE, stop="stop"):
    return dict(response=text, usage=usage, stop_reason=stop, returned_model="fixture", response_id="fixture")


class Contract(unittest.TestCase):
    def test_direct(self):
        for text in (GOOD, "some prose\n" + GOOD, f"{WRONG}\nFINAL ANSWER: {GOOD}",
                     f"FINAL ANSWER: {WRONG}\nFINAL ANSWER: {GOOD}\nFINAL ANSWER: ???"):
            self.assertEqual(parse(text, "direct", "v3"), json.loads(GOOD))
        for text in (GOOD+GOOD, GOOD+"\nFINAL ANSWER: ???", 'FINAL ANSWER: {"win":1,"tie":0,"lose":0,"lose":0}',
                     '{"win":NaN,"tie":1,"lose":0}', '{"win":0.99999899,"tie":0,"lose":0}'):
            with self.assertRaises(ValueError):
                parse(text, "direct", "v3")
        parse('{"win":0.999999,"tie":0,"lose":0}', "direct", "v3")
        self.assertTrue(v3.compliant("FINAL ANSWER: "+GOOD, "direct"))
        self.assertFalse(v3.compliant(GOOD, "direct"))
        self.assertFalse(v3.compliant("FINAL ANSWER: "+WRONG, "direct"))

    def test_direct_markdown_markers(self):
        for marked in (f"**FINAL ANSWER:** {GOOD}", f"**FINAL ANSWER**: {GOOD}",
                       f"FINAL ANSWER : **{GOOD}**", f"*final answer ：*\n{GOOD}",
                       f"**Final Answer:** **{GOOD}**"):
            with self.subTest(marked=marked):
                # A previous estimate prevents the unmarked fallback from masking a missed marker.
                self.assertEqual(parse(f"{WRONG}\n{marked}", "direct", "v3"), json.loads(GOOD))
                self.assertFalse(v3.compliant(marked, "direct"))

    def test_direct_markdown_validation(self):
        invalid = '{"win":1,"win":0,"tie":0,"lose":0}'
        text = f"FINAL ANSWER: {WRONG}\n**FINAL ANSWER:** {GOOD}\nFINAL ANSWER ： **{invalid}**"
        self.assertEqual(parse(text, "direct", "v3"), json.loads(GOOD))
        for text in (f"{GOOD}\n**FINAL ANSWER ：** ???", f"**FINAL ANSWER:** {invalid}",
                     '**FINAL ANSWER:** {"win":0.5,"tie":0,"lose":0}'):
            with self.assertRaises(ValueError):
                parse(text, "direct", "v3")

    def test_rounding(self):
        answers = read_rows(DATA / "answers.jsonl")[3:]
        self.assertEqual(len(answers), 45)
        zero = 0
        for a in answers:
            p = {k: round(float(Fraction(v)), 8) for k, v in a["posterior"].items()}
            zero += p["tie"] == 0
            self.assertEqual(parse(json.dumps(p), "direct", "v3"), p)
        self.assertEqual(zero, 30)

    def test_extract(self):
        src = "var x = 1;\n" + PROGRAM
        self.assertEqual(v3.source(src), src)
        self.assertEqual(v3.source(f"```js\n{PROGRAM}\n```\n```webppl\n{src}\n```\n```\nmodel\n```"), src)
        self.assertEqual(v3.source("```\na\n```\n```\nb\n```"), "b")
        self.assertEqual(v3.source("```js\n" + src), "")
        self.assertNotIn("RESULT_JSON", v3.feedback("invalid_output", "secret"))
        with self.assertRaises(ValueError):
            v3.feedback("ok", "wrong")

    def test_independent_samples_and_endpoints(self):
        cfg = dict(load_config(), samples=2)
        a, b = list(manifest(cfg, read_rows(DATA/"cases.jsonl")[:1]))[:2]
        key = lambda r, url: request_key(cfg, r, 1, url, [])
        self.assertNotEqual(key(a, "one"), key(b, "one"))
        self.assertNotEqual(key(a, "one"), key(a, "two"))
        self.assertNotEqual(key(a, "one"), key(dict(a, system="changed"), "one"))

    def test_cost_and_usage(self):
        self.assertEqual(accounting.tokens(dict(input_tokens=1, output_tokens=2, cache_read_input_tokens=3,
                                                cache_creation_input_tokens=4)), 10)
        cached = dict(prompt_tokens=10, completion_tokens=12, prompt_tokens_details={"cached_tokens": 3},
                      completion_tokens_details={"reasoning_tokens": 6})
        self.assertEqual(accounting.tokens(cached), 22)
        self.assertEqual(accounting.reasoning(cached), 6)
        self.assertEqual(accounting.price([1, .05, 1.25, 5], cached), 67150)
        self.assertIsNone(accounting.tokens(None))
        self.assertEqual(accounting.tokens(dict(totalTokens=12)), 12)

    def test_native_errors(self):
        for status, code, expected in [(429, 1113, "funds"), (402, None, "funds"), (403, "", "auth"),
                                       (429, "insufficient_quota", "funds"), (429, "1302", "rate"),
                                       (429, 1305, "rate"), (503, "", "transient")]:
            self.assertEqual(native.classify(status, {"error": {"code": code}}).kind, expected)

    def test_counterfactual(self):
        first = read_rows(DATA/"cases.jsonl")[0]
        def execute(code, case):
            return "ok", "RESULT_JSON:" + json.dumps({
                k: float(Fraction(v)) for k, v in oracle(case)["posterior"].items()})
        item = dict(source=PROGRAM, request_id="test", attempt=1)
        with patch("poker.isolated.execute_model", side_effect=execute):
            self.assertEqual([r["classification"] for r in diagnose(item, first)], ["pass", "pass"])
        with patch("poker.isolated.execute_model", side_effect=[("ok", OUT), ("runtime", "")]):
            self.assertEqual([r["classification"] for r in diagnose(item, first)], ["pass", "execution_failure"])


class Collection(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)/"p01"
        plan(ROOT/"protocol.json", self.folder, "P01")
        self.enterContext(patch("poker.native.credentials", side_effect=lambda n: ("offline-"+n, "fake")))
        self.enterContext(patch("poker.isolated.preflight"))
        self.enterContext(patch("poker.run.sleep"))
        self.send = self.enterContext(patch("poker.native.send", return_value=reply()))
        self.execute = self.enterContext(patch("poker.isolated.execute_model", return_value=("ok", OUT)))

    def read(self, name):
        return read_rows(self.folder/(name+".jsonl"))

    def summary(self):
        return next(r for r in self.read("summary") if r["model"] == "deepseek" and r["breakdown"] == "all")

    def test_markdown_direct_grade_and_compliance(self):
        self.send.return_value = reply(f"**FINAL ANSWER:** {GOOD}")
        run(self.folder, "deepseek", True, 1, workers=1)
        direct = self.summary()["direct"]
        self.assertEqual(direct["final_accuracy"]["count"], 1)
        self.assertEqual(direct["final_format"]["count"], 0)
        self.assertEqual(self.send.call_count, 1)
        self.execute.assert_not_called()

    def test_feedback_timeout_and_truncation(self):
        self.send.side_effect = [reply("FINAL ANSWER: "+GOOD, stop="length"), reply("", stop="length"),
                                 TimeoutError(), reply(PROGRAM, stop="max_tokens")]
        self.execute.side_effect = [("missing_output", "private"), ("ok", OUT)]
        run(self.folder, "deepseek", True, 4, workers=1)
        self.assertEqual(len(self.read("failures")), 1)
        self.assertEqual(len(self.read("calls")), 3)
        self.assertEqual(self.read("reservations")[2]["key"], self.read("reservations")[3]["key"])
        self.assertEqual(self.read("spending")[0]["uncertain"], 1)
        self.assertTrue(all(a["truncated"] for a in self.read("responses")))
        row = self.summary()
        self.assertEqual(row["direct"]["final_accuracy"]["count"], 1)
        self.assertIsNone(row["direct"]["repair_tokens"])
        web = row["webppl"]
        self.assertEqual((web["first_accuracy"]["count"], web["final_accuracy"]["count"]), (0, 1))
        self.assertEqual(web["repair_tokens"], 20)
        self.assertEqual(web["execution_success"]["percent"], 0)
        self.assertEqual(web["repair_recovery"]["percent"], 100)
        self.assertEqual(web["incomplete"], 2)
        self.assertTrue(all(t["sample"] == 0 for t in self.read("team")))
        self.assertNotIn("private", self.read("calls")[-1]["input"])

    def test_exhaustion_and_incomplete(self):
        self.send.return_value = reply(usage=None)
        self.execute.side_effect = [("invalid_output", "x"), ("timeout", ""), ("runtime", "bad")]
        run(self.folder, "deepseek", True, 3, workers=1)
        self.assertEqual(self.summary()["webppl"]["evaluated"], 0)
        run(self.folder, "deepseek", True, 1, workers=1)
        web = self.summary()["webppl"]
        self.assertEqual(web["evaluated"], 1)
        self.assertIsNone(web["repair_tokens"])
        self.assertEqual(web["missing_repair_usage"], 2)
        self.assertEqual(web["repair_recovery"]["percent"], 0)
        self.assertIsNone(web["tvd_valid_mean"])

    def test_wrong_valid_no_repair(self):
        self.execute.return_value = "ok", "RESULT_JSON:" + WRONG
        run(self.folder, "deepseek", True, 2, workers=1)
        web = self.summary()["webppl"]
        self.assertEqual(web["execution_success"]["percent"], 100)
        self.assertEqual(web["final_accuracy"]["percent"], 0)
        self.assertEqual(web["repair_tokens"], 0)
        self.assertIsNone(web["repair_recovery"]["percent"])

    def test_rate_and_funds(self):
        def send(name, *args):
            if name == "glm":
                raise native.TransportError("funds", 429)
            if name == "claude":
                raise native.TransportError("auth", 401)
            if name == "deepseek":
                raise native.TransportError("rate", 429)
            return reply()
        self.send.side_effect = send
        run(self.folder, "all", True, 60, per_provider=12)
        self.assertEqual(len(self.read("calls")), 12)
        failures = self.read("failures")
        self.assertTrue(1 <= sum(r["kind"] == "funds" for r in failures) <= 3)
        self.assertTrue(1 <= sum(r["kind"] == "auth" for r in failures) <= 2)
        self.assertEqual(min(r["workers"] for r in failures if r["kind"] == "rate"), 1)
        self.assertFalse(any(r["attempt"] > 1 for r in failures))

    def test_concurrency_and_resume(self):
        lock = threading.Lock()
        active, peaks = Counter(), Counter()
        def track(which):
            with lock:
                active[which] += 1
                peaks[which] = max(peaks[which], active[which])
            time.sleep(.015)
            with lock:
                active[which] -= 1
        def send(name, *args):
            track(name)
            return reply()
        def execute(*args):
            track("docker")
            return "ok", OUT
        self.send.side_effect, self.execute.side_effect = send, execute
        run(self.folder, "all", True, 17, per_provider=6, docker_jobs=1)
        self.assertEqual(self.send.call_count, 17)
        self.assertLessEqual(max(Counter(a["provider"] for a in self.read("calls")).values()), 6)
        run(self.folder, "all", True, 96, docker_jobs=1)
        run(self.folder, "all", True, 96, docker_jobs=1)
        self.assertEqual(self.send.call_count, 48)
        self.assertEqual(len({a["request_id"] for a in self.read("responses")}), 48)
        self.assertGreater(max(peaks.values()), 1)
        self.assertEqual(peaks["docker"], 1)
        for name, cap in dict(claude=2, gpt=2, glm=3, deepseek=4).items():
            self.assertLessEqual(peaks[name], cap)

    def test_budget_in_flight(self):
        self.send.side_effect = lambda *args: reply(usage=None)
        budgets = {"deepseek": {"limit": .20, "account": "personal"}}
        run(self.folder, "deepseek", True, 10, budgets=budgets)
        run(self.folder, "deepseek", True, 10, budgets=budgets)
        with self.assertRaisesRegex(ValueError, "currency budget"):
            run(self.folder, "deepseek", True, 10)
        self.assertEqual(self.send.call_count, 1)
        self.assertEqual(self.read("spending")[0]["account"], "personal")
        self.assertGreater(self.read("spending")[0]["held_nano"], 0)

    def test_tamper_and_reservations(self):
        run(self.folder, "deepseek", True, 1, workers=1)
        reservations = self.read("reservations")
        write_rows(self.folder/"reservations.jsonl", [dict(reservations[0], key="changed")])
        with self.assertRaises(ValueError):
            run(self.folder, "deepseek", True, 1)
        write_rows(self.folder/"reservations.jsonl", reservations)
        write_rows(self.folder/"calls.jsonl", [])
        write_rows(self.folder/"responses.jsonl", [])
        with self.assertRaisesRegex(ValueError, "Unresolved"):
            run(self.folder, "deepseek", True, 1)
        self.assertEqual(self.send.call_count, 1)
