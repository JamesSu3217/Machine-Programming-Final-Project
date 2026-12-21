"""Verify a deterministic test bank and export student-facing questions and private keys."""
import argparse
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ldice.final24 import BANK, generate
from ldice.oracle import exact
from ldice.prompts import scenario, reference_model
from ldice.textbook.experiment import evaluate, prompt_for
from ldice.textbook.protocol import tolerance


def verify(c):
    gold = exact(c)
    p = gold['posterior']
    if not 0 < p < 1:
        raise ValueError(c['id'])
    for mode, enhanced in [('direct', False), ('repair', False), ('repair', True)]:
        prompt = prompt_for(c, mode, enhanced)[1]
        if c['id'] in prompt or gold['posterior_exact'] in prompt:
            raise ValueError('Answer leakage')
        if not all(line in prompt for line in scenario(c).strip().splitlines()[:-1]):
            raise ValueError('Incomplete prompt')
    for name, value in gold.get('shortcuts', {}).items():
        control = c['condition'] == 'nonadversarial' and name == 'last_only'
        if (abs(value-p) <= tolerance(p)) != control:
            raise ValueError((c['id'], name))
    if c['difficulty'] == 'T2' and abs(gold['bid_only']-p) <= tolerance(p):
        raise ValueError('Sensor has insufficient effect')
    _, grade, key = evaluate(reference_model(c), 'repair', p)
    if grade['status'] != 'pass' or not key or key['status'] != 'pass':
        raise ValueError((c['id'], grade))
    err = abs(key['value']-p)
    if err > 1e-9:
        raise ValueError((c['id'], err))
    print(c['id'], f'{p:.7f}', flush=True)
    return dict(id=c['id'], **gold, action='accept' if p >= .5 else 'challenge'), err


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export', action='store_true')
    args = parser.parse_args()
    cases = list(generate())
    if Counter(c['difficulty'] for c in cases) != dict(T1=3, T2=3, T3=6, T4=6, joint=6):
        raise ValueError('Unexpected tier sizes')
    texts = {scenario(c).strip() for c in cases}
    if len(texts) != 24 or len({c['id'] for c in cases}) != 24:
        raise ValueError('Duplicate cases')
    for path in ['cases', 'v2/cases', 'v3/cases', 'advanced/cases', 'joint/cases']:
        old = (BANK.parent / (path+'.jsonl')).read_text().splitlines()
        if any(scenario(json.loads(s)).strip() in texts for s in old):
            raise ValueError('Repeated scenario in '+path)
    with ThreadPoolExecutor(3) as pool:
        keys, errors = zip(*pool.map(verify, cases))
    if sum(k['action']=='accept' for k in keys) != 12:
        raise ValueError('Decision balance')
    questions = ['# Liar’s Dice · 24 probability questions', '',
                 'Treat each question as a separate game. Give the probability as a decimal between zero and one.', '']
    summary = ['# Answer key', '', '| Question | Case | Target | Action |', '|---|---|---:|---|']
    for i,(c,k) in enumerate(zip(cases, keys),1):
        questions.extend([f'## Question {i:02}', '', scenario(c).strip().replace('\n','\n\n'), ''])
        summary.append(f"| {i:02} | {c['id']} | {k['posterior']:.9f} | {k['action']} |")
    files = {'questions.md':'\n'.join(questions), 'key.md':'\n'.join(summary)+'\n'}
    for name, rows in [('cases',cases),('answers',keys)]:
        files[name+'.jsonl'] = ''.join(json.dumps(row)+'\n' for row in rows)
    for filename, content in files.items():
        path = BANK/filename
        if args.export:
            path.write_text(content)
        elif path.read_text() != content:
            raise ValueError(f'Stale file {filename}')
    print(f'24 verified, maximum absolute error {max(errors):.3g}')


if __name__ == '__main__':
    main()
