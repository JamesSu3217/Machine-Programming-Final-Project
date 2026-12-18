"""Offline verification of direct answers, logging and matched comparison."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import compare
import run
from ldice.direct import parse_answer
from ldice.oracle import exact
from ldice.prompts import build_prompt, scenario

CASES = [json.loads(line) for line in (run.ROOT / 'data/cases.jsonl').read_text().splitlines()]


class DirectTests(unittest.TestCase):
    def test_parser_accepts_json_and_json_fences(self):
        for text, expected in [('{"probability":0}', 0), ('{"probability":1}', 1),
                               ('```json\n{"probability":2.5e-1}\n```', .25)]:
            self.assertEqual(parse_answer(text), expected)

    def test_parser_rejects_invalid_or_ambiguous_predictions(self):
        for text in ('', '0.2', '[0.2]', '{"probability":true}', '{"probability":null}',
                     '{"probability":"1/2"}', '{"probability":NaN}',
                     '{"probability":Infinity}', '{"probability":-0.1}',
                     '{"probability":1.1}', '{"probability":0.2,"probability":0.3}',
                     '{"probability":0.2,"extra":1}', 'Answer: {"probability":0.2}',
                     '{"probability":0.2}\n{"probability":0.3}'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_answer(text)

    def test_identical_scenario_without_oracle_in_both_prompts(self):
        for case in CASES:
            direct, webppl = (build_prompt(case, method) for method in ('direct', 'webppl'))
            for prompt in (direct, webppl):
                self.assertIn(scenario(case), prompt)
                self.assertNotIn('posterior_exact', prompt)
                self.assertNotIn('reference_program', prompt)
            self.assertNotIn('Use Infer', direct)
        self.assertNotIn('4/19', build_prompt(CASES[1], 'direct'))

    def invoke(self, output, method, mode='bedrock', responses=None, limit=None, extra=()):
        argv = ['run.py', '--mode', mode, '--method', method, '--out', str(output),
                '--request-interval', '0', *extra]
        if limit:
            argv += ['--limit', str(limit)]
        with patch.object(sys, 'argv', argv), patch.object(run, 'BedrockClient') as client, \
             patch.object(run, 'resolve_webppl') as resolve, patch.object(run, 'execute') as execute, \
             redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            client.return_value.model_id = 'test-model'
            client.return_value.region = 'test-region'
            client.return_value.generate.side_effect = responses
            if method == 'webppl':
                execute.side_effect = [{'probability': exact(c)['posterior']} for c in CASES]
            result = run.main()
            if method == 'direct':
                resolve.assert_not_called()
                execute.assert_not_called()
            if mode == 'dry-run':
                client.assert_not_called()
            return result

    def test_direct_and_webppl_use_same_scoring_for_all_cases(self):
        # Canned model responses test infrastructure only, not model accuracy.
        with tempfile.TemporaryDirectory() as tmp:
            direct, webppl = Path(tmp) / 'direct', Path(tmp) / 'webppl'
            responses = [{'text': json.dumps({'probability': exact(c)['posterior']}),
                          'usage': {'inputTokens': 10, 'outputTokens': 5}} for c in CASES]
            self.assertEqual(self.invoke(direct, 'direct', responses=responses), 0)
            self.assertEqual(self.invoke(webppl, 'webppl', responses=[{'text': 'mock'}] * 16), 0)
            a = [json.loads(line) for line in (direct / 'results.jsonl').read_text().splitlines()]
            b = [json.loads(line) for line in (webppl / 'results.jsonl').read_text().splitlines()]
            for x, y in zip(a, b):
                self.assertEqual(x['scores'], y['scores'])
                self.assertIsNone(x['execution_success'])
                self.assertTrue(x['answer_valid'])
                self.assertEqual(x['generation']['usage']['outputTokens'], 5)
                self.assertNotIn('source', x)
            self.assertFalse(list(direct.glob('*.wppl')))
            result = compare.compare_runs(direct, webppl)
            self.assertEqual(result['groups']['overall']['both_scored'], 16)
            self.assertEqual(result['groups']['overall']['direct']['passes'], 16)
            b[0]['generation_settings']['temperature'] = 0
            (webppl / 'results.jsonl').write_text('\n'.join(json.dumps(r) for r in b))
            with self.assertRaisesRegex(ValueError, 'settings must match'):
                compare.compare_runs(direct, webppl)

    def test_failures_remain_in_accuracy_denominator_and_keep_response(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            responses = [{'text': '{"probability":0.07407407407407407}'},
                         {'text': 'not json'}, RuntimeError('mock API unavailable'),
                         {'text': '{"probability":0}'}]
            self.assertEqual(self.invoke(output, 'direct', responses=responses, limit=4), 1)
            rows = [json.loads(line) for line in (output / 'results.jsonl').read_text().splitlines()]
            self.assertEqual([r['status'] for r in rows],
                             ['pass', 'parsing_error', 'generation_error', 'numeric_mismatch'])
            self.assertEqual(rows[1]['generation']['text'], 'not json')
            self.assertIsNone(rows[2]['execution_success'])
            summary = json.loads((output / 'summary.json').read_text())
            self.assertEqual(summary['groups']['nonadversarial']['numeric_accuracy'], .5)
            self.assertEqual(summary['groups']['adversarial']['numeric_accuracy'], 0)
            self.assertEqual(summary['groups']['adversarial']['executed'], 0)

    def test_direct_dry_run_is_not_model_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.invoke(tmp, 'direct', mode='dry-run'), 0)
            summary = json.loads((Path(tmp) / 'summary.json').read_text())
            self.assertEqual(summary['tasks'], 16)
            self.assertIsNone(summary['groups']['adversarial']['numeric_accuracy'])
            with self.assertRaisesRegex(ValueError, 'live Bedrock'):
                compare.load_run(tmp, 'direct')

    def test_resume_retries_only_throttling_and_preserves_wrong_answers(self):
        class ThrottlingException(Exception):
            pass
        with tempfile.TemporaryDirectory() as tmp:
            original, resumed = Path(tmp) / 'original', Path(tmp) / 'resumed'
            self.invoke(original, 'direct', limit=2,
                        responses=[{'text': '{"probability":0.5}'}, ThrottlingException('limit')],
                        extra=['--throttle-retries', '0'])
            before = (original / 'results.jsonl').read_bytes()
            self.invoke(resumed, 'direct', limit=2,
                        responses=[{'text': '{"probability":0.21052631578947367}'}],
                        extra=['--resume-results', str(original / 'results.jsonl')])
            rows = [json.loads(l) for l in (resumed / 'results.jsonl').read_text().splitlines()]
            self.assertEqual(rows[0]['status'], 'numeric_mismatch')
            self.assertEqual(rows[0]['prediction'], .5)
            self.assertIn('reused_from', rows[0])
            self.assertEqual(rows[1]['status'], 'pass')
            self.assertEqual(rows[1]['previous_record']['error_type'], 'ThrottlingException')
            self.assertEqual((original / 'results.jsonl').read_bytes(), before)

    def test_existing_logs_are_preserved_before_creating_client(self):
        with tempfile.TemporaryDirectory() as tmp:
            sentinel = Path(tmp) / 'results.jsonl'
            sentinel.write_text('previous experiment\n')
            with patch.object(sys, 'argv', ['run.py', '--mode', 'bedrock', '--method', 'direct',
                                           '--out', tmp]), patch.object(run, 'BedrockClient') as client, \
                 redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                run.main()
            client.assert_not_called()
            self.assertEqual(sentinel.read_text(), 'previous experiment\n')


if __name__ == '__main__':
    unittest.main()
