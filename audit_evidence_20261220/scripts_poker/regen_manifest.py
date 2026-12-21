import sys, hashlib, json, shutil
from pathlib import Path
C = Path(r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\scripts_poker\pkgcopy')
sys.path.insert(0, str(C))
from poker.plan import plan, load_config
from poker.benchmark import ROOT
out = C.parent / 'plans'
shutil.rmtree(out, ignore_errors=True)
plan(ROOT / 'protocol.json', out / 'full-v3')
plan(ROOT / 'protocol.json', out / 'styles-v1', supplement=True)
exp = {'full-v3': '8b8dc30fba2dd3ab99c32fb7e2e0e912012e2f6dde66c60da9379bb0b637842a', 'styles-v1': 'a52aba3e31075d01c6ee56186fc26554592290a7fae26d002880f6b800d475c6'}
for k, v in exp.items():
    b = (out / k / 'requests.jsonl').read_bytes()
    h = hashlib.sha256(b).hexdigest()
    rows = [json.loads(l) for l in b.decode().splitlines()]
    print(k, 'rows', len(rows), 'sha256', h, 'MATCH' if h == v else 'DIFFERENT from documented ' + v)
    from collections import Counter
    print('  split', Counter(r['split'] for r in rows), 'token_limit', Counter((r['thinking'], r['token_limit'], r['timeout_s'], r['temperature']) for r in rows))
    print('  model ids', Counter((r['model'], r['model_id'], r['thinking'], json.dumps(r['native_control_preview'])) for r in rows))
for k, pick in (('full-v3', 'P02-private/GPT-6.1 Terra/off/'), ('styles-v1', 'S01-check-persistent/GPT-6.1 Terra/off/')):
    rows = [json.loads(l) for l in (out / k / 'requests.jsonl').read_text(encoding='utf-8').splitlines()]
    for m in ('direct', 'webppl'):
        r = next(r for r in rows if r['request_id'].startswith(pick + m))
        print('=' * 30, r['request_id'], '| system:', r['system']); print(r['prompt'])
