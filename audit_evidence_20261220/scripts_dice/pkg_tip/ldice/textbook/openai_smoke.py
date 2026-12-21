"""Check local configuration or send one Terra Direct request without retries."""
import argparse
import http.client
import json
import os
import ssl
from pathlib import Path

from ..config import load_local_config
from ..final24 import candidates
from .experiment import CONFIG, ROOT, run_case


def estimate(usage):
    cached = (usage.get('prompt_tokens_details') or {}).get('cached_tokens', 0)
    return (usage['prompt_tokens'] - cached + cached * 0.05 +
            5 * usage['completion_tokens']) / 1_000_000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--send', action='store_true', help='Send one paid request')
    args = parser.parse_args()
    load_local_config()
    key = os.getenv('OPENAI_API_KEY', '').strip()
    cfg = next(c for c in CONFIG['models'] if c['name'] == 'gpt').copy()
    cfg.update(provider='openai')
    cfg.pop('profile', None)
    case = candidates()[0]
    print(cfg['model'], case['id'], 'Direct, thinking off')
    if not key or any(ch.isspace() for ch in key):
        raise SystemExit('Set OPENAI_API_KEY in liars-dice/.env')
    if not args.send:
        print('Key present. No request sent. Use --send for one paid test.')
        return

    def complete(settings, system, messages):
        body = dict(model=settings['model'], max_completion_tokens=settings['max_tokens'],
                    messages=[dict(role='system', content=system), *messages],
                    **settings['textbook_extra_body'])
        ca = Path('/opt/homebrew/etc/ca-certificates/cert.pem')
        ctx = ssl.create_default_context(cafile=str(ca) if ca.exists() else None)
        conn = http.client.HTTPSConnection('api.openai.com', context=ctx, timeout=settings['timeout'])
        try:
            conn.request('POST', '/v1/chat/completions', json.dumps(body),
                         {'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
            response = conn.getresponse()
            if response.status != 200:
                raise SystemExit(f'OpenAI HTTP {response.status} {response.reason}')
            data = json.loads(response.read())
        except OSError as exc:
            raise SystemExit(f'Network error: {type(exc).__name__}. No retry.') from exc
        finally:
            conn.close()
        choice = data['choices'][0]
        return dict(text=choice['message'].get('content') or '', usage=data['usage'],
                    stop_reason=choice['finish_reason'])

    folder = ROOT / 'runs/textbook/openai-terra-smoke'
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (case['id'] + '.json')
    if path.exists():
        raise SystemExit(f'Already saved at {path}. No request sent.')
    row = run_case(case, cfg, 'direct', 0, complete)
    row['estimated_usd'] = estimate(row['usage'])
    with path.open('x') as out:
        json.dump(row, out, indent=2)
    print(row['usage'], 'Correct:', row['final_correct'], 'Estimated USD:', row['estimated_usd'])
    print(path)


if __name__ == '__main__':
    main()
