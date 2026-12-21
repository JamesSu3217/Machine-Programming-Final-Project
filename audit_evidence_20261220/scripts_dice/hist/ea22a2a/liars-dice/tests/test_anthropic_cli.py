import json
import unittest
from unittest.mock import patch

from ldice.textbook import anthropic_cli, sonnet_pilot


class ClaudeTests(unittest.TestCase):
    @patch('ldice.textbook.anthropic_cli.subprocess.run')
    def test_response(self, run):
        run.return_value.returncode = 0
        run.return_value.stdout = json.dumps(dict(
            id='msg_test', model='claude-sonnet-5-5', stop_reason='end_turn',
            usage=dict(input_tokens=5, output_tokens=10, cache_read_input_tokens=2),
            content=[dict(type='thinking'), dict(type='text', text='answer')]))
        cfg = dict(sonnet_pilot.CFG, provider='anthropic')
        with patch.object(sonnet_pilot, 'CFG', cfg):
            body = sonnet_pilot.request('system', [dict(role='user', content='test')])
        self.assertEqual(body['thinking'], {'type': 'adaptive'})
        self.assertNotIn('modelId', body)
        data = anthropic_cli.generate(body, 60)
        self.assertEqual(run.call_args.args[0][-1], 'create')
        self.assertEqual(json.loads(run.call_args.kwargs['input']), body)
        self.assertEqual(data['text'], 'answer')
        self.assertTrue(data['reasoning_block'])
        self.assertEqual(data['usage']['totalTokens'], 17)

    @patch('ldice.textbook.anthropic_cli.subprocess.run')
    def test_check(self, run):
        run.return_value.returncode = 0
        run.return_value.stdout = '{"input_tokens":20}'
        anthropic_cli.invoke(dict(max_tokens=16000, model='test'), 30, count=True)
        self.assertEqual(run.call_args.args[0][-1], 'count-tokens')
        self.assertNotIn('max_tokens', json.loads(run.call_args.kwargs['input']))
