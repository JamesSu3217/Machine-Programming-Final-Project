import unittest
from unittest.mock import Mock, patch

from ldice.requests import RequestPacer
from ldice.errors import safe_error


class ThrottlingException(Exception):
    pass


class RequestTests(unittest.TestCase):
    def test_credentials_are_removed_from_header_errors(self):
        import os
        token = 'test-private-token-value'
        with patch.dict(os.environ, {'AWS_BEARER_TOKEN_BEDROCK': token}):
            message = safe_error(ValueError(f"Invalid header value b'Bearer {token}\\n{token}'"))
        self.assertNotIn(token, message)
        self.assertIn('[REDACTED]', message)

    @patch('ldice.requests.time.sleep')
    def test_throttling_retries_then_retains_attempts(self, sleep):
        client = Mock()
        client.generate.side_effect = [ThrottlingException('limit'), {'text': 'answer'}]
        response, attempts = RequestPacer(interval=0).generate(client, 'prompt')
        self.assertEqual(response['text'], 'answer')
        self.assertEqual(len(attempts), 2)
        sleep.assert_called_once_with(20)

    @patch('ldice.requests.time.sleep')
    def test_non_throttling_failures_are_not_retried(self, sleep):
        client = Mock()
        client.generate.side_effect = RuntimeError('authentication failed')
        with self.assertRaises(RuntimeError):
            RequestPacer(interval=0).generate(client, 'prompt')
        self.assertEqual(client.generate.call_count, 1)
        sleep.assert_not_called()

    @patch('ldice.requests.time.sleep')
    def test_transport_error_with_none_response_is_not_masked(self, sleep):
        client = Mock()
        error = RuntimeError('original transport error')
        error.response = None
        client.generate.side_effect = error
        with self.assertRaisesRegex(RuntimeError, 'original transport error') as caught:
            RequestPacer(interval=0).generate(client, 'prompt')
        self.assertIs(caught.exception, error)
        self.assertEqual(len(error.request_attempts), 1)
        client.generate.assert_called_once()
        sleep.assert_not_called()

    @patch('ldice.requests.time.sleep')
    def test_retry_budget_is_bounded(self, sleep):
        client = Mock()
        client.generate.side_effect = ThrottlingException('limit')
        with self.assertRaises(ThrottlingException) as caught:
            RequestPacer(interval=0, retries=3).generate(client, 'prompt')
        self.assertEqual(client.generate.call_count, 4)
        self.assertEqual(len(caught.exception.request_attempts), 4)
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [20, 40, 60])

    @patch('ldice.requests.time.sleep')
    @patch('ldice.requests.time.monotonic', side_effect=[100, 101, 110])
    def test_request_starts_are_paced(self, clock, sleep):
        pacer = RequestPacer(interval=10)
        pacer.generate(Mock(), 'one')
        pacer.generate(Mock(), 'two')
        sleep.assert_called_once_with(9)
