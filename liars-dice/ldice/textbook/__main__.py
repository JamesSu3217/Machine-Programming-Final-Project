"""Offline commands. No provider client is loaded here."""
import argparse
import json

from ..oracle import exact
from ..prompts import reference_model
from .experiment import CASES, CONFIG, MODES, ROOT, prompt_for, run_case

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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['plan', 'mock'])
    parser.add_argument('--tier', choices=sorted({c['difficulty'] for c in CASES}))
    parser.add_argument('--position', help='Select one matched position, e.g. F24_S1')
    parser.add_argument('--samples', type=int, default=1)
    parser.add_argument('--samples-by-tier', default='', help='Plan only, e.g. T4=3')
    args = parser.parse_args()
    bank = [c for c in CASES if not args.tier or c['difficulty']==args.tier]
    out = OUT / 'combined72'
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
    print(f'{len(rows)} planned tasks. No API calls.')


if __name__ == '__main__':
    main()
