import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ldice.config import load_local_config


class ConfigTests(unittest.TestCase):
    def test_local_file_sets_credentials_without_overriding_terminal(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / '.env'
            path.write_text('AWS_BEARER_TOKEN_BEDROCK="test-token"\nAWS_REGION=us-east-2\n')
            with patch.dict(os.environ, {}, clear=True):
                load_local_config(path)
                self.assertEqual(os.environ['AWS_BEARER_TOKEN_BEDROCK'], 'test-token')
                self.assertEqual(os.environ['AWS_REGION'], 'us-east-2')
            with patch.dict(os.environ, {'AWS_BEARER_TOKEN_BEDROCK': 'terminal-token'}, clear=True):
                load_local_config(path)
                self.assertEqual(os.environ['AWS_BEARER_TOKEN_BEDROCK'], 'terminal-token')

    def test_secret_values_are_not_expanded_or_executed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / '.env'
            path.write_text('AWS_BEARER_TOKEN_BEDROCK="${HOME}$(example)"\n')
            with patch.dict(os.environ, {}, clear=True):
                load_local_config(path)
                self.assertEqual(os.environ['AWS_BEARER_TOKEN_BEDROCK'], '${HOME}$(example)')

    def test_missing_file_preserves_existing_configuration(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {'AWS_REGION': 'test-region'}, clear=True):
                load_local_config(Path(tmp) / 'missing.env')
                self.assertEqual(dict(os.environ), {'AWS_REGION': 'test-region'})
