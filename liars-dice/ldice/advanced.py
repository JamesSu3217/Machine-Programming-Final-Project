"""Sequential bids and persistent latent strategies for the textbook runner."""
from fractions import Fraction
from itertools import product
from math import comb, prod

from .challenge import POLICIES

# Each offer is (face, minimum combined count, emitted).
SEQUENCES = [
    ([5, 3], 4, [(3, 3, True), (5, 2, True)]),
    ([2, 6], 4, [(2, 2, True), (4, 2, False), (2, 3, True)]),
    ([1, 4], 5, [(3, 1, False), (6, 2, True), (4, 3, True)]),
]
# Prior, true-bid rate, false-bid rate in percent.
TYPES = [(40, 90, 5), (35, 95, 30), (25, 95, 75)]
# Each historical record gives a pre-action truth probability (%) and action.
# The paired records change only the first action.
HISTORIES = [
    ([2, 5], 4, 5, 3, [(0, False), (100, True), (0, False)]),
    ([4, 6], 5, 4, 3, [(0, False), (35, True), (100, False), (0, False)]),
    ([3, 3], 4, 1, 2, [(0, False), (20, False), (65, True), (0, False)]),
]


def candidates():
    for i, (own, n, offers) in enumerate(SEQUENCES, 1):
        face, quantity, _ = offers[-1]
        for policy in POLICIES:
            yield dict(id=f'T3_{i:02}_{policy}', position_id=f'T3_{i:02}', difficulty='T3',
                       condition=policy, own_dice=own, hidden_dice=n, face=face, quantity=quantity,
                       bid_observed=True, split='pilot' if i == 1 else 'reserve',
                       offers=[list(x) for x in offers])
    for i, (own, n, face, quantity, history) in enumerate(HISTORIES, 1):
        for action in (False, True):
            records = [(0, action), *history[1:]]
            yield dict(id=f'T4_{i:02}_{int(action)}', position_id=f'T4_{i:02}', difficulty='T4',
                       condition='latent', own_dice=own, hidden_dice=n, face=face, quantity=quantity,
                       bid_observed=True, split='pilot' if i == 1 else 'reserve',
                       history=[list(x) for x in records])


RULES = {
    'nonadversarial': 'Each emission probability is 0.5 regardless of the dice.',
    'adversarial': 'The bidder sees both hands and emits with probability 1 if the current claim is true and 0.3 otherwise.',
    'private_hand': 'The bidder sees only the hidden hand. For each offer, K counts its face in that hand alone. Emission probabilities for K=0, 1, 2, or at least 3 are 0.1, 0.4, 0.8, and 1 respectively.',
}


def scenario(c):
    lines = [
        'All dice are independent fair six-sided dice. Ones are ordinary faces.',
        f"Your current dice are {c['own_dice']}. The bidder holds {c['hidden_dice']} hidden dice.",
        'Every candidate claim is fixed before rolling. Counts include both hands.',
    ]
    if 'offers' in c:
        lines.extend([
            'The same bidder considers these offers in order on one unchanged roll. Every offer is considered even after a withheld bid.',
            'Given both hands, the emission decisions are independent.', RULES[c['condition']],
        ])
        for i, (face, minimum, emitted) in enumerate(c['offers'], 1):
            lines.append(f"Offer {i} claims at least {minimum} occurrence(s) of face {face}. "
                         f"The bidder {'emitted' if emitted else 'withheld'} this bid.")
    else:
        lines.extend([
            'One bidder type is drawn once and persists across all rounds. The bidder knows each claim’s truth.',
            'The following rows give the prior, emission probability when true, and emission probability when false.',
            'Conservative (40%, 90%, 5%), Normal (35%, 95%, 30%), Aggressive (25%, 95%, 75%).',
            'Each past round uses fresh independent dice. Its truth is independent of type and other rounds. '
            'The historical truth probabilities below are supplied before observing actions. '
            'Given type and truths, actions are independent across rounds.',
        ])
        for i, (q, emitted) in enumerate(c['history'], 1):
            lines.append(f"Past round {i} had a {q}% chance of a true claim. "
                         f"The bidder {'emitted' if emitted else 'withheld'} it.")
        lines.append(f"The bidder now emits the claim of at least {c['quantity']} occurrence(s) of face {c['face']}.")
    lines.append('Given all observations, what is the probability that the final claim is true?')
    return '\n'.join(lines)


