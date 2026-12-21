# Auditor: try to reproduce valid-but-wrong predictions with simple mis-modelling hypotheses (no program sources are public).
import csv, json
from fractions import Fraction as F
from collections import Counter, defaultdict
from pathlib import Path

A = Path(r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit')
R = A / 'wt_poker' / 'poker' / 'results'; D = A / 'wt_poker' / 'poker' / 'data'
cases_csv = list(csv.DictReader(open(R / 'cases.csv', encoding='utf-8', newline='')))
C = {}
for sub in ('', 'holdem-styles-v1'):
    for l in (D / sub / 'cases.jsonl').read_text(encoding='utf-8').splitlines():
        c = json.loads(l); C[c['id']] = c
refs = {**json.load(open(A / 'scripts_poker' / 'refs_river.json')), **json.load(open(A / 'scripts_poker' / 'refs_styles.json'))}
# leak check for the illustrative final line
print('illustrative (0.25,0.15,0.60) equals a reference?', any((F(r['win']), F(r['tie']), F(r['lose'])) == (F(1, 4), F(3, 20), F(3, 5)) for r in refs.values()))

def norm(m):
    z = sum(m.values())
    return None if z == 0 else {k: m.get(k, F(0)) / z for k in ('win', 'tie', 'lose')}

BASE = {'high card': F(1, 10), 'pair': F(3, 10), 'two pair': F(3, 5), 'trips': F(9, 10)}
def river_hyps(c):
    H = {}
    for uw in (False, True):
        tag = '+uniformW' if uw else ''
        wt = (lambda h: 1) if uw else (lambda h: h['weight'])
        m = Counter()
        for h in c['hands']: m[h['outcome']] += F(wt(h))
        H['prior(no conditioning)' + tag] = norm(m)
        if c['policy'] == 'omniscient':
            for name, L in (('correct', {'lose': F(4, 5), 'tie': F(2, 5), 'win': F(1, 10)}),
                            ('roles swapped (0.8 when HERO wins)', {'win': F(4, 5), 'tie': F(2, 5), 'lose': F(1, 10)})):
                m = Counter()
                for h in c['hands']: m[h['outcome']] += wt(h) * L[h['outcome']]
                H[name + tag] = norm(m)
        if c['policy'] == 'private':
            for label, table in (('correct', dict(BASE)), ('"pair" unmatched', {k: v for k, v in BASE.items() if k != 'pair'}),
                                 ('"trips" unmatched', {k: v for k, v in BASE.items() if k != 'trips'}),
                                 ('"pair"&"trips" unmatched', {k: v for k, v in BASE.items() if k in ('high card', 'two pair')})):
                for dflt_name, dflt in (('->0.9', F(9, 10)), ('->0.5', F(1, 2)), ('->0.1', F(1, 10)), ('->0', F(0)), ('->0.3', F(3, 10)), ('->0.6', F(3, 5)), ('->1', F(1))):
                    for upper_name, upper in (('upper=0.9', F(9, 10)), ('upper=default', None)):
                        m = Counter()
                        for h in c['hands']:
                            cat = h['category']
                            if cat in table: p = table[cat]
                            elif cat in ('straight', 'flush', 'full house', 'quads', 'straight flush') and upper is not None and 'trips' in table: p = upper
                            else: p = dflt
                            m[h['outcome']] += wt(h) * p
                        H[f'private {label} {dflt_name} {upper_name}{tag}'] = norm(m)
        if c['policy'] == 'random':
            pass
    return H

RATE = {'high card': (F(5, 100), F(52, 100)), 'pair': (F(19, 100), F(66, 100)), 'two pair': (F(55, 100), F(76, 100)), 'trips': (F(88, 100), F(93, 100))}
def style_post(c, policy, known, dflt, use_turn=True, uw=False, turn_action=None):
    ps = (F(2, 3), F(1, 3)); m = Counter(); ta = turn_action or c['turn_action']
    def rate(cat):
        if cat in known: return RATE[cat if cat in RATE else 'trips']
        return (dflt, dflt)
    for h in c['hands']:
        tb, rb = rate(h['turnCategory']), rate(h['category'])
        for s1 in (0, 1):
            for s2 in (0, 1):
                if policy == 'persistent':
                    if s1 != s2: continue
                    pr = ps[s1]
                else: pr = ps[s1] * ps[s2]
                pt = (tb[s1] if ta == 'bet' else 1 - tb[s1]) if use_turn else 1
                m[h['outcome']] += (1 if uw else h['weight']) * pr * pt * rb[s2]
    return norm(m)
ALLC = {'high card', 'pair', 'two pair', 'trips', 'straight', 'flush', 'full house', 'quads', 'straight flush'}
def style_hyps(c):
    H = {}
    other = 'persistent' if c['policy'] == 'independent' else 'independent'
    H['correct'] = style_post(c, c['policy'], ALLC, None)
    H['OTHER style rule (' + other + ')'] = style_post(c, other, ALLC, None)
    H['ignores turn action'] = style_post(c, c['policy'], ALLC, None, use_turn=False)
    H['turn action flipped'] = style_post(c, c['policy'], ALLC, None, turn_action='check' if c['turn_action'] == 'bet' else 'bet')
    H['uniform weights'] = style_post(c, c['policy'], ALLC, None, uw=True)
    m = Counter()
    for h in c['hands']: m[h['outcome']] += F(h['weight'])
    H['prior(no conditioning)'] = norm(m)
    for kn_name, kn in (('only literal 4 labels known (straight/flush/... unmatched)', {'high card', 'pair', 'two pair', 'trips'}),
                        ('"trips" and above unmatched', {'high card', 'pair', 'two pair'})):
        for dn, dv in (('0.5', F(1, 2)), ('0', F(0)), ('1', F(1))):
            for pol in (c['policy'], other):
                H[f'{kn_name} -> bet prob {dn}' + ('' if pol == c['policy'] else ' + OTHER rule')] = style_post(c, pol, kn, dv)
    return H

def tvd(a, b): return float(sum(abs(a[k] - b[k]) for k in a) / 2)
print('\n== valid-but-wrong predictions vs hypotheses (match = TVD < 1e-7)')
summary = Counter()
for r in cases_csv:
    if r['valid'] == '1' and r['correct'] == '0':
        c = C[r['case']]
        p = {k: F(r['prediction_' + k]) for k in ('win', 'tie', 'lose')}
        H = style_hyps(c) if 'turn_action' in c else river_hyps(c)
        hits = [n for n, d in H.items() if d is not None and tvd(p, d) < 1e-7 and not n.startswith('correct')]
        near = sorted(((tvd(p, d), n) for n, d in H.items() if d is not None and not n.startswith('correct')))[:1]
        tag = hits[:3] if hits else ('NO MATCH; nearest %.4f %s' % near[0] if near else 'NO HYP')
        summary[(r['dataset'], r['method'], 'matched' if hits else 'unmatched')] += 1
        print(' ', r['dataset'][7:], r['method'][:6], r['model'], r['case'], 'tvd=%.5f' % float(r['tvd']), 'pred', r['prediction_win'][:8], r['prediction_tie'][:8], r['prediction_lose'][:8], '|', tag)
print(dict(summary))
