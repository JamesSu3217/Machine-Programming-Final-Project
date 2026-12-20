"""Offline commands. No provider client is loaded here."""
import argparse
import json
from collections import defaultdict

from .. import advanced, extension48, final24, joint
from ..challenge import candidates
from ..oracle import exact
from ..prompts import reference_model
from .experiment import CASES, CONFIG, MAX_TRIES, MODES, ROOT, prompt_for, run_case
from .protocol import grade_value

OUT = ROOT / 'runs/textbook'


def write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w') as f:
        for row in rows:
            print(json.dumps(row, allow_nan=False), file=f)
    print(path)


def plan(cases, counts):
    for case in cases:
        for mode in MODES:
            system, prompt = prompt_for(case, mode)
            for cfg in CONFIG['models']:
                for k in range(counts[case['difficulty']]):
                    yield dict(problem=case['id'], position_id=case['position_id'],
                               level=case['difficulty'], category=case['condition'],
                               mode=mode, sample=k, settings=cfg, system=system, prompt=prompt)


def mock(cases):
    cfg = dict(name='mock-fix', model='mock', provider='offline', thinking=None)
    for case in cases:
        def answer(settings, system, messages):
            if len(messages) == 1:
                return dict(text='No program supplied.')
            return dict(text=reference_model(case))

        def direct(settings, system, messages):
            return dict(text='FINAL ANSWER: ' + exact(case)['posterior_exact'])

        for mode, callback in [('direct', direct), ('repair', answer)]:
            row = run_case(case, cfg, mode, 0, callback)
            if not row['final_correct'] or row['n_attempts'] != (2 if mode == 'repair' else 1):
                raise RuntimeError((case['id'], mode, row['grade']))
            yield row


def rescore():
    source = ROOT / 'results/cross_model/scores.jsonl'
    totals = defaultdict(lambda: dict(n=0, strict=0, textbook=0))
    rows = []
    for line in source.read_text().splitlines():
        old = json.loads(line)
        key = grade_value(old['target'], old['prediction'])
        strict = bool(old.get('numeric_pass'))
        counts = totals[old['model'] + '/' + old['method']]
        counts['n'] += 1
        counts['strict'] += strict
        counts['textbook'] += key['status'] == 'pass'
        rows.append(dict(protocol='historical_v2_numeric_only', model=old['model'],
                         method=old['method'], problem=old['id'], strict=strict, key=key))
    write_rows(OUT / 'historical.jsonl', rows)
    print(json.dumps(totals, indent=2))
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['plan', 'mock', 'rescore'])
    parser.add_argument('--bank', choices=['v2', 'v3-pilot', 'v3-reserve', 'v3', 'advanced', 'advanced-pilot', 'advanced-reserve', 't3', 't4', 'joint', 'final24', 'extension48', 'combined72'], default='v2')
    parser.add_argument('--position', help='Select one matched position, e.g. shared_02')
    parser.add_argument('--samples', type=int, default=1)
    parser.add_argument('--samples-by-tier', default='', help='Plan only, e.g. hard=3')
    args = parser.parse_args()
    if args.action == 'rescore':
        if args.bank != 'v2' or args.position or args.samples != 1 or args.samples_by_tier:
            parser.error('rescore uses all saved responses')
        rescore()
        return
    if args.bank == 'v2':
        bank = CASES
    elif args.bank in ('extension48', 'combined72'):
        bank = (final24.candidates() if args.bank == 'combined72' else []) + extension48.candidates()
    elif args.bank == 'final24':
        bank = final24.candidates()
    elif args.bank == 'joint':
        bank = joint.candidates()
    elif args.bank.startswith('v3'):
        bank = [c for c in candidates() if args.bank in ('v3', 'v3-' + c['split'])]
    else:
        bank = [c for c in advanced.candidates()
                if args.bank in ('advanced', 'advanced-' + c['split'], c['difficulty'].lower())]
    out = OUT if args.bank == 'v2' else OUT / args.bank
    cases = [c for c in bank if not args.position or c['position_id'] == args.position]
    if not cases:
        parser.error('unknown position')
    if args.action == 'mock':
        if args.samples != 1 or args.samples_by_tier:
            parser.error('mock runs one sample')
        write_rows(out / 'mock.jsonl', mock(cases))
        return
    counts = dict.fromkeys({c['difficulty'] for c in bank}, args.samples)
    for item in filter(None, args.samples_by_tier.split(',')):
        tier, _, n = item.partition('=')
        if tier not in counts or not n.isdecimal():
            parser.error('expected tier=N for a tier in this bank')
        counts[tier] = int(n)
    if min(counts.values()) < 1:
        parser.error('sample counts must be positive')
    rows = list(plan(cases, counts))
    write_rows(out / 'plan.jsonl', rows)
    print(f'{len(rows)} planned tasks, up to {MAX_TRIES * len(rows)} attempts. No API calls.')


if __name__ == '__main__':
    main()
