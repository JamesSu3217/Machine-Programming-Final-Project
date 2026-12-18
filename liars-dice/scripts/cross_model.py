"""Offline V2 re-scoring. Run python -m scripts.cross_model [--raw]."""
from pathlib import Path
from collections import Counter
import argparse
import json
import re
from statistics import mean
from ldice.direct import parse_answer
from ldice.executor import parse_probability, extract_source
from ldice.oracle import exact
from ldice.prompts import build_prompt
from ldice.scoring import score

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/cross_model'
RUNS = {'haiku': 'v2_full_20261216T134011.079383Z',
        'sonnet': 'v2_sonnet_20261217T181756367711Z',
        'deepseek': 'v2_full_20261217T184451.360355Z'}
METHODS = ['direct', 'webppl']
LEVELS = ['easy', 'medium', 'hard']


def read(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def recover(text):
    """Treat an unambiguous probability object as data, regardless of surrounding prose."""
    objects = re.findall(r'\{[^{}]*"probability"\s*:[^{}]*\}', text)
    if len(objects) != 1:
        return None
    try:
        return parse_answer(objects[0])
    except ValueError:
        return None


def check(condition, label):
    if not condition:
        raise ValueError(label)


def get_rows(raw=False):
    cases = read(ROOT/'data/v2/cases.jsonl')
    check(len(cases) == len({c['id'] for c in cases}) == 48, 'V2 case count')
    settings = None
    for name, folder in RUNS.items():
        base = ROOT/'results'/name/'v2'
        for method in METHODS:
            records = read(ROOT/'runs'/folder/method/'results.jsonl' if raw else base/(method+'.jsonl'))
            check(len(records) == len(cases), name)
            diagnostic = {}
            if not raw and (base/'direct_diagnostic.jsonl').exists():
                diagnostic = {r['case']['id']: r['prediction'] for r in read(base/'direct_diagnostic.jsonl')}
            for c, r in zip(cases, records):
                key = c['id']
                settings = settings or r['generation_settings']
                check(r['case'] == c and r['oracle'] == exact(c) and r['method'] == method
                      and name in r['model_id'] and r['generation_settings'] == settings
                      and r['mode'] == 'bedrock' and 'generation' in r, key)
                p = r.get('prediction')
                if raw:
                    check(r['prompt'] == build_prompt(c, method), key)
                    text = r['generation']['text']
                    if method == 'direct':
                        try:
                            strict = parse_answer(text)
                        except ValueError:
                            strict = None
                        check(strict == p, key)
                        p = recover(text)
                    elif r['execution_success']:
                        check(extract_source(text) == r['source'] and
                              parse_probability(r['execution']['stdout']) == p, key)
                elif method == 'direct' and p is None:
                    p = diagnostic.get(key)
                target = r['oracle']['posterior']
                if 'scores' in r:
                    check(p == r['prediction'] and score(p, target) == r['scores'], key)
                else:
                    check(r['status'] in ('execution_error', 'parsing_error'), key)
                result = score(p, target) if p is not None else {}
                yield dict(model=name, method=method, id=key, level=c['difficulty'],
                           position=c['position_id'], original=r['status'], prior=r['oracle']['prior'],
                           target=target, prediction=p, output_tokens=r['generation']['usage']['outputTokens'],
                           **result)


def metrics(rows):
    valid = [r for r in rows if r['prediction'] is not None]
    return dict(n=len(rows), valid=len(valid), original=dict(Counter(r['original'] for r in rows)),
                passes={str(t):sum(r['absolute_error'] <= t for r in valid)
                        for t in (1e-6, .001, .01, .05)},
                decisions=sum(r['decision_correct'] for r in valid),
                mae=mean(r['absolute_error'] for r in valid) if valid else None,
                regret=mean(r['regret'] for r in valid) if valid else None,
                output_tokens=sum(r['output_tokens'] for r in rows))


def sensitivity(rows):
    # Only compare matching positions, and only the shift relative to random bidding.
    pairs = []
    for i in range(1, 9):
        subset = {r['level']:r for r in rows if r['position'] == f'shared_{i:02}'}
        a = subset.get('easy')
        for level in ['medium','hard']:
            b = subset.get(level)
            if not a or not b or a['prediction'] is None or b['prediction'] is None:
                continue
            delta = b['target'] - a['target']
            estimate = b['prediction'] - a['prediction']
            pairs.append(abs(delta-estimate))
    return {'available':len(pairs), 'mean_shift_error':mean(pairs) if pairs else None}


def main(raw):
    rows = list(get_rows(raw))
    if raw:
        check(rows == list(get_rows(False)), 'Raw logs and portable exports disagree')
    common = {r['id'] for r in rows} - {r['id'] for r in rows if r['prediction'] is None}
    summary = {}
    for model in RUNS:
        for method in METHODS:
            group = [r for r in rows if r['model']==model and r['method']==method]
            result = summary[model+'_'+method] = {'all':metrics(group), 'shifts':sensitivity(group),
                'common_shifts':sensitivity([r for r in group if r['id'] in common]),
                'common':metrics([r for r in group if r['id'] in common])}
            for level in LEVELS:
                result[level] = metrics([r for r in group if r['level']==level])
            print(model, method, result['all'], 'common MAE', result['common']['mae'], result['shifts'])
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'scores.jsonl').write_text(''.join(json.dumps(r, allow_nan=False)+'\n' for r in rows))
    (OUT/'summary.json').write_text(json.dumps(summary, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', action='store_true', help='Audit the original local model logs too')
    main(parser.parse_args().raw)
