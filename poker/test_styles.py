"""Offline invariants for the two-street style supplement."""
import json
import tempfile
import unittest
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
from unittest.mock import patch

from . import styles, v3
from .benchmark import DATA, ROOT, read_rows, write_rows
from .plan import load_config, manifest, plan, style_config
from .report import summaries, team
from .run import run
from .score import checked_plan, evaluate, score


class StyleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = styles.verify()
        cls.requests = list(manifest(style_config(), cls.cases))
        cls.answers = {c["id"]: styles.oracle(c) for c in cls.cases}

    def test_selection_and_turn_helpers(self):
        boards = read_rows(styles.DIRECTORY / "positions.jsonl")
        self.assertEqual([p["source_row"] for p in boards],
                         [5936, 5591, 982, 2165, 8614, 8398, 2058, 1159, 6605])
        self.assertEqual(len(self.cases), 20)
        self.assertFalse({frozenset(p["board"]) for p in boards} & styles.baseline_boards())
        labels = [styles.stratum(c, c["turn_action"]) for c in self.cases[4::2]]
        self.assertEqual(labels, ["switch", "switch", "fold", "call"] * 2)
        boards[0]["hands"][0]["turnCategory"] = "quads"
        with self.assertRaises(ValueError):
            list(styles.cases(boards))

    def test_exact_pilot_and_equal_style_rates(self):
        self.assertEqual([round(float(F(self.answers[c["id"]]["call_ev"])), 2) for c in self.cases[:4]],
                         [7.41, -1.01, -9.14, 4.21])
        for a in self.answers.values():
            self.assertEqual(sum(map(F, a["posterior"].values())), 1)
        # Drawing style once or twice makes no difference when both styles act alike.
        equal = [(5, 5), (19, 19), (55, 55), (88, 88)]
        with patch.object(styles, "RATES", equal):
            for a, b in zip(self.cases[::2], self.cases[1::2], strict=True):
                self.assertEqual(styles.oracle(a)["posterior"], styles.oracle(b)["posterior"])

    def test_prompt_pairs_and_public_fields(self):
        for a, b in zip(self.cases[::2], self.cases[1::2], strict=True):
            for method in ("direct", "webppl"):
                system, x = v3.prompt(a, method)
                other, y = v3.prompt(b, method)
                self.assertEqual(system, other)
                self.assertEqual(x.replace(styles.RULES["independent"], styles.RULES["persistent"]), y)
                self.assertIn(styles.problem(a), x)
                for forbidden in ("source_row", "call_ev", "optimal", "switch", a["id"]):
                    self.assertNotIn(forbidden, x)
            prefix = "var hands = JSON.parse("
            harness = v3.harness("", a, "tag")
            self.assertEqual(harness, v3.harness("", b, "tag"))
            table = json.loads(json.loads(harness.splitlines()[0].removeprefix(prefix).removesuffix(");")))
            self.assertEqual(table, a["hands"])
            self.assertEqual(set(table[0]), set(styles.FIELDS))

    def test_native_plan_and_separation(self):
        self.assertEqual(len({r["request_id"] for r in self.requests}), 320)
        self.assertEqual(Counter(r["split"] for r in self.requests), {"pilot": 64, "evaluation": 256})
        self.assertEqual(len({r["prompt"] for r in self.requests}), 40)
        base = list(manifest(load_config(), read_rows(DATA / "cases.jsonl")[:1]))
        for i, r in enumerate(self.requests):
            for k in ("model", "thinking", "sample", "system", "method", "route", "model_id",
                      "native_control_preview", "timeout_s", "token_limit", "temperature"):
                self.assertEqual(r[k], base[i % 16][k])
        with self.assertRaises(ValueError):
            list(manifest(load_config(), self.cases))
        with self.assertRaises(ValueError):
            list(evaluate(base + self.requests, [], 2))

    @patch("poker.native.credentials", side_effect=AssertionError("Unexpected credentials"))
    @patch("poker.isolated.preflight", side_effect=AssertionError("Unexpected Docker"))
    def test_selectors_and_tamper(self, docker, credentials):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "styles"
            plan(ROOT / "protocol.json", directory, supplement=True)
            self.assertEqual(checked_plan(directory)[1], self.requests)
            for selection in ("pilot", "evaluation", "S00"):
                run(directory, "all", position=selection)
            for selection in (None, "P01"):
                with self.assertRaises(ValueError):
                    run(directory, "all", True, 1, selection)
            with self.assertRaises(FileExistsError):
                plan(ROOT / "protocol.json", directory, supplement=True)
            write_rows(directory / "requests.jsonl", self.requests[:-1])
            with self.assertRaises(ValueError):
                checked_plan(directory)
            docker.assert_not_called()
            credentials.assert_not_called()

    def records(self):
        for r in self.requests:
            prob = self.answers[r["case_id"]]["posterior"]
            obj = "{" + ", ".join(f'"{k}":{float(F(v)):.8f}' for k, v in prob.items()) + "}"
            prefix = "FINAL ANSWER: " if r["method"] == "direct" else "RESULT_JSON:"
            yield dict(request_id=r["request_id"], attempt=1, status="ok", text=prefix+obj)

    def test_full_report_and_pilot_histories(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test"
            plan(ROOT / "protocol.json", path, supplement=True)
            write_rows(path / "fixture.jsonl", self.records())
            score(path, path / "fixture.jsonl")
            team_rows = read_rows(path / "team.jsonl")
            self.assertEqual(len(team_rows), 320)
            self.assertTrue(all(r["complete"] and r["grade"]["tvd_pass"] for r in team_rows))
            summaries_all = [s for s in read_rows(path / "summary.jsonl") if s["breakdown"] == "all"]
            self.assertEqual(len(summaries_all), 16)
            for s in summaries_all:
                if s["split"] == "pilot":
                    self.assertEqual(s["paired"], 4)
                    self.assertIsNone(s["bootstrap"])
                    self.assertNotIn("boards", s["webppl"])
                else:
                    self.assertEqual(s["paired"], 16)
                    self.assertEqual((s["bootstrap"]["positions"], s["bootstrap"]["draws"]), (8, 10000))
                    self.assertEqual(s["bootstrap"]["delta_pp"], 0)
                    for m in ("direct", "webppl"):
                        b = s[m]["boards"]
                        self.assertEqual(b["both_correct"]["count"], 8)
                        for label in ("switch", "unchanged"):
                            self.assertEqual(b[label+"_both_decisions"]["count"], 4)
            shifts = read_rows(path / "contrasts.jsonl")
            self.assertEqual(len(shifts), 320)
            self.assertTrue(all(r["both_correct"] and r["both_decisions"] for r in shifts))
            for r in shifts:
                self.assertAlmostEqual(r["expected_shift"]["win"], r["predicted_shift"]["win"], places=7)
            pilot = [r for r in shifts if r["split"] == "pilot"]
            self.assertEqual(Counter(r["turn_action"] for r in pilot), {"check": 32, "bet": 32})

    def test_invalid_and_incomplete_denominators(self):
        req = [r for r in self.requests if r["split"] == "evaluation"
               and r["model_id"] == "deepseek-flash" and r["thinking"] == "off"]
        records = [a for a in self.records() if a["request_id"] in {r["request_id"] for r in req}]
        records[0]["text"] = "no answer"
        def overall():
            grades = list(evaluate(req, records, 2))
            return next(summaries(team(req, grades, records, [], [])))
        full = overall()
        self.assertEqual(full["bootstrap"]["delta_pp"], 6.25)
        self.assertEqual(full["direct"]["boards"]["switch_both_decisions"]["count"], 3)
        self.assertEqual(full["direct"]["boards"]["both_correct"]["denominator"], 8)
        records.pop()
        partial = overall()
        self.assertIsNone(partial["bootstrap"])
        self.assertEqual(partial["webppl"]["boards"]["both_correct"]["denominator"], 7)
        self.assertEqual(partial["webppl"]["boards"]["unchanged_both_decisions"]["denominator"], 3)

    def test_evaluation_runner_stays_out_of_pilot(self):
        def fake_reply(name, url, key, r, messages):
            self.assertEqual(r["split"], "evaluation")
            self.assertEqual(len(messages), 1)
            text = ("var model = function(){return hands[0].outcome;};"
                    if r["method"] == "webppl" else fixture[r["request_id"]])
            return dict(response=text, stop_reason="stop", returned_model=r["model_id"],
                        response_id=r["request_id"], usage=dict(prompt_tokens=75, completion_tokens=25))

        def output(code, c):
            self.assertIn("turnCategory", c["hands"][0])
            return "ok", by_case[c["id"]]

        fixture = {r["request_id"]: r["text"] for r in self.records()}
        by_case = {r["case_id"]: fixture[r["request_id"]] for r in self.requests if r["method"] == "webppl"}
        with (tempfile.TemporaryDirectory() as tmp,
              patch("poker.native.credentials", return_value=("offline", "fixture")),
              patch("poker.native.send", side_effect=fake_reply) as send,
              patch("poker.isolated.preflight"), patch("poker.isolated.execute_model", side_effect=output)):
            directory = Path(tmp) / "styles"
            plan(ROOT / "protocol.json", directory, supplement=True)
            run(directory, "all", True, 512, "evaluation", per_provider=128)
            self.assertEqual(send.call_count, 256)
            for r in read_rows(directory / "team.jsonl"):
                self.assertEqual(r["complete"], r["split"] == "evaluation")
                self.assertEqual(r["grade"]["tvd_pass"], r["complete"])
                self.assertEqual(r["table_schema"], "turn-river-v1")
