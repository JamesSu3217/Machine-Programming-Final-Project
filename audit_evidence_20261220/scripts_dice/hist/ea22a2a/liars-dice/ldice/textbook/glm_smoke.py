"""Run one GLM-5.2 Direct case. Reuse any saved response for offline grading."""
import argparse
import http.client
import json
import os
import ssl
from pathlib import Path

from ..config import load_local_config
from ..final24 import candidates
from .experiment import CONFIG, ROOT, run_case


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--send', action='store_true')
    args = parser.parse_args()
    cfg = next(c for c in CONFIG['models'] if c['name'] == 'glm')
    assert cfg['model'] == 'glm-5.2' and cfg['textbook_extra_body']['thinking']['type'] == 'disabled'
    case = candidates()[0]
    folder = ROOT / 'runs/textbook/glm-smoke'
    folder.mkdir(parents=True, exist_ok=True)
    raw = folder / 'response.json'
    path = folder / (case['id'] + '.json')
    load_local_config()
    key = os.environ.get('GLM_API_KEY', '').strip()
    if not args.send and not raw.exists():
        print('Key present' if key else 'Missing GLM_API_KEY')
        return

    def complete(settings, system, messages):
        body = dict(model=settings['model'], max_tokens=settings['max_tokens'],
                    messages=[dict(role='system', content=system), *messages],
                    **settings['textbook_extra_body'])
        if not raw.exists():
            if not key or not args.send or path.exists():
                raise SystemExit('Request skipped')
            ca = Path('/opt/homebrew/etc/ca-certificates/cert.pem')
            ctx = ssl.create_default_context(cafile=str(ca) if ca.exists() else None)
            conn = http.client.HTTPSConnection('open.bigmodel.cn', context=ctx, timeout=settings['timeout'])
            try:
                conn.request('POST', '/api/paas/v4/chat/completions', json.dumps(body),
                             {'Content-Type':'application/json', 'Authorization':'Bearer '+key})
                response = conn.getresponse()
                data = json.loads(response.read())
                if response.status != 200:
                    raise SystemExit(f"HTTP {response.status}, code {data.get('error',{}).get('code')}")
                with raw.open('x') as f:
                    json.dump(dict(request=body, data=data), f, indent=2)
            finally:
                conn.close()
        saved = json.loads(raw.read_text())
        assert saved['request'] == body
        data = saved['data']
        choice = data['choices'][0]
        return dict(text=choice['message']['content'] or '', usage=data['usage'],
                    stop_reason=choice['finish_reason'])

    if not path.exists():
        row = run_case(case, cfg, 'direct', 0, complete)
        data = json.loads(raw.read_text())['data']
        u = row['usage']
        hit = (u.get('prompt_tokens_details') or {}).get('cached_tokens', 0)
        cost = (8*u['prompt_tokens'] - 6*hit + 28*u['completion_tokens'])/1e6
        row.update(settings=cfg, estimated_cny=cost, response_model=data['model'], response_id=data['id'])
        with path.open('x') as f:
            json.dump(row, f, indent=2)
    row = json.loads(path.read_text())
    print(path)
    for field in ('response_model','usage','response','grade','stop_reason','latency_s','estimated_cny'):
        print(field,row[field])


if __name__ == '__main__':
    main()
