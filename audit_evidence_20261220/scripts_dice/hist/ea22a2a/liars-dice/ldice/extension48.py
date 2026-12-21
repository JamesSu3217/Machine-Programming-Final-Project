"""Frozen extension of Final 24. Only synthetic evidence affects selection."""
import json
from fractions import Fraction
from functools import lru_cache
from itertools import combinations_with_replacement
from math import factorial, prod
from pathlib import Path
from random import Random

from .advanced import TYPES, POLICIES
from .final24 import case
from .textbook.protocol import tolerance

BANK = Path(__file__).resolve().parents[1] / 'data/extension48'


SCREEN = frozenset({'E48_other', 'E48_adjacent', 'E48_nested_2', 'E48_sensor_4', 'E48_dual_3'})


def candidates():
    return [json.loads(s) for s in (BANK / 'cases.jsonl').read_text().splitlines()]


@lru_cache(None)
def hands(n):
    rows = []
    for h in combinations_with_replacement(range(1, 7), n):
        counts = tuple(h.count(i) for i in range(7))
        rows.append((counts, sum(h), factorial(n) // prod(map(factorial, counts))))
    return rows


def exact(c):
    # Sum over types separately for each bidder conditional on a shared hand.
    # The omitted denominators are constant within each diagnostic.
    totals = {k: [0, 0] for k in ('full', 'ignore_history', 'last_only')}
    if 'sensor' in c:
        totals['ignore_sensor'] = [0, 0]
    if 'B' in c['histories']:
        totals['ignore_B'] = [0, 0]
        totals['ignore_B_history'] = [0, 0]
    weights = {}
    for who, records in c['histories'].items():
        weights[who] = []
        for prior, yes, no in TYPES:
            w = prior
            for q, action in records:
                rate = q * yes + (100-q) * no
                w *= rate if action else 10000-rate
            weights[who].append(w)
    memo = {}
    for hand, total, mult in hands(c['hidden_dice']):
        bits = tuple(hand[f] + c['own_dice'].count(f) >= k for _, f, k, _ in c['offers'])
        if bits not in memo:
            factors = dict.fromkeys(totals, 1)
            for who, ws in weights.items():
                full = fresh = last = 0
                for (prior, yes, no), w in zip(TYPES, ws):
                    likelihood = 1
                    for i, (speaker, _, _, action) in enumerate(c['offers']):
                        if speaker != who:
                            continue
                        rate = yes if bits[i] else no
                        factor = rate if action else 100-rate
                        likelihood *= factor
                    full += likelihood * w
                    fresh += likelihood * prior
                    last += w * (factor if who == 'A' else 1)
                factors['full'] *= full
                factors['ignore_history'] *= fresh
                factors['last_only'] *= last
                if 'ignore_B_history' in factors:
                    factors['ignore_B_history'] *= fresh if who == 'B' else full
                if 'ignore_B' in factors and who == 'A':
                    factors['ignore_B'] = full
            memo[bits] = factors
        sensor = 1
        if 'sensor' in c:
            threshold, positive = c['sensor']
            sensor = 17 if (total >= threshold) == positive else 3
        for name, pair in totals.items():
            mass = memo[bits]['full'] if name == 'ignore_sensor' else memo[bits][name] * sensor
            pair[bits[-1]] += mult * mass
    results = {k: Fraction(v[1], sum(v)) for k, v in totals.items()}
    p = results.pop('full')
    return dict(posterior=float(p), posterior_exact=str(p), patterns=len(memo),
                shortcuts={k: float(v) for k, v in results.items()})


def scenario(c):
    two = 'B' in c['histories']
    lines = [
        'There are two bidders A and B. Their hidden types are drawn independently.' if two
        else 'There is one bidder A with a hidden type.',
        'Each bidder keeps the same type across all rounds and knows whether each offer is true.',
        'Type (prior, chance of emitting a true offer, chance of emitting a false offer): Conservative (40%, 90%, 5%), Normal (35%, 95%, 30%), Aggressive (25%, 95%, 75%).',
        'Conditional on types and claim truths, all emission decisions are independent.',
        'Each historical offer has an independent truth value, independent of types and current dice. Each percentage below is its probability of being true before the action.',
    ]
    for who, history in c['histories'].items():
        for i, (q, act) in enumerate(history, 1):
            lines.append(f"Bidder {who}, past offer {i} ({q}%): {'emitted' if act else 'withheld'}.")
    lines.append(f"Your known dice are {c['own_dice']}. " + (
        'A and B each have two hidden dice, four hidden dice in total.' if two
        else f"A has {c['hidden_dice']} hidden dice."))
    lines.extend(['Hidden dice are independent fair six-sided dice. Ones are ordinary. All current counts include every player’s dice.',
                  'The current offers were fixed before rolling and all use the same unchanged hands. Consider every action, including withheld offers.'])
    for i, (who, face, k, act) in enumerate(c['offers'], 1):
        lines.append(f"Offer {i} claims at least {k} occurrence(s) of face {face}. Bidder {who} {'emitted' if act else 'withheld'} it.")
    if 'sensor' in c:
        threshold, positive = c['sensor']
        lines.append(f"A sensor reports positive with probability 0.85 if the hidden dice alone sum to at least {threshold}, and 0.15 otherwise. Its noise is independent of the bidders and their actions given the dice. The report was {'positive' if positive else 'negative'}.")
    lines.append('Given all observations, what is the probability that the final claim is true?')
    return '\n'.join(lines)


def reference_model(c):
    # Enumerate ordered dice and latent types jointly in WebPPL.
    lines = ['var model = function() {']
    for who, records in c['histories'].items():
        lines += [f'var z{who} = categorical({{vs:[0,1,2], ps:[0.4,0.35,0.25]}});',
                  f'var y{who} = [0.9,0.95,0.95][z{who}];',
                  f'var n{who} = [0.05,0.3,0.75][z{who}];']
        for q, action in records:
            lines.append(f'observe(Bernoulli({{p:{q/100}*y{who}+{1-q/100}*n{who}}}), {str(action).lower()});')
    lines += [f"var dice = repeat({c['hidden_dice']}, function() {{ return randomInteger(6)+1; }});",
              f"var allDice = dice.concat({c['own_dice']});",
              'var count = function(f) { return filter(function(x) {return x===f;}, allDice).length; };']
    for i, (who, face, k, action) in enumerate(c['offers']):
        lines.append(f'var t{i} = count({face}) >= {k};')
        lines.append(f'observe(Bernoulli({{p:t{i} ? y{who} : n{who}}}), {str(action).lower()});')
    if 'sensor' in c:
        threshold, positive = c['sensor']
        lines.append(f'observe(Bernoulli({{p:sum(dice)>={threshold} ? 0.85 : 0.15}}), {str(positive).lower()});')
    return '\n'.join(lines + [f'return t{i};', '};'])


def pair(rng, tier, j):
    n = 4 if tier == 'dual' else 4 + j % 2
    length = 4 + j % 3
    # Within each tier and offer length, two of four targets exceed 0.5.
    offset = ('nested', 'sensor', 'dual').index(tier)
    high = (j + offset) % 3
    if j >= 3:
        high = 2 - high
    for _ in range(3000):
        own = rng.sample(range(1, 7), 2)
        faces = rng.sample(range(1, 7), length-1)
        faces.append(faces[0])
        actors = ['B' if tier == 'dual' and i % 2 == 0 and i < length-1 else 'A'
                  for i in range(length)]
        offers = [[who, f, own.count(f)+rng.choice([1, 2]), rng.choice([True, False])]
                  for who, f in zip(actors, faces)]
        offers[-1][2] = 2*own.count(faces[0])+3-offers[0][2]
        offers[-1][3] = True
        histories = {who: [[rng.choice([0, 15, 35, 65, 90, 100]), rng.choice([False, True])]
                           for _ in range(3+j%3)] for who in sorted(set(actors))}
        pos = f'E48_{tier}_{j+1}'
        rows = []
        for action in (False, True):
            seq = [x.copy() for x in offers]
            extra = {}
            if tier == 'sensor':
                extra['sensor'] = [4*n, action]
            else:
                seq[0][3] = action
            rows.append(dict(id=f'{pos}_{int(action)}', bank='extension48', position_id=pos,
                             condition=tier, difficulty=tier, own_dice=own, hidden_dice=n,
                             face=faces[-1], quantity=seq[-1][2], offers=seq, histories=histories,
                             bid_observed=True, **extra))
        keys = [exact(c) for c in rows]
        ps = [k['posterior'] for k in keys]
        if sum(p >= .5 for p in ps) != high or abs(ps[0]-ps[1]) < .065:
            continue
        if all(.06 < p < .94 and all(abs(v-p) > 2*tolerance(p) for v in k['shortcuts'].values())
               for p,k in zip(ps,keys)):
            return rows
    raise ValueError((tier,j))


def generate():
    for event, own, n, need in [('distinct',[5,1],4,1), ('other',[6,2],5,1),
                                ('adjacent',[2,1],4,2), ('sum',[1,5],4,2)]:
        for policy in POLICIES:
            row = case('T2',event,policy,own,n,own[0],need+1,policy,signal=event)
            row.update(id=f'E48_{event}_{policy}',position_id='E48_'+event,bank='extension48')
            yield row
    for tier in ('nested','sensor','dual'):
        for j in range(6):
            yield from pair(Random(f'extension48-{tier}-{j}'),tier,j)
