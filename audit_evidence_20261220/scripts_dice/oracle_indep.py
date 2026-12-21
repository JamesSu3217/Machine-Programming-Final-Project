"""Independent brute-force oracle for the 72 Liar's Dice questions.

Written by the auditor from the question semantics (questions.md); does NOT import project code.
Enumerates every ordered hidden roll (6^n) and every bidder-type assignment with exact Fractions.
Usage: python -I oracle_indep.py <dataset_dir> <out_json>
"""
import json
import sys
from fractions import Fraction as F
from itertools import product

TYPES = [(F(40, 100), F(90, 100), F(5, 100)),
         (F(35, 100), F(95, 100), F(30, 100)),
         (F(25, 100), F(95, 100), F(75, 100))]
PRIV = [F(1, 10), F(4, 10), F(8, 10), F(1)]


def policy_rate(cond, truth, k_hidden):
    if cond == 'nonadversarial':
        return F(1, 2)
    if cond == 'adversarial':
        return F(1) if truth else F(3, 10)
    if cond == 'private_hand':
        return PRIV[min(k_hidden, 3)]
    raise ValueError(cond)


def signal_event(name, hand):
    if name == 'sum':
        return sum(hand) >= 20
    if name == 'distinct':
        return len(set(hand)) == len(hand)
    if name == 'other':
        return sum(1 for d in hand if d == 3) >= 2
    if name == 'adjacent':
        return any(hand[i] == hand[i + 1] for i in range(len(hand) - 1))
    raise ValueError(name)


def history_weights(records, use_history=True):
    """Unnormalised P(type) * P(history | type) for one bidder."""
    out = []
    for prior, yes, no in TYPES:
        w = prior
        if use_history:
            for q, emitted in records:
                q = F(q, 100)
                rate = q * yes + (1 - q) * no
                w *= rate if emitted else 1 - rate
        out.append(w)
    return out


def solve(c, variant='full'):
    """Return exact P(final claim true | observations).

    variant: 'full' | 'ignore_history' | 'ignore_sensor' | 'ignore_B' (drop bidder B entirely)
             | 'ignore_bid' (T1/T2: drop the bid) | 'ignore_signal' (T2: drop sensor)
    """
    n = c['hidden_dice']
    own = c['own_dice']
    fam = c['difficulty']
    num = F(0)
    den = F(0)
    for hand in product(range(1, 7), repeat=n):
        allc = lambda f: hand.count(f) + own.count(f)
        if fam in ('T1', 'T2'):
            k = hand.count(c['face'])
            truth = allc(c['face']) >= c['quantity']
            w = F(1)
            if variant != 'ignore_bid':
                w *= policy_rate(c['condition'], truth, k)
            if 'signal' in c and variant != 'ignore_signal':
                w *= F(85, 100) if signal_event(c['signal'], hand) else F(15, 100)
        elif fam == 'T3':
            w = F(1)
            for face, minimum, emitted in c['offers']:
                truth = allc(face) >= minimum
                r = policy_rate(c['condition'], truth, hand.count(face))
                w *= r if emitted else 1 - r
            # target: last offer
        elif fam == 'T4':
            truth = allc(c['face']) >= c['quantity']
            ws = history_weights(c['history'], variant != 'ignore_history')
            w = sum(wt * (yes if truth else no) for wt, (_, yes, no) in zip(ws, TYPES))
        elif fam == 'joint':
            ws = history_weights(c['history'], variant != 'ignore_history')
            w = F(0)
            for wt, (_, yes, no) in zip(ws, TYPES):
                lik = F(1)
                for face, minimum, emitted in c['offers']:
                    t = allc(face) >= minimum
                    r = yes if t else no
                    lik *= r if emitted else 1 - r
                w += wt * lik
            face, minimum, _ = c['offers'][-1]
            truth = allc(face) >= minimum
        elif fam in ('nested', 'sensor', 'dual'):
            w = F(1)
            for who, records in c['histories'].items():
                if variant == 'ignore_B' and who == 'B':
                    continue
                ws = history_weights(records, variant != 'ignore_history')
                tot = F(0)
                for wt, (_, yes, no) in zip(ws, TYPES):
                    lik = F(1)
                    for speaker, face, kk, act in c['offers']:
                        if speaker != who:
                            continue
                        t = allc(face) >= kk
                        r = yes if t else no
                        lik *= r if act else 1 - r
                    tot += wt * lik
                w *= tot
            if 'sensor' in c and variant != 'ignore_sensor':
                thr, positive = c['sensor']
                hit = sum(hand) >= thr
                p_pos = F(85, 100) if hit else F(15, 100)
                w *= p_pos if positive else 1 - p_pos
            _, face, kk, _ = c['offers'][-1]
            truth = allc(face) >= kk
        else:
            raise ValueError(fam)
        if fam == 'T3':
            face, minimum, _ = c['offers'][-1]
            truth = allc(face) >= minimum
        den += w
        if truth:
            num += w
    return num / den


def main():
    ds = sys.argv[1]
    cases = [json.loads(l) for l in open(ds + '/cases.jsonl', encoding='utf-8')]
    answers = [json.loads(l) for l in open(ds + '/answers.jsonl', encoding='utf-8')]
    out = []
    worst = 0.0
    mism = []
    for c, a in zip(cases, answers):
        assert c['id'] == a['id']
        p = solve(c)
        exact_match = (str(p) == a['posterior_exact'])
        diff = abs(float(p) - a['posterior'])
        worst = max(worst, diff)
        if not exact_match or diff > 0:
            mism.append((c['id'], str(p), a['posterior_exact'], diff))
        row = dict(id=c['id'], position_id=c['position_id'], family=c['difficulty'], policy=c['condition'],
                   bank=c['bank'], posterior_exact=str(p), posterior=float(p),
                   answers_exact=a['posterior_exact'], answers_float=a['posterior'],
                   exact_match=exact_match, action='accept' if p >= F(1, 2) else 'challenge',
                   answers_action=a.get('action'))
        # auditor's own shortcut variants
        sc = {}
        if c['difficulty'] in ('T4', 'joint', 'nested', 'sensor', 'dual'):
            sc['ignore_history'] = float(solve(c, 'ignore_history'))
        if 'sensor' in c:
            sc['ignore_sensor'] = float(solve(c, 'ignore_sensor'))
        if c['difficulty'] == 'dual':
            sc['ignore_B'] = float(solve(c, 'ignore_B'))
        if c['difficulty'] == 'T2':
            sc['ignore_signal'] = float(solve(c, 'ignore_signal'))
        if c['difficulty'] in ('T1', 'T2'):
            sc['ignore_bid'] = float(solve(c, 'ignore_bid'))
        row['aud_shortcuts'] = sc
        row['answers_shortcuts'] = a.get('shortcuts')
        out.append(row)
    json.dump(out, open(sys.argv[2], 'w'), indent=1)
    print('cases', len(out), 'exact string matches', sum(r['exact_match'] for r in out),
          'max |float diff|', worst)
    print('mismatches', mism)
    print('action mismatches', [r['id'] for r in out if r['action'] != r['answers_action']])


if __name__ == '__main__':
    main()
