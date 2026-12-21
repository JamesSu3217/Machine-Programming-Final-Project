"""Check published result tables against the question banks without API access."""
import csv
import json
from collections import defaultdict
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def table(folder, name):
    with (folder / (name + '.csv')).open(newline='') as f:
        return list(csv.DictReader(f))


def require(condition, context):
    if not condition:
        raise ValueError(context)


def key(row):
    return row['case'], row['setting'], row['method']


def verify(folder, answers, ablation=False):
    methods = ['Direct', 'Original WebPPL']
    if ablation:
        methods.append('Enhanced WebPPL')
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
                      'thinking_tokens' if ablation else 'thinking']:
            require(sum(int(r[field]) for r in group) == int(t[field]), (folder, field, t))
    print(folder.name, len(cases), 'rows verified')
    return {key(r): r for r in cases}


def main():
    answers = {}
    for bank, size in [('final24', 24), ('extension48', 48)]:
        folder = ROOT / 'data' / bank
        cases, refs = [[json.loads(line) for line in (folder / (name + '.jsonl')).read_text().splitlines()]
                       for name in ('cases', 'answers')]
        require(len(cases) == len(refs) == len({r['id'] for r in cases}) == size, bank)
        require([r['id'] for r in cases] == [r['id'] for r in refs], bank)
        answers.update({r['id']: r['posterior'] for r in refs})
        if bank == 'final24':
            subset = answers.copy()
    require(len(answers) == 72, 'Overlapping banks')
    sonnet = ROOT / 'results/sonnet55_72'
    main_rows = verify(sonnet, answers)
    for k, row in verify(sonnet / 'ablation24', subset, True).items():
        if k in main_rows:
            require(all(main_rows[k][f] == row[f] for f in ('prediction', 'correct', 'total')), k)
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
