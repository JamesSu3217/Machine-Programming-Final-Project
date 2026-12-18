"""Keep credentials out of saved API error messages."""
import os
import re


def safe_error(error):
    message = str(error)
    for name in ('AWS_BEARER_TOKEN_BEDROCK', 'AWS_SECRET_ACCESS_KEY', 'AWS_SESSION_TOKEN'):
        value = os.environ.get(name, '')
        candidates = {value, repr(value)[1:-1], *value.split()}
        for token in sorted(candidates, key=len, reverse=True):
            if len(token) >= 8:
                message = message.replace(token, '[REDACTED]')
    return re.sub(r'(?i)\bBearer\s+[^\'"\r\n]+', 'Bearer [REDACTED]', message)
