"""Validate the 72-question benchmark and optionally regenerate its files."""
import argparse
import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ldice import extension48, final24
from ldice.dataset import DATASET as BANK
from ldice.oracle import exact
from ldice.prompts import scenario, reference_model
from ldice.textbook.experiment import evaluate, prompt_for
from ldice.textbook.protocol import tolerance


def verify(c):
    gold = exact(c)
    p = gold['posterior']
    if not 0 < p < 1:
        raise ValueError(c['id'])
    for mode in ('direct', 'repair'):
        prompt = prompt_for(c, mode)[1]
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


def check(cases):
    if Counter(c['difficulty'] for c in cases) != dict(T2=12,nested=12,sensor=12,dual=12):
        raise ValueError('Unexpected size')
    texts = {scenario(c).strip() for c in cases}
    if len(texts) != 48 or len({c['id'] for c in cases}) != 48:
        raise ValueError('Duplicate case')
    positions = defaultdict(list)
    for c in cases:
        positions[c['position_id']].append(c)
    if len(positions) != 22:
        raise ValueError('Unexpected position count')
    for group in positions.values():
        a = group[0]
        if a['difficulty'] == 'T2':
            if {x['condition'] for x in group} != {'nonadversarial','private_hand','adversarial'}:
                raise ValueError(a['id'])
            continue
        left, right = group
        if sum(a!=b for a,b in zip(scenario(left).splitlines(),scenario(right).splitlines())) != 1:
            raise ValueError('Unmatched observations')
        for c in group:
            speaker, f, q, emitted = c['offers'][-1]
            if (speaker,f,q,emitted) != ('A',c['face'],c['quantity'],True):
                raise ValueError('Query mismatch')
            if set(c['histories']) != {x[0] for x in c['offers']}:
                raise ValueError('Speaker mismatch')
            if 'B' in c['histories'] and c['hidden_dice'] != 4:
                raise ValueError('Inconsistent hand sizes')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export', action='store_true')
    args = parser.parse_args()

    base = list(final24.generate())
    rows = list(extension48.generate())
    check(rows)
    all_cases = base + rows
    if len(all_cases) != 72 or len({c['id'] for c in all_cases}) != 72 or len({scenario(c) for c in all_cases}) != 72:
        raise ValueError('Expected 72 unique cases and question texts')
    with ThreadPoolExecutor(3) as pool:
        all_keys, errors = zip(*pool.map(verify, all_cases))
    if sum(k['action']=='accept' for k in all_keys[:24]) != 12:
        raise ValueError('Decision balance')
    answers = all_keys[24:]
    balance = Counter()
    for i, (c,k) in enumerate(zip(rows,answers)):
        p = k['posterior']
        if i >= 12:
            if i%2 and abs(answers[i-1]['posterior']-p) < .065:
                raise ValueError('Weak pair')
            if any(abs(p-x) <= 2*tolerance(p) for x in k['shortcuts'].values()):
                raise ValueError('Weak evidence')
        balance[c['difficulty'], k['action']] += 1
    if len(balance)!=8 or set(balance.values())!={6}:
        raise ValueError(balance)
    files = {}
    for name, data in [('cases',all_cases),('answers',all_keys)]:
        files[name+'.jsonl'] = ''.join(json.dumps(r,allow_nan=False)+'\n' for r in data)
    questions = ['# Liar’s Dice · 72 questions','','Treat each question independently. Give one probability between zero and one.','']
    key = ['# Answer key','','| No. | Case | Target | Decision |','|---|---|---:|---|']
    for i,(c,k) in enumerate(zip(all_cases, all_keys),1):
        if c['id']!=k['id']:
            raise ValueError('Key mismatch')
        questions.extend([f'## Question {i:02}', '', scenario(c).strip().replace('\n','\n\n'), ''])
        key.append(f"| {i:02} | {c['id']} | {k['posterior']:.9f} | {k['action']} |")
    files['questions.md']='\n'.join(questions)
    files['answers.md']='\n'.join(key)+'\n'
    for name,content in files.items():
        path=BANK/name
        if args.export:
            path.write_text(content)
        elif path.read_text()!=content:
            raise ValueError('Stale file '+name)
    print(f'72 verified, maximum absolute error {max(errors):.3g}')


if __name__=='__main__':
    main()
