import unittest
from unittest.mock import Mock

from ldice.textbook.__main__ import plan
from ldice.textbook.experiment import CASES, CONFIG, evaluate, run_case
from ldice.textbook.protocol import grade_value


class TextbookTests(unittest.TestCase):
    def test_plan(self):
        settings = CONFIG['models']
        self.assertEqual(len(settings), 8)
        for cfg in settings:
            self.assertFalse(cfg['sampling_params'])
            self.assertEqual((cfg['max_tokens'], cfg['timeout']),
                             (64000, 1800) if cfg['thinking'] == 'on' else (16000, 600))
            if cfg['provider'] == 'bedrock':
                self.assertTrue(cfg['profile'].endswith('.' + cfg['model']))
        rows = list(plan(CASES, dict.fromkeys({c['difficulty'] for c in CASES}, 1)))
        self.assertEqual(len(rows), 1152)
        self.assertTrue(all('posterior' not in row and 'reference' not in row for row in rows))

    def test_grading(self):
        self.assertEqual(grade_value(0, 0.0005)['status'], 'pass')
        self.assertEqual(grade_value(0.5, 0.509)['status'], 'pass')
        self.assertEqual(grade_value(0.5, 0.511)['status'], 'wrong_answer')
        for answer in ['1/2', '50%', '0.5']:
            self.assertEqual(evaluate('FINAL ANSWER: '+answer, 'direct', 0.5)[1]['status'], 'pass')
        for answer in ['1/0', '1.001', '1e999']:
            self.assertEqual(evaluate('FINAL ANSWER: '+answer, 'direct', 1)[1]['status'], 'no_answer')

    def run_mock(self, mode, callback):
        return run_case(dict(CASES[0], quantity=1), CONFIG['models'][0], mode, 0, callback)

    def test_two_repairs(self):
        cb = Mock(side_effect=[{'text': ''}, {'text': ''},
                               {'text': 'var model = function(){ return true; };'}])
        row = self.run_mock('repair', cb)
        self.assertFalse(row['first_attempt_correct'])
        self.assertTrue(row['final_correct'])
        self.assertEqual(row['n_attempts'], 3)
        self.assertEqual(len(cb.call_args.args[-1]), 5)
        self.assertTrue(row['game_metrics']['numeric_pass'])
        self.assertEqual(self.run_mock('repair', Mock(return_value={'text': ''}))['n_attempts'], 3)

    def test_wrong_answer_has_no_feedback(self):
        row = self.run_mock('repair', Mock(return_value={'text': 'var model = function(){ return flip(0.99); };'}))
        self.assertEqual(row['n_attempts'], 1)
        self.assertEqual(row['grade']['status'], 'wrong_distribution')
        self.assertTrue(row['final_correct'])
        self.assertFalse(row['game_metrics']['numeric_pass'])
        row = self.run_mock('direct', Mock(return_value={'text': 'FINAL ANSWER: 0.3'}))
        self.assertEqual(row['n_calls'], 1)
        self.assertFalse(row['final_correct'])

    def test_timeouts(self):
        cb = Mock(side_effect=[TimeoutError(), {'text': 'FINAL ANSWER: 1'}])
        row = self.run_mock('direct', cb)
        self.assertEqual(cb.call_args_list[0], cb.call_args_list[1])
        self.assertEqual(row['n_calls'], 2)
        self.assertTrue(row['final_correct'])
        self.assertFalse(row['first_attempt_correct'])
        row = self.run_mock('repair', Mock(side_effect=TimeoutError()))
        self.assertEqual(row['key']['status'], 'api_timeout')
        self.assertEqual(row['n_calls'], 3)

    def test_format_repair_preserves_attempts(self):
        wrong = 'var model = function(){ return "true"; };'
        fixed = 'var model = function(){ return true; };'
        cb = Mock(side_effect=[dict(text=wrong, usage={'totalTokens': 10}),
                               dict(text=fixed, usage={'totalTokens': 14})])
        row = self.run_mock('repair', cb)
        self.assertEqual((row['n_calls'], row['max_retries']), (2, 2))
        self.assertFalse(row['first_attempt_correct'])
        self.assertTrue(row['final_correct'])
        first, last = row['attempts']
        self.assertEqual(first['grade']['status'], 'format_mismatch')
        self.assertIsNone(first['key'])
        self.assertEqual(last['key'], row['key'])
        self.assertEqual([first['response'], last['response']], [wrong, fixed])
        self.assertEqual(sum(a['usage']['totalTokens'] for a in row['attempts']), 24)
        feedback = cb.call_args.args[-1][-1]['content']
        self.assertIn('Boolean', feedback)
        self.assertEqual(last['input'], feedback)
        self.assertEqual(cb.call_args.args[-1][-2]['content'], wrong)
        self.assertNotIn('candidate_top', feedback)
        self.assertNotIn('1.0', feedback)

    def test_format_and_execution_share_repair_budget(self):
        bad = 'var model = function(){ return 1; };'
        cb = Mock(side_effect=[{'text': bad}, {'text': ''}, {'text': bad}])
        row = self.run_mock('repair', cb)
        self.assertEqual(cb.call_count, 3)
        self.assertEqual([a['grade']['status'] for a in row['attempts']],
                         ['format_mismatch', 'no_code', 'format_mismatch'])
        self.assertEqual(row['key']['status'], 'no_answer')
        self.assertFalse(row['first_attempt_correct'])
        self.assertFalse(row['final_correct'])

    def test_mixed_support_and_valid_but_wrong_boolean(self):
        mixed = 'var model = function(){ return flip(0.5) ? true : 0; };'
        _, grade, key = evaluate(mixed, 'repair', 0.5)
        self.assertEqual(grade['status'], 'format_mismatch')
        self.assertIsNone(key)
        cb = Mock(return_value={'text': 'var model = function(){ return false; };'})
        row = self.run_mock('repair', cb)
        self.assertEqual(row['grade']['status'], 'wrong_distribution')
        self.assertEqual(row['key']['status'], 'wrong_answer')
        self.assertEqual(cb.call_count, 1)
