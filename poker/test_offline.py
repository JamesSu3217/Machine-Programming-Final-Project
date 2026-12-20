import json
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

from .benchmark import DATA, ROOT, OUTCOMES, oracle, read_rows, write_rows, validate
from .plan import load_config, manifest, plan, repair_prompt
from .score import evaluate, metrics, parse, score


class OfflineChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_rows(DATA / "cases.jsonl")
        cls.rows = list(manifest(load_config(), cls.cases))

    def test_probabilities_and_policy_controls(self):
        for c in self.cases:
            dist = {k: F(v) for k, v in oracle(c)["posterior"].items()}
            self.assertEqual(sum(dist.values()), 1)
            if c["policy"] == "random":
                n = sum(h["weight"] for h in c["hands"])
                for k in OUTCOMES:
                    w = sum(h["weight"] for h in c["hands"] if h["outcome"] == k)
                    self.assertEqual(dist[k], F(w, n))
        # Toy case with distinct weighting rules and a split pot.
        toy = dict(id="toy", pot=100, bet=50, hands=[
            dict(weight=2, category="pair", outcome="win"),
            dict(weight=1, category="pair", outcome="tie"),
            dict(weight=1, category="straight", outcome="lose")])
        self.assertEqual(oracle(dict(toy, policy="private"))["posterior"],
                         {"win": "1/3", "tie": "1/6", "lose": "1/2"})
        self.assertEqual(oracle(dict(toy, policy="omniscient"))["posterior"],
                         {"win": "1/7", "tie": "2/7", "lose": "4/7"})
        self.assertEqual(oracle(dict(toy, policy="random"))["call_ev"], "75")

    def test_blockers(self):
        c = self.cases[0]
        hand = dict(c["hands"][0], cards=c["hero"])
        with self.assertRaises(ValueError):
            validate(dict(c, hands=[hand]))

    def test_plan_pairing(self):
        self.assertEqual(len(self.rows), 768)
        self.assertEqual(len({r["request_id"] for r in self.rows}), 768)
        self.assertEqual(len({r["prompt"] for r in self.rows}), 96)
        self.assertTrue(all(r["route"] == "native" and "call_ev" not in r["prompt"]
                            and "source_row" not in r["prompt"] for r in self.rows))
        cfg = dict(load_config(), samples=2, python_control=True)
        self.assertEqual(len(list(manifest(cfg, self.cases[:3]))), 144)

    def test_extraction(self):
        good = '{"win":0.7,"tie":0,"lose":0.3}'
        self.assertEqual(parse("Answer " + good, "direct", "recovered")["win"], .7)
        for text in ("Answer " + good, good + good, '{"win":true,"tie":0,"lose":0}',
                     '{"win":1,"win":0,"tie":0,"lose":1}',
                     '{"win":0.9,"tie":0,"lose":0}', '{"win":NaN,"tie":0,"lose":1}'):
            with self.assertRaises(ValueError):
                parse(text, "direct", "strict")
        with self.assertRaises(ValueError):
            parse(good + good, "direct", "recovered")
        with self.assertRaises(ValueError):
            parse(("RESULT_JSON:" + good + "\n") * 2, "webppl", "strict")

    def test_decision_and_regret(self):
        c = self.cases[0]
        wrong = metrics(c, oracle(c), dict(win=0, tie=0, lose=1))
        self.assertEqual(wrong["regret"], 37.5)
        self.assertFalse(wrong["decision_correct"])
        tie = next(c for c in self.cases if oracle(c)["call_ev"] == "0")
        for win in (0, 1):
            result = metrics(tie, oracle(tie), dict(win=win, tie=0, lose=1-win))
            self.assertTrue(result["decision_correct"])
            self.assertEqual(result["regret"], 0)

    def test_repairs(self):
        req = self.rows[1]
        self.assertEqual(req["method"], "webppl")
        bad = dict(request_id=req["request_id"], attempt=1, status="syntax")
        ok = dict(request_id=req["request_id"], attempt=2, status="ok",
                  text='RESULT_JSON:{"win":0,"tie":0,"lose":1}')
        result = list(evaluate([req], [bad, ok], 1))
        self.assertFalse(result[0]["valid"])
        self.assertTrue(result[-1]["valid"])
        self.assertFalse(result[-1]["decision_correct"])
        with self.assertRaises(ValueError):
            list(evaluate([req], [bad, ok], None))
        with self.assertRaises(ValueError):
            list(evaluate([req], [dict(ok, attempt=1), ok], 1))
        with self.assertRaises(ValueError):
            repair_prompt("webppl", "wrong_answer")

    def test_end_to_end_synthetic(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "synthetic"
            plan(ROOT / "protocol.json", folder)
            gold = {c["id"]: oracle(c) for c in self.cases}
            records = []
            for req in self.rows:
                dist = gold[req["case_id"]]["posterior"]
                text = json.dumps({k: float(F(v)) for k, v in dist.items()})
                records.append(dict(request_id=req["request_id"], attempt=1, status="ok",
                                    text=("RESULT_JSON:" if req["method"] == "webppl" else "") + text))
            # An absent response and a format-only failure exercise the denominators.
            records[1]["status"] = "runtime"
            records[2]["text"] = "My estimate " + records[2]["text"]
            write_rows(folder / "synthetic.jsonl", records[1:])
            score(folder, folder / "synthetic.jsonl")
            summary = read_rows(folder / "summary.jsonl")
            totals = [r for r in summary if r["breakdown"] == "all"]
            self.assertEqual(len(totals), 16)
            for method in ("direct", "webppl"):
                self.assertEqual(sum(r[method]["evaluated"] for r in totals), 383)
                self.assertEqual(sum(r[method]["final_accuracy"]["count"] for r in totals), 383)
            self.assertEqual(len(read_rows(folder / "contrasts.jsonl")), 32 * 32)
            evaluation = [r["bootstrap"] for r in totals if r["split"] == "evaluation"]
            self.assertTrue(all(b["draws"] == 10000 and b["delta_pp"] == 0 for b in evaluation))


if __name__ == "__main__":
    unittest.main()
