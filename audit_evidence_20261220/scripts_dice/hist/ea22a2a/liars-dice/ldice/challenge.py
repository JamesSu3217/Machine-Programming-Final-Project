"""V3 candidate bank. Enumerate ordered hands so adjacency retains its meaning."""
from fractions import Fraction
from itertools import product

from .oracle import bid_only
from .prompts import bid_scenario, bid_model

POLICIES = ('nonadversarial', 'adversarial', 'private_hand')
# Known hand, hidden count, face, threshold, split.
POSITIONS = {
    'sum': ([5, 3], 5, 5, 3, 'pilot'),
    'distinct': ([4, 2], 4, 4, 3, 'pilot'),
    'other': ([1, 2], 4, 2, 2, 'reserve'),
    'adjacent': ([6, 4], 5, 4, 3, 'reserve'),
}
EVENTS = {
    'sum': 'the sum of the hidden dice is at least 20',
    'distinct': 'all hidden dice show different faces',
    'other': 'at least two hidden dice show face 3',
    'adjacent': 'at least one pair of consecutive hidden dice in roll order shows equal faces (no wraparound)',
}
JS = {
    'sum': 'sum(dice) >= 20',
    'distinct': '_.uniq(dice).length === dice.length',
    'other': 'filter(function(d) { return d === 3; }, dice).length >= 2',
}


def candidates():
    for event, (own, n, face, quantity, split) in POSITIONS.items():
        for policy in POLICIES:
            yield dict(id=f'V3_{event}_{policy}', position_id='V3_'+event, condition=policy,
                       difficulty='challenge', own_dice=own, hidden_dice=n, face=face,
                       quantity=quantity, bid_observed=True, signal=event, split=split)


def scenario(case):
    description = bid_scenario(case).strip().rsplit('\n', 1)[0]
    return description + f"""
A public sensor inspects the same hidden dice in their original roll order. Its test is whether {EVENTS[case['signal']]}.
It reports positive with probability 0.85 if the test holds and 0.15 otherwise. Given the dice, the report and the bid are independent. The bidder does not use the report.
The sensor reported POSITIVE. Condition on both observations.
What is the probability that the fixed claim is true given the bid and the positive report?"""


def reference_model(case):
    line = '  return truth;'
    if case['signal'] == 'adjacent':
        test = ' || '.join(f'dice[{i}] === dice[{i+1}]' for i in range(case['hidden_dice']-1)) or 'false'
    else:
        test = JS[case['signal']]
    evidence = '  var event = ' + test + ';\n  factor(Math.log(event ? 0.85 : 0.15));\n'
    return bid_model(case).replace(line, evidence + line)


def exact(case):
    event = case['signal']
    test = {
        'sum': lambda h: sum(h) >= 20,
        'distinct': lambda h: len(set(h)) == len(h),
        'other': lambda h: h.count(3) >= 2,
        'adjacent': lambda h: any(a == b for a, b in zip(h, h[1:])),
    }[event]
    own = case['own_dice'].count(case['face'])
    totals = {name: [0, 0] for name in ('posterior', 'signal_only', 'perfect_sensor')}
    for hand in product(range(1, 7), repeat=case['hidden_dice']):
        k = hand.count(case['face'])
        truth = k + own >= case['quantity']
        bid = {'nonadversarial': 5, 'adversarial': 10 if truth else 3,
               'private_hand': (1, 4, 8, 10)[min(3, k)]}[case['condition']]
        hit = test(hand)
        signal = 17 if hit else 3
        totals['posterior'][truth] += bid * signal
        totals['signal_only'][truth] += signal
        totals['perfect_sensor'][truth] += bid * hit
    values = {name: Fraction(y, x+y) for name, (x, y) in totals.items()}
    return dict(posterior=float(values['posterior']), posterior_exact=str(values['posterior']),
                signal_only=float(values['signal_only']), perfect_sensor=float(values['perfect_sensor']),
                bid_only=bid_only(case)['posterior'])
