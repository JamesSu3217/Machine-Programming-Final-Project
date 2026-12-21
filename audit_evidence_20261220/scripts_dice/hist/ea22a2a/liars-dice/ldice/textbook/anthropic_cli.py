"""Use the local ant OAuth profile without reading credentials into Python."""
import json
import subprocess


def invoke(body, timeout, *, count=False):
    action = 'count-tokens' if count else 'create'
    payload = dict(body)
    if count:
        payload.pop('max_tokens')
    try:
        result = subprocess.run(
            ['ant', '--profile', 'default', '--base-url', 'https://api.anthropic.com',
             '--format', 'json', '--format-error', 'json', 'messages', action],
            input=json.dumps(payload), capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        raise SystemExit('Install ant and run ant auth login.') from None
    except subprocess.TimeoutExpired:
        raise SystemExit('ant timed out. Check usage before retrying.') from None
    if result.returncode:
        # Never copy raw CLI diagnostics or credentials into experiment logs.
        try:
            error = json.loads(result.stderr)['error']['type']
        except (ValueError, KeyError, TypeError):
            error = 'check ant auth status and network access'
        raise SystemExit(f'ant messages {action} failed ({error})')
    return json.loads(result.stdout)


def generate(body, timeout):
    response = invoke(body, timeout)
    usage = response['usage']
    inputs = sum(usage.get(k, 0) for k in
                 ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens'))
    outputs = usage['output_tokens']
    blocks = response['content']
    return dict(text=''.join(b['text'] for b in blocks if b['type'] == 'text'),
                usage=dict(inputTokens=inputs, outputTokens=outputs, totalTokens=inputs + outputs),
                api_usage=usage, stop_reason=response['stop_reason'],
                response_model=response['model'], response_id=response['id'],
                reasoning_block=any(b['type'] in ('thinking', 'redacted_thinking') for b in blocks))
