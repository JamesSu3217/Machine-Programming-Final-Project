"""Build the small matched V3 bank and its offline diagnostic key."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ldice.challenge import candidates
from ldice.oracle import exact
from ldice.prompts import scenario
from ldice.textbook.protocol import grade_value

OUT = ROOT / 'data/v3'


def build():
    rows = list(candidates())
    keys = []
    questions = ['# V3 candidate questions', '', 'Each method wraps the same scenario in its own instructions.', '']
    for c in rows:
        gold = exact(c)
        p = gold['posterior']
        checks = {k: grade_value(p, gold[k])['status'] for k in ('bid_only', 'signal_only', 'perfect_sensor')}
        expected = 'pass' if c['condition'] == 'nonadversarial' else 'wrong_answer'
        if checks != dict(bid_only='wrong_answer', signal_only=expected, perfect_sensor='wrong_answer'):
            raise ValueError((c['id'], checks))
        keys.append(dict(id=c['id'], **gold, action='accept' if p >= .5 else 'challenge', checks=checks))
        questions.extend(['## ' + c['id'], '', scenario(c), ''])
        print(c['id'], f'{p:.6f}', keys[-1]['action'])
    for filename, data in [('cases', rows), ('answers', keys)]:
        (OUT / (filename + '.jsonl')).write_text(''.join(json.dumps(r) + '\n' for r in data))
    (OUT / 'questions.md').write_text('\n'.join(questions))


if __name__ == '__main__':
    build()