def sequential(c):
    masses = [0, 0]
    last_only = [0, 0]
    for hand in product(range(1, 7), repeat=c['hidden_dice']):
        weight = 1
        for face, minimum, emitted in c['offers']:
            k = hand.count(face)
            truth = k + c['own_dice'].count(face) >= minimum
            rate = {'nonadversarial': 5, 'adversarial': 10 if truth else 3,
                    'private_hand': (1, 4, 8, 10)[min(k, 3)]}[c['condition']]
            likelihood = rate if emitted else 10 - rate
            weight *= likelihood
        masses[truth] += weight
        last_only[truth] += likelihood
    return Fraction(masses[1], sum(masses)), {'last_only': Fraction(last_only[1], sum(last_only))}


def latent(c):
    n = c['hidden_dice']
    needed = c['quantity'] - c['own_dice'].count(c['face'])
    wins = sum(comb(n, k) * 5**(n-k) for k in range(max(0, needed), n+1))
    losses = 6**n - wins
    weighted = []
    for prior, yes, no in TYPES:
        factors = []
        for q, emitted in c['history']:
            rate = q * yes + (100-q) * no
            factors.append(rate if emitted else 10000-rate)
        weighted.append((prior * prod(factors), yes, no))

    def posterior(rows):
        good = sum(w * yes * wins for w, yes, no in rows)
        bad = sum(w * no * losses for w, yes, no in rows)
        return Fraction(good, good + bad)

    stale = sum(w * posterior([(1, yes, no)]) for w, yes, no in weighted) / sum(w for w, _, _ in weighted)
    return posterior(weighted), {'ignore_history': posterior(TYPES), 'stale_type_weights': stale}


def exact(c):
    target, shortcuts = sequential(c) if 'offers' in c else latent(c)
    return dict(posterior=float(target), posterior_exact=str(target),
                shortcuts={name: float(value) for name, value in shortcuts.items()})


def reference_model(c):
    lines = ['var model = function() {']
    dice_lines = [
             f"  var dice = repeat({c['hidden_dice']}, function() {{ return randomInteger(6) + 1; }});",
             '  var count = function(f) { return filter(function(x) { return x === f; }, dice).length; };']
    if 'offers' in c:
        lines.extend(dice_lines)
        for i, (face, minimum, emitted) in enumerate(c['offers']):
            lines.append(f'  var k{i} = count({face});')
            lines.append(f"  var t{i} = k{i} + {c['own_dice'].count(face)} >= {minimum};")
            p = {'nonadversarial': '0.5', 'adversarial': f'(t{i} ? 1 : 0.3)',
                 'private_hand': f'[0.1,0.4,0.8,1][Math.min(k{i},3)]'}[c['condition']]
            lines.append(f'  observe(Bernoulli({{p: {p}}}), {str(emitted).lower()});')
        lines.append(f'  return t{i};')
    else:
        lines.extend(['  var z = categorical({vs:[0,1,2], ps:[0.4,0.35,0.25]});',
                      '  var rate = function(t) { return t ? [0.9,0.95,0.95][z] : [0.05,0.3,0.75][z]; };'])
        for q, emitted in c['history']:
            truth = {0: 'false', 100: 'true'}.get(q, f'flip({q/100})')
            lines.append(f'  observe(Bernoulli({{p: rate({truth})}}), {str(emitted).lower()});')
        lines.extend(dice_lines)
        lines.append(f"  var truth = count({c['face']}) + {c['own_dice'].count(c['face'])} >= {c['quantity']};")
        lines.extend(['  observe(Bernoulli({p: rate(truth)}), true);', '  return truth;'])
    return '\n'.join(lines + ['};'])
