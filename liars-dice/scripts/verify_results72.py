"""Check published result tables against the question banks without API access."""
import csv
import json
from collections import defaultdict
from itertools import product
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


sys.path.insert(0, str(ROOT))
from ldice.dataset import DATASET, load_cases
from ldice.oracle import exact
from ldice.textbook.protocol import grade_value


def table(folder, name):
    with (folder / (name + '.csv')).open(newline='') as f:
        return list(csv.DictReader(f))


def require(condition, context):
    if not condition:
        raise ValueError(context)


def key(row):
    return row['case'], row['setting'], row['method']


def verify(folder, answers):
    methods = ['Direct', 'Original WebPPL']
    groups = set(product(['Off', 'On'], methods))
    cases = table(folder, 'cases')
    expected = {(case, *group) for case in answers for group in groups}
    require(len(cases) == len(expected) and {key(r) for r in cases} == expected, folder)
    totals = table(folder, 'totals')
    require(len(totals) == len(groups) and {(t['setting'], t['method']) for t in totals} == groups, folder)
    for r in cases:
        target = answers[r['case']]
        require(float(r['target']) == target, key(r))
        passed = bool(r['prediction']) and abs(float(r['prediction']) - target) <= max(.0005, .02 * target)
        for field in ('first', 'correct'):
            r[field] = int(r[field] in ('1', 'True'))
        require(r['correct'] == passed, key(r))
        require(int(r['input']) + int(r['output']) == int(r['total']), key(r))
        require(0 <= int(r['repairs']) <= (0 if r['method'] == 'Direct' else 2), key(r))
    for t in totals:
        group = [r for r in cases if (r['setting'], r['method']) == (t['setting'], t['method'])]
        for field in ['first', 'correct', 'input', 'output', 'total', 'repairs',
                      'thinking']:
            require(sum(int(r[field]) for r in group) == int(t[field]), (folder, field, t))
    print(folder.name, len(cases), 'rows verified')
    return {key(r): r for r in cases}


def verify_matched(cases, answers):
    folder = ROOT / 'results/four_models_72'
    trials = table(folder, 'matched')
    totals = table(folder, 'comparison')
    models = ['Claude Sonnet 5.5', 'GPT-6.1 Terra', 'DeepSeek V4.1 Flash', 'GLM-5.2']
    expected = set(product(models, ['Off','On'], ['Direct','Original WebPPL']))
    groups = defaultdict(list)
    for r in trials:
        c = cases[int(r['number']) - 1]
        require((r['case'], r['tier'], r['position']) ==
                (c['id'], c['difficulty'], c['position_id']), r['case'])
        target = answers[r['case']]
        require(target == float(r['target']), key(r))
        value = float(r['prediction']) if r['prediction'] else None
        passed = grade_value(target, value)['status'] == 'pass'
        require(int(r['correct']) == passed, key(r))
        require(int(r['input']) + int(r['output']) == int(r['total']), key(r))
        require(0 <= int(r['repairs']) <= (0 if r['method']=='Direct' else 2), key(r))
        require(int(r['first']) + int(r['recovered']) == int(r['correct']), key(r))
        groups[r['model'], r['setting'], r['method']].append(r)
    require(set(groups) == expected, 'Unexpected model conditions')
    require(len(totals) == 16 and {(t['model'],t['setting'],t['method']) for t in totals} == expected, 'Summary conditions')
    for t in totals:
        group = groups[t['model'],t['setting'],t['method']]
        require(len(group) == int(t['n']) == 72 and {r['case'] for r in group} == set(answers), t)
        for field in ('first','correct','input','output','cached','thinking','total','repairs','repair_tokens'):
            require(sum(int(r[field]) for r in group) == int(t[field]), (field,t))
        require(abs(sum(float(r['cost']) for r in group)-float(t['cost'])) < 1e-7, t)
    print(len(trials), 'matched trials verified across', len(groups), 'conditions')


def main():
    cases = load_cases()
    refs = [json.loads(line) for line in (DATASET/'answers.jsonl').read_text().splitlines()]
    require(len(cases) == len(refs) == len({r['id'] for r in cases}) == 72, 'Dataset size or duplicate ID')
    require(len({r['position_id'] for r in cases}) == 34, 'Matched position count')
    for c,k in zip(cases,refs):
        gold = exact(c)
        require(c['id']==k['id'] and gold['posterior_exact']==k['posterior_exact']
                and gold['posterior']==k['posterior'], c['id'])
    answers = {r['id']: r['posterior'] for r in refs}
    verify_matched(cases, answers)
    verify(ROOT / 'results/sonnet55_72', answers)
    deepseek = ROOT / 'results/deepseek_72'
    rows = verify(deepseek, answers)
    calls = defaultdict(list)
    for a in table(deepseek, 'attempts'):
        calls[key(a)].append(a)
    require(calls.keys() == rows.keys(), 'Mismatched attempt records')
    for k, attempts in calls.items():
        require([int(a['attempt']) for a in attempts] == list(range(1, 2 + int(rows[k]['repairs']))), k)
        for field in ('input', 'output', 'thinking', 'total'):
            require(sum(int(a[field]) for a in attempts) == int(rows[k][field]), (k, field))


if __name__ == '__main__':
    main()
