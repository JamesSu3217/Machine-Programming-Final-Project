"""Joint inference over a persistent bidder type and a shared current hand."""
import json
from collections import Counter
from fractions import Fraction
from itertools import combinations_with_replacement
from math import factorial, prod
from pathlib import Path

from .advanced import TYPES

BANK = Path(__file__).resolve().parents[1] / 'data/joint'


def candidates():
    return [json.loads(s) for s in (BANK / 'cases.jsonl').read_text().splitlines()]


def patterns(c):
    """Compress ordered hands by the truth values of every current claim."""
    n = c['hidden_dice']
    counts = Counter()
    for hand in combinations_with_replacement(range(1, 7), n):
        dice = list(hand) + c['own_dice']
        bits = tuple(dice.count(face) >= minimum for face, minimum, _ in c['offers'])
        counts[bits] += factorial(n) // prod(factorial(v) for v in Counter(hand).values())
    return counts


def exact(c):
    counts = patterns(c)
    actions = [a for _, _, a in c['offers']]
    last = len(actions) - 1
    normalizers = Counter()
    stale = Fraction()
    history_mass = 0
    for prior, yes, no in TYPES:
        weight = prior
        for q, emitted in c['history']:
            rate = q * yes + (100-q) * no
            weight *= rate if emitted else 10000-rate
        mass = [0, 0]
        for bits, multiplicity in counts.items():
            rates = [yes if truth else no for truth in bits]
            factors = [p if a else 100-p for a, p in zip(actions, rates)]
            joint = multiplicity * prod(factors)
            mass[bits[last]] += joint
            normalizers['no_history', bits[last]] += prior * joint
            normalizers['last_only', bits[last]] += weight * multiplicity * factors[last]
        for truth in (0, 1):
            normalizers['full', truth] += weight * mass[truth]
        stale += weight * Fraction(mass[1], sum(mass))
        history_mass += weight

    def normalized(key):
        wins = normalizers[key, True]
        return Fraction(wins, wins + normalizers[key, False])

    target = normalized('full')
    return dict(posterior=float(target), posterior_exact=str(target),
                patterns=len(counts), workload=len(TYPES)*len(counts)*len(actions),
                shortcuts=dict(ignore_history=float(normalized('no_history')),
                               last_only=float(normalized('last_only')),
                               stale_weights=float(stale / history_mass)))


def scenario(c):
    lines = [
        'One bidder has a single hidden type throughout all past rounds and the current round.',
        'The bidder knows the truth of each claim. The table gives type prior, probability of emitting a true claim, and probability of emitting a false claim, in that order.',
        'Conservative (40%, 90%, 5%), Normal (35%, 95%, 30%), Aggressive (25%, 95%, 75%).',
        'Given the type and all claim truths, emission decisions are independent. Each offer is either emitted or withheld.',
        'Each past round has one independent claim. Its truth probability is given before the action. Past truths are independent of type and of the current dice.',
    ]
    for i, (q, emitted) in enumerate(c['history'], 1):
        lines.append(f"Past round {i} had a {q}% chance of a true claim. The bidder {'emitted' if emitted else 'withheld'} it.")
    lines.extend([
        f"Your current dice are {c['own_dice']}. The bidder has {c['hidden_dice']} independent fair six-sided dice. Ones are ordinary faces.",
        'The following offers were fixed before rolling. Every offer is considered in order, even after a withheld bid. Both hands stay unchanged. Counts include both hands.',
    ])
    for i, (face, minimum, emitted) in enumerate(c['offers'], 1):
        lines.append(f"Offer {i} claims at least {minimum} occurrence(s) of face {face}. The bidder {'emitted' if emitted else 'withheld'} it.")
    lines.append('Given all past and current actions, what is the probability that the final claim is true?')
    return '\n'.join(lines)


def reference_model(c):
    lines = ['var model = function() {',
             '  var z = categorical({vs:[0,1,2], ps:[0.4,0.35,0.25]});',
             '  var yes = [0.90,0.95,0.95][z];',
             '  var no = [0.05,0.30,0.75][z];']
    for q, emitted in c['history']:
        lines.append(f'  observe(Bernoulli({{p: {q/100} * yes + {(100-q)/100} * no}}), {str(emitted).lower()});')
    lines.extend([
        f"  var hidden = repeat({c['hidden_dice']}, function() {{ return randomInteger(6) + 1; }});",
        f"  var hand = hidden.concat({c['own_dice']});",
        '  var count = function(f) { return filter(function(x) { return x === f; }, hand).length; };',
    ])
    for i, (face, minimum, emitted) in enumerate(c['offers']):
        lines.append(f'  var t{i} = count({face}) >= {minimum};')
        lines.append(f'  factor(Math.log(t{i} ? yes : no));' if emitted else
                     f'  factor(Math.log(t{i} ? 1-yes : 1-no));')
    return '\n'.join(lines + [f'  return t{i};', '};'])
