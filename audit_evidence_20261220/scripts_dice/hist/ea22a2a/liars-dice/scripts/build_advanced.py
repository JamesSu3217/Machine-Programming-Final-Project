"""Generate or verify T3/T4 artifacts using exact Python and WebPPL inference."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ldice.advanced import candidates
from ldice.oracle import exact, bid_only
from ldice.prompts import scenario, reference_model
from ldice.textbook.experiment import evaluate, prompt_for
from ldice.textbook.protocol import grade_value

OUT = ROOT / 'data/advanced'


def validate_groups(rows):
    groups = defaultdict(list)
    for c in rows:
        groups[c['position_id']].append(c)
    if len(groups) != 6 or len({c['id'] for c in rows}) != 15:
        raise ValueError('Expected six positions and fifteen unique cases')
    for position, group in groups.items():
        first = group[0]
        for c in group:
            for field in ('own_dice', 'hidden_dice', 'quantity', 'face', 'split'):
                if c[field] != first[field]:
                    raise ValueError(position)
        if first['difficulty'] == 'T3':
            if {c['condition'] for c in group} != {'nonadversarial', 'adversarial', 'private_hand'}:
                raise ValueError(position)
            for c in group:
                if c['offers'] != first['offers'] or c['offers'][-1] != [c['face'], c['quantity'], True]:
                    raise ValueError(position)
        else:
            a, b = group
            if a['history'][1:] != b['history'][1:] or [a['history'][0], b['history'][0]] != [[0, False], [0, True]]:
                raise ValueError(position)


def verify(c):
    gold = exact(c)
    target = gold['posterior']
    if not 0 < target < 1:
        raise ValueError(c['id'])
    for mode in ('direct', 'repair'):
        prompt = prompt_for(c, mode)[1]
        if gold['posterior_exact'] in prompt or c['id'] in prompt:
            raise ValueError('Prompt contains answer or ID')
    control = c['condition'] == 'nonadversarial'
    if 'offers' in c and abs(gold['shortcuts']['last_only'] - bid_only(c)['posterior']) > 1e-12:
        raise ValueError('Single-bid baseline mismatch')
    for shortcut, value in gold['shortcuts'].items():
        if (grade_value(target, value)['status'] == 'pass') != control:
            raise ValueError((c['id'], shortcut))
    _, grade, key = evaluate(reference_model(c), 'repair', target)
    if grade['status'] != 'pass' or key is None or key['value'] is None:
        raise ValueError((c['id'], grade))
    error = abs(key['value'] - target)
    if error > 1e-9:
        raise ValueError((c['id'], error))
    return dict(id=c['id'], **gold, action='accept' if target >= .5 else 'challenge'), error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    cases = list(candidates())
    validate_groups(cases)
    answers = []
    questions = ['# T3 and T4 candidate questions', '']
    errors = []
    for c in cases:
        answer, error = verify(c)
        answers.append(answer)
        errors.append(error)
        questions.extend([f"## {c['id']} ({c['split']})", '', scenario(c), ''])
        print(c['id'], f"{answer['posterior']:.6f}", answer['action'])
    files = {'questions.md': '\n'.join(questions)}
    for name, rows in [('cases', cases), ('answers', answers)]:
        files[name + '.jsonl'] = ''.join(json.dumps(row) + '\n' for row in rows)
    if not args.check:
        OUT.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        path = OUT / name
        if args.check:
            if path.read_text() != content:
                raise ValueError(f'Outdated file: {name}')
        else:
            path.write_text(content)
    print(f'{len(cases)} cases verified. Maximum absolute WebPPL error {max(errors):.3g}')


if __name__ == '__main__':
    main()
