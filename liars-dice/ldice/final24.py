"""Fixed, paired 24-question Liar's Dice bank."""
import json
from pathlib import Path
from random import Random

from .advanced import POLICIES
from .joint import exact as joint_key

BANK = Path(__file__).resolve().parents[1] / 'data/final24'


def candidates():
    return [json.loads(line) for line in (BANK / 'cases.jsonl').read_text().splitlines()]


def case(tier, position, variant, own, n, face, threshold, condition, **extra):
    return dict(id=f'F24_{tier}_{position}_{variant}', position_id=f'F24_{position}',
                bank='final24', difficulty=tier, own_dice=own, hidden_dice=n,
                face=face, quantity=threshold, condition=condition, bid_observed=True, **extra)


def generate():
    for tier in ('T1', 'T2'):
        for policy in POLICIES:
            extra = {'signal': 'sum'} if tier == 'T2' else {}
            yield case(tier, 'S1', policy, [6, 2], 5, 6, 3, policy, **extra)

    sequences = [
        ([3, 6], 4, [[2, 2, True], [3, 2, True], [6, 2, True]]),
        ([2, 4], 5, [[4, 2, True], [6, 1, False], [4, 3, False], [2, 3, True]]),
    ]
    for i, (own, n, offers) in enumerate(sequences, 1):
        face, threshold, _ = offers[-1]
        for policy in POLICIES:
            yield case('T3', f'SEQ{i}', policy, own, n, face, threshold, policy, offers=offers)

    histories = [
        ([1, 5], 5, 1, [[15, False], [65, True]]),
        ([2, 6], 4, 2, [[30, False], [80, True], [0, False]]),
        ([5, 4], 4, 4, [[20, False], [50, False], [0, False], [85, True]]),
    ]
    for i, (own, n, face, tail) in enumerate(histories, 1):
        for emitted in (False, True):
            yield case('T4', f'H{i}', int(emitted), own, n, face, 3, 'latent',
                       history=[[0, emitted], *tail])

    rng = Random(241219)
    for length in (3, 4, 5):
        for j in range(2):
            for _ in range(1000):
                own = rng.sample(range(1, 7), 2)
                faces = rng.sample(range(1, 7), length)
                offers = [[f, own.count(f) + rng.choice([1, 1, 2]), rng.choice([True, False])]
                          for f in faces]
                offers[-1][-1] = True
                if all(a for _, _, a in offers):
                    continue
                history = [[rng.choice([0, 15, 30, 45, 65, 80, 100]), rng.choice([True, False])]
                           for _ in range(length)]
                row = case('joint', f'J{length}{j}', 'mixed', own, 4+j, faces[-1],
                           offers[-1][1], 'latent_sequential', offers=offers, history=history)
                gold = joint_key(row)
                p = gold['posterior']
                if not .1 < p < .9 or (p >= .5) != (j == length % 2):
                    continue
                if min(abs(p-v) for v in gold['shortcuts'].values()) < .04*p:
                    continue
                if gold['workload'] < {3: 54, 4: 120, 5: 300}[length]:
                    continue
                yield row
                break
            else:
                raise ValueError('Joint selection failed')
