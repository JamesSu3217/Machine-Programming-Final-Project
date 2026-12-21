# Independent re-derivation of Hold'em references. Auditor-written; does not import project code.
import json, sys
from fractions import Fraction as F
from itertools import combinations
from collections import Counter
from pathlib import Path

D = Path(r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_poker\poker\data')
OUT = Path(r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\scripts_poker')

def rows(p):
    return [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]

RV = {r: i for i, r in enumerate('23456789TJQKA', start=2)}
CAT = ['high card', 'pair', 'two pair', 'trips', 'straight', 'flush', 'full house', 'quads', 'straight flush']

def eval5(cards):
    """Auditor's own 5-card evaluator -> (category index, tiebreak tuple)."""
    vals = sorted((RV[c[0]] for c in cards), reverse=True)
    suits = [c[1] for c in cards]
    cnt = Counter(vals)
    # order by (multiplicity, rank) descending
    order = sorted(cnt.items(), key=lambda kv: (kv[1], kv[0]), reverse=True)
    shape = tuple(n for _, n in order)
    ranks = tuple(r for r, _ in order)
    is_flush = len(set(suits)) == 1
    uniq = sorted(set(vals), reverse=True)
    top = 0
    if len(uniq) == 5:
        if uniq[0] - uniq[4] == 4:
            top = uniq[0]
        elif uniq == [14, 5, 4, 3, 2]:
            top = 5
    if is_flush and top: return (8, (top,))
    if shape == (4, 1): return (7, ranks)
    if shape == (3, 2): return (6, ranks)
    if is_flush: return (5, tuple(vals))
    if top: return (4, (top,))
    if shape == (3, 1, 1): return (3, ranks)
    if shape == (2, 2, 1): return (2, ranks)
    if shape == (2, 1, 1, 1): return (1, ranks)
    return (0, tuple(vals))

def best(cards):
    return max(eval5(c) for c in combinations(cards, 5))

# self-tests of the auditor evaluator
assert best(['As','Ks','Qs','Js','Ts','2c','3d'])[0] == 8
assert best(['As','2d','3h','4c','5s','9d','Td']) == (4, (5,))
assert best(['As','Ad','Ah','Ks','Kd','Kh','2s']) == (6, (14, 13))
assert best(['2s','2d','3h','3c','4s','4d','Ah']) == (2, (4, 3, 14))
assert best(['2s','7s','9s','Js','Ks','Kd','Kh'])[0] == 5
assert best(['9c','9d','9h','9s','2c','Ad','Kd']) == (7, (9, 14))

DECK = {r + s for r in '23456789TJQKA' for s in 'cdhs'}
problems = []

def check_position(p, styles=False):
    hero, board = p['hero'], p['board']
    known = hero + board
    if len(set(known)) != 7 or not set(known) <= DECK: problems.append((p['position_id'], 'illegal known cards'))
    seen = set()
    hv = best(hero + board)
    n = 0
    for h in p['hands']:
        cs = h['cards']
        if len(set(cs)) != 2 or set(cs) & set(known) or not set(cs) <= DECK or frozenset(cs) in seen:
            problems.append((p['position_id'], cs, 'illegal/duplicate candidate'))
        seen.add(frozenset(cs))
        ov = best(cs + board)
        out = 'win' if hv > ov else 'lose' if hv < ov else 'tie'
        if out != h['outcome']: problems.append((p['position_id'], cs, 'outcome', h['outcome'], out))
        if CAT[ov[0]] != h['category']: problems.append((p['position_id'], cs, 'category', h['category'], CAT[ov[0]]))
        if styles:
            tv = best(cs + board[:4])
            if CAT[tv[0]] != h['turnCategory']: problems.append((p['position_id'], cs, 'turnCategory', h['turnCategory'], CAT[tv[0]]))
        n += 1
    return n

def ev(c, d):
    return (c['pot'] + c['bet']) * d['win'] + F(c['pot'], 2) * d['tie'] - c['bet'] * d['lose']

def river_ref(c):
    m = Counter()
    for h in c['hands']:
        if c['policy'] == 'random': L = F(1, 2)
        elif c['policy'] == 'omniscient':
            # opponent wins <=> hero loses
            L = {'lose': F(4, 5), 'tie': F(2, 5), 'win': F(1, 10)}[h['outcome']]
        elif c['policy'] == 'private':
            L = {'high card': F(1, 10), 'pair': F(3, 10), 'two pair': F(3, 5)}.get(h['category'], F(9, 10))
        else: raise ValueError
        m[h['outcome']] += h['weight'] * L
    z = sum(m.values())
    return {k: m[k] / z for k in ('win', 'tie', 'lose')}

RATE = {'high card': (F(5,100), F(52,100)), 'pair': (F(19,100), F(66,100)), 'two pair': (F(55,100), F(76,100))}
def rate(cat): return RATE.get(cat, (F(88,100), F(93,100)))

def style_ref(c):
    """Explicit enumeration over (hand, turn style, river style) -- deliberately not the closed form used by the project."""
    ps = (F(2, 3), F(1, 3))
    m = Counter()
    for h in c['hands']:
        tb = rate(h['turnCategory']); rb = rate(h['category'])
        for s1 in (0, 1):
            for s2 in (0, 1):
                if c['policy'] == 'persistent':
                    if s2 != s1: continue
                    pr = ps[s1]
                elif c['policy'] == 'independent':
                    pr = ps[s1] * ps[s2]
                else: raise ValueError
                pt = tb[s1] if c['turn_action'] == 'bet' else 1 - tb[s1]
                m[h['outcome']] += h['weight'] * pr * pt * rb[s2]
    z = sum(m.values())
    return {k: m[k] / z for k in ('win', 'tie', 'lose')}

report = {}
for name, sub, styles in (('river', D, False), ('styles', D / 'holdem-styles-v1', True)):
    pos = rows(sub / 'positions.jsonl'); cases = rows(sub / 'cases.jsonl'); ans = rows(sub / 'answers.jsonl')
    nh = sum(check_position(p, styles) for p in pos)
    posd = {p['position_id']: p for p in pos}
    a = {x['id']: x for x in ans}
    mism = []; refs = {}
    for c in cases:
        p = posd[c['position_id']]
        for k in ('hero', 'board', 'hands', 'pot', 'bet', 'source_row'):
            if c[k] != p[k]: problems.append((c['id'], 'case differs from position', k))
        d = style_ref(c) if styles else river_ref(c)
        e = ev(c, d)
        opt = ['call'] if e > 0 else ['fold'] if e < 0 else ['call', 'fold']
        g = a[c['id']]
        ok = all(F(g['posterior'][k]) == d[k] for k in d) and F(g['call_ev']) == e and g['optimal'] == opt
        if not ok: mism.append(c['id'])
        refs[c['id']] = dict(win=str(d['win']), tie=str(d['tie']), lose=str(d['lose']), call_ev=str(e), optimal=opt,
                             pot=c['pot'], bet=c['bet'], position=c['position_id'], policy=c['policy'],
                             turn_action=c.get('turn_action'), n_hands=len(c['hands']))
    report[name] = dict(positions=len(pos), cases=len(cases), answers=len(ans), hands_checked=nh, answer_mismatch=mism)
    ev_ids = [c for c in cases if c['position_id'] not in ('P01', 'S00')]
    print(name, 'positions', len(pos), 'cases', len(cases), 'answers', len(ans), 'candidate hands checked', nh)
    print('  eval cases', len(ev_ids), 'eval boards', len({c['position_id'] for c in ev_ids}))
    print('  policies', Counter(c['policy'] for c in ev_ids))
    print('  range sizes (per board)', Counter(len(p['hands']) for p in pos if p['position_id'] not in ('P01','S00')))
    print('  bets', Counter(p['bet'] for p in pos if p['position_id'] not in ('P01','S00')), 'pots', {p['pot'] for p in pos})
    print('  weights uniform boards', sum(len({h['weight'] for h in p['hands']}) == 1 for p in pos if p['position_id'] not in ('P01','S00')))
    print('  source rows', [(p['position_id'], p['source_row']) for p in pos])
    print('  boards distinct', len({frozenset(p['board']) for p in pos}))
    print('  answers mismatching auditor oracle:', mism)
    opts = Counter(tuple(refs[c['id']]['optimal']) for c in ev_ids)
    print('  eval optimal actions', opts)
    print('  eval zero-tie questions', sum(refs[c['id']]['tie'] == '0' for c in ev_ids))
    print('  distinct eval posteriors', len({(refs[c['id']]['win'], refs[c['id']]['tie'], refs[c['id']]['lose']) for c in ev_ids}))
    if styles:
        for p in pos:
            ids = [c['id'] for c in cases if c['position_id'] == p['position_id']]
            for i in range(0, len(ids), 2):
                x, y = refs[ids[i]], refs[ids[i+1]]
                tv = sum(abs(F(x[k]) - F(y[k])) for k in ('win','tie','lose')) / 2
                print('   ', ids[i], ids[i+1], 'TVD between variants %.4f' % float(tv), x['optimal'], y['optimal'],
                      'EV %.2f %.2f' % (float(F(x['call_ev'])), float(F(y['call_ev']))))
    else:
        # how many random-policy posteriors equal the prior, P03 private==random, flips vs random
        flips = Counter()
        for p in pos:
            if p['position_id'] == 'P01': continue
            r = refs[p['position_id'] + '-random']
            for pol in ('omniscient', 'private'):
                o = refs[p['position_id'] + '-' + pol]
                if o['optimal'] != r['optimal']: flips[pol] += 1
                if (o['win'], o['tie'], o['lose']) == (r['win'], r['tie'], r['lose']): print('   identical posterior to random:', p['position_id'], pol)
        print('  eval action differs from random policy:', dict(flips))
    json.dump(refs, open(OUT / f'refs_{name}.json', 'w'), indent=1)
print('PROBLEMS:', problems)
