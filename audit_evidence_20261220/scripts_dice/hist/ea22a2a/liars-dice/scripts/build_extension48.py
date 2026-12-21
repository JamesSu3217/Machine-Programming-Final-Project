"""Validate new questions separately and publish a combined reading copy."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_final24 import verify
from ldice import final24
from ldice.extension48 import BANK, generate
from ldice.prompts import scenario
from ldice.textbook.protocol import tolerance


def check(cases):
    if Counter(c['difficulty'] for c in cases) != dict(T2=12,nested=12,sensor=12,dual=12):
        raise ValueError('Unexpected size')
    texts = {scenario(c).strip() for c in cases}
    if len(texts) != 48 or len({c['id'] for c in cases}) != 48:
        raise ValueError('Duplicate case')
    for name in ('cases','v2/cases','v3/cases','advanced/cases','joint/cases','final24/cases'):
        rows = (BANK.parent / (name+'.jsonl')).read_text().splitlines()
        if any(scenario(json.loads(line)).strip() in texts for line in rows):
            raise ValueError('Repeated scenario in '+name)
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
    rows = list(generate())
    check(rows)
    with ThreadPoolExecutor(4) as pool:
        answers, errors = zip(*pool.map(verify,rows))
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
    for name, data in [('cases',rows),('answers',answers)]:
        files[name+'.jsonl'] = ''.join(json.dumps(r,allow_nan=False)+'\n' for r in data)
    old_keys = [json.loads(x) for x in (final24.BANK/'answers.jsonl').read_text().splitlines()]
    questions = ['# Liar’s Dice · 72 questions','','Treat each question independently. Give one probability between zero and one.','']
    key = ['# Answer key','','| No. | Case | Target | Decision |','|---|---|---:|---|']
    for i,(c,k) in enumerate(zip(final24.candidates()+rows, old_keys+list(answers)),1):
        if c['id']!=k['id']:
            raise ValueError('Key mismatch')
        questions.extend([f'## Question {i:02}', '', scenario(c).strip().replace('\n','\n\n'), ''])
        key.append(f"| {i:02} | {c['id']} | {k['posterior']:.9f} | {k['action']} |")
    files['questions72.md']='\n'.join(questions)
    files['key72.md']='\n'.join(key)+'\n'
    for name,content in files.items():
        path=BANK/name
        if args.export:
            path.write_text(content)
        elif path.read_text()!=content:
            raise ValueError('Stale file '+name)
    print(f'48 verified, maximum absolute error {max(errors):.3g}')


if __name__=='__main__':
    main()
