"""Pace inference requests and retry only explicit service throttling."""
import time
from .errors import safe_error


def is_throttled(error):
    response = getattr(error, 'response', None)
    code = response.get('Error', {}).get('Code') if isinstance(response, dict) else None
    return (code == 'ThrottlingException'
            or type(error).__name__ == 'ThrottlingException')


class RequestPacer:
    def __init__(self, interval=10, retries=3):
        self.interval = interval
        self.retries = retries
        self.last_started = None

    def generate(self, client, prompt):
        attempts = []
        for attempt in range(self.retries + 1):
            if self.last_started is not None:
                remaining = self.interval - (time.monotonic() - self.last_started)
                if remaining > 0:
                    time.sleep(remaining)
            self.last_started = time.monotonic()
            try:
                result = client.generate(prompt)
                attempts.append({'attempt': attempt + 1, 'status': 'response_received'})
                return result, attempts
            except Exception as error:
                attempts.append({'attempt': attempt + 1, 'status': 'request_error',
                                 'error_type': type(error).__name__, 'error': safe_error(error)})
                if not is_throttled(error) or attempt == self.retries:
                    error.request_attempts = attempts
                    raise
                delay = min(20 * 2 ** attempt, 60)
                attempts[-1]['retry_wait_s'] = delay
                print(f'Service throttled request; waiting {delay}s before retry.', flush=True)
                time.sleep(delay)
