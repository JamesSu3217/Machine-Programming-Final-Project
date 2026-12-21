"""Recompute the retired 48-question pilot (V2) table from files recovered from commit ea22a2a.
Usage: python -I pilot48.py <hist liars-dice dir>
"""
import json
import sys
from collections import Counter
from fractions import Fraction as F
from itertools import product

H = sys.argv[1]


def jl(p):
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]


def oracle(c):
    n, own = c['hidden_dice'], c['own_dice']
    num = den = F(0)
    for hand in product(range(1, 7), repeat=n):
        k = hand.count(c['face'])
        truth = k + own.count(c['face']) >= c['quantity']
        cond = c['condition']
        w = F(1, 2) if cond == 'nonadversarial' else (F(1) if truth else F(3, 10)) if cond == 'adversarial' else [F(1, 10), F(4, 10), F(8, 10), F(1)][min(k, 3)]
        den += w
        num += w * truth
    return num / den


scores = jl(H + '/results/cross_model/scores.jsonl')
print('scores rows', len(scores), Counter((s['model'], s['method']) for s in scores))
cases = {c['id']: c for c in jl(H + '/data/v2/cases.jsonl')}
ans = {a['id']: a for a in jl(H + '/data/v2/answers.jsonl')}
print('v2 cases', len(cases), Counter(c['condition'] for c in cases.values()), 'positions', len({c['position_id'] for c in cases.values()}))
mine = {i: oracle(c) for i, c in cases.items()}
print('oracle exact matches (auditor vs data/v2/answers.jsonl)', sum(str(mine[i]) == ans[i]['posterior_exact'] for i in cases), 'of', len(cases))
print('targets equal to 0 or 1:', sum(mine[i] in (0, 1) for i in cases))


def tau(p):
    return max(0.0005, 0.02 * abs(p))


for model in ('haiku', 'sonnet', 'deepseek'):
    for method in ('direct', 'webppl'):
        g = [s for s in scores if s['model'] == model and s['method'] == method]
        assert len(g) == 48
        tgt_bad = [s['id'] for s in g if abs(s['target'] - float(mine[s['id']])) > 1e-12]
        valid = [s for s in g if s.get('prediction') is not None]
        p6 = sum(abs(s['prediction'] - s['target']) <= 1e-6 for s in valid)
        p3 = sum(abs(s['prediction'] - s['target']) <= 1e-3 for s in valid)
        pt = sum(abs(s['prediction'] - s['target']) <= tau(s['target']) for s in valid)
        dec = sum((s['prediction'] >= .5) == (s['target'] >= .5) for s in valid)
        rnd = [s for s in valid if cases[s['id']]['condition'] == 'nonadversarial']
        half = sum(s['prediction'] == 0.5 for s in rnd)
        print(model, method, 'valid', len(valid), 'pass@1e-6', p6, 'pass@1e-3', p3, 'pass@tau', pt, 'decisions', dec,
              'random-policy n', len(rnd), 'exactly 0.5:', half, 'target mismatch', tgt_bad,
              'original', Counter(s['original'] for s in g))

# raw exports: model ids / settings
for model in ('haiku', 'sonnet', 'deepseek'):
    for method in ('direct', 'webppl'):
        r = jl(H + '/results/%s/v2/%s.jsonl' % (model, method))
        print(model, method, 'records', len(r), 'model_id', Counter(x.get('model_id') for x in r),
              'settings', Counter(json.dumps(x.get('generation_settings'), sort_keys=True) for x in r),
              'status', Counter(x.get('status') for x in r),
              'has code/response fields', sorted({k for x in r for k in x} - {'schema_version', 'case', 'mode', 'method', 'model_id', 'region', 'generation_settings', 'oracle', 'execution_success', 'answer_valid', 'prediction', 'scores', 'status', 'generation'}))
