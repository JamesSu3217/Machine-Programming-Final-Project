"""Verify the frozen joint bank and optionally export its English questions and keys."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ldice.joint import BANK, candidates, patterns
from ldice.oracle import exact
from ldice.prompts import scenario, reference_model
from ldice.textbook.experiment import evaluate, prompt_for
from ldice.textbook.protocol import tolerance


def verify(c):
    key = exact(c)
    target = key['posterior']
    if sum(patterns(c).values()) != 6**c['hidden_dice']:
        raise ValueError(c['id'])
    if key['workload'] < 300 or not .08 < target < .92:
        raise ValueError((c['id'], key))
    for name, value in key['shortcuts'].items():
        if abs(value-target) < 2*tolerance(target):
            raise ValueError((c['id'], name))
    if c['offers'][-1] != [c['face'], c['quantity'], True]:
        raise ValueError('Final offer mismatch')
    for mode, enhanced in [('direct', False), ('repair', False), ('repair', True)]:
        prompt = prompt_for(c, mode, enhanced)[1]
        if key['posterior_exact'] in prompt or c['id'] in prompt:
            raise ValueError('Gold or ID in prompt')
        if not all(line in prompt for line in scenario(c).splitlines()[:-1]):
            raise ValueError('Missing evidence')
    _, grade, result = evaluate(reference_model(c), 'repair', target)
    if grade['status'] != 'pass' or not result or result['value'] is None:
        raise ValueError((c['id'], grade))
    error = abs(result['value']-target)
    if error > 1e-9:
        raise ValueError((c['id'], error))
    print(f"{c['id']}   work {key['workload']:4}   P {target:.7f}   error {error:.2g}", flush=True)
    return dict(id=c['id'], **key, action='accept' if target >= .5 else 'challenge'), error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export', action='store_true')
    args = parser.parse_args()
    cases = candidates()
    if len(cases) != 12 or len({c['position_id'] for c in cases}) != 12:
        raise ValueError('Expected twelve distinct positions')
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(verify, cases))
    keys, errors = zip(*results)
    if len({k['posterior_exact'] for k in keys}) != 12:
        raise ValueError('Repeated target')
    if sum(k['action'] == 'accept' for k in keys) != 6:
        raise ValueError('Unbalanced decisions')
    questions = ['# Joint inference questions', '']
    for c in cases:
        questions.extend(['## '+c['id'], '', scenario(c), ''])
    files = {'questions.md': '\n'.join(questions),
             'answers.jsonl': ''.join(json.dumps(k)+'\n' for k in keys)}
    for name, data in files.items():
        path = BANK/name
        if args.export:
            path.write_text(data)
        elif path.read_text() != data:
            raise ValueError('Stale file '+name)
    print(f'All twelve verified. Maximum absolute error {max(errors):.3g}.')


if __name__ == '__main__':
    main()
