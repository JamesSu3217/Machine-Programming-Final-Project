"""V2 data integrity and a concrete-hand check independent of the binomial oracle."""
from collections import Counter
from fractions import Fraction
from itertools import product
import json
import unittest
from unittest.mock import Mock

from ldice.game import simulate
from ldice.prompts import scenario, build_prompt
from scripts.build_v2 import DEST, generate, answer


def read(name):
    return [json.loads(line) for line in (DEST / name).read_text().splitlines()]


class TestV2(unittest.TestCase):
    cases = read("cases.jsonl")
    answers = read("answers.jsonl")

    def test_layout(self):
        self.assertEqual(self.cases, list(generate()))
        self.assertEqual(self.answers, list(map(answer, self.cases)))
        self.assertEqual(len({c["id"] for c in self.cases}), 48)
        self.assertEqual(Counter(c["difficulty"] for c in self.cases),
                         {"easy": 16, "medium": 16, "hard": 16})
        positions = {}
        for c in self.cases:
            self.assertFalse({"prior", "posterior", "optimal_action"} & c.keys())
            state = (tuple(c["own_dice"]), c["hidden_dice"], c["face"], c["quantity"])
            positions.setdefault(c["position_id"], []).append(state)
        self.assertEqual(Counter(map(len, positions.values())), {3: 8, 1: 24})
        self.assertTrue(all(len(set(states)) == 1 for states in positions.values()))

    def test_concrete_hands(self):
        for c, a in zip(self.cases, self.answers):
            with self.subTest(case=c["id"]):
                wins = mass = win_mass = 0
                n = c["hidden_dice"]
                for hand in product(range(1, 7), repeat=n):
                    k = hand.count(c["face"])
                    truth = (tuple(c["own_dice"]) + hand).count(c["face"]) >= c["quantity"]
                    if c["difficulty"] == "easy":
                        weight = 5
                    elif c["difficulty"] == "medium":
                        weight = 10 if truth else 3
                    else:
                        weight = {0: 1, 1: 4, 2: 8}.get(k, 10)
                    mass += weight
                    if truth:
                        wins += 1
                        win_mass += weight
                self.assertEqual(Fraction(a["prior_exact"]), Fraction(wins, 6**n))
                self.assertEqual(Fraction(a["posterior_exact"]), Fraction(win_mass, mass))
                self.assertEqual(a["bid_probability"], mass / (10 * 6**n))
                self.assertEqual(a["optimal_action"], "accept" if 2*win_mass >= mass else "challenge")

    def test_prompt_information(self):
        for c in self.cases:
            for method in ("direct", "webppl"):
                prompt = build_prompt(c, method)
                self.assertIn(scenario(c), prompt)
                self.assertNotIn(c["id"], prompt)
                if c["difficulty"] == "hard":
                    self.assertNotIn("knows both hands", prompt)
                    self.assertIn("bidder's hand alone", prompt)
                    self.assertIn("0.8 for K=2", prompt)

    def test_private_hand_ignores_observer(self):
        for k, probability in enumerate([.1, .4, .8, 1, 1]):
            for own in ([6, 6], [2, 2]):
                c = dict(self.cases[-1], own_dice=own, hidden_dice=4, face=6, quantity=2)
                for coin in (probability - .001, min(.999, probability)):
                    rng = Mock()
                    rng.randint.side_effect = [6]*k + [2]*(4-k)
                    rng.random.return_value = coin
                    self.assertEqual(simulate(c, rng)["bid_emitted"], coin < probability)
