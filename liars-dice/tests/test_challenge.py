import json
import unittest
from collections import defaultdict

from ldice.challenge import candidates, POLICIES
from ldice.oracle import exact
from ldice.prompts import reference_model
from ldice.textbook.experiment import ROOT, prompt_for, evaluate
from ldice.textbook.protocol import grade_value


class ChallengeTests(unittest.TestCase):
    def test_matched_positions_and_diagnostics(self):
        cases = list(candidates())
        folder = ROOT / 'data/v3'
        self.assertEqual(cases, [json.loads(line) for line in (folder/'cases.jsonl').read_text().splitlines()])
        keys = {r['id']: r for r in map(json.loads, (folder/'answers.jsonl').read_text().splitlines())}
        self.assertEqual(len(keys), 12)
        groups = defaultdict(list)
        for c in cases:
            groups[c['position_id']].append(c)
            gold = exact(c)
            self.assertEqual(gold['posterior_exact'], keys[c['id']]['posterior_exact'])
            for shortcut in ['bid_only', 'perfect_sensor', 'signal_only']:
                correct = grade_value(gold['posterior'], gold[shortcut])['status'] == 'pass'
                self.assertEqual(correct, shortcut == 'signal_only' and c['condition'] == POLICIES[0])
            for mode in ('direct', 'repair'):
                prompt = prompt_for(c, mode)[1]
                self.assertIn('sensor reported POSITIVE', prompt)
                self.assertNotIn(gold['posterior_exact'], prompt)
                self.assertNotIn(c['id'], prompt)
        self.assertEqual(len(groups), 4)
        for group in groups.values():
            self.assertEqual([c['condition'] for c in group], list(POLICIES))
            for c in group:
                for field in ('split', 'own_dice', 'hidden_dice', 'face', 'quantity', 'signal'):
                    self.assertEqual(c[field], group[0][field])

    def test_reference_programs(self):
        for c in candidates():
            with self.subTest(case=c['id']):
                target = exact(c)['posterior']
                _, grade, key = evaluate(reference_model(c), 'repair', target)
                self.assertEqual(grade['status'], 'pass', grade)
                self.assertAlmostEqual(key['value'], target, places=9)
