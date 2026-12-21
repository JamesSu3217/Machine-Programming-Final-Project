"""Optional Bedrock transport for configured model profiles."""
import os


class BedrockClient:
    def __init__(self, model_name, region=None, timeout=120, client=None):
        self.model_id = model_name
        if client is None:
            from .config import load_local_config
            load_local_config()
            token = os.getenv('AWS_BEARER_TOKEN_BEDROCK', '')
            if any(character.isspace() for character in token):
                raise ValueError('Bedrock token contains whitespace; paste one complete key into .env')
        self.region = region or os.getenv('AWS_REGION') or os.getenv('AWS_DEFAULT_REGION') or 'us-east-2'
        if client is None:
            import boto3
            from botocore.config import Config
            client = boto3.client('bedrock-runtime', region_name=self.region,
                config=Config(connect_timeout=10,read_timeout=timeout,
                              retries={'total_max_attempts':1}))
        self.client=client
