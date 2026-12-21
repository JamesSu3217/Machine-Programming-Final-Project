# Independent recomputation from the PROBLEM TEXT only. S65 exact fractions; S24 needs exp() -> floats.
import json, math, itertools
from fractions import Fraction as F
from functools import lru_cache
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
T = json.load(open(R + r'\build_problems\problem_set\truth.json', encoding='utf-8'))
def report(i, mine, tol=1e-9):
    t = T[i]['answer']; m = float(mine)
    print('%-6s mine=%.12f  truth=%.12f  absdiff=%.2e  %s' % (i, m, t, abs(m-t), 'MATCH' if abs(m-t) < tol else 'DIFF'))
# ---- S65
prior = {'whale': F(2,10), 'person': F(8,10)}
tab = {'whale': [F(x,100) for x in (25,5,10,5,35,5,10,5)], 'person': [F(x,100) for x in (5,5,5,5,40,10,20,10)]}
feats = list(itertools.product([True, False], repeat=3))   # (large, graceful, majestic) in the order listed in the text
pf = {c: dict(zip(feats, tab[c])) for c in tab}
goal_p = [F(15,100), F(40,100), F(45,100)]
def L0(u, g, val):   # literal listener: prob that goal feature g has value val for category u
    return sum(p for f, p in pf[u].items() if f[g] == val)
def S(u, f, g):
    w = {uu: L0(uu, g, f[g])**4 for uu in ('whale','person')}
    return w[u] / sum(w.values())
num = den = 0
for c in prior:
    for f in feats:
        for g in range(3):
            w = prior[c] * pf[c][f] * goal_p[g] * S('whale', f, g)
            den += w
            if f[0]: num += w
print('S65 exact:', num/den); report('S65', num/den)
# ---- S24
LINES = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
def winner(b):
    for a,c,d in LINES:
        if b[a] != '.' and b[a]==b[c]==b[d]: return b[a]
    return None
@lru_cache(None)
def value(b, player):
    """expected final score for O (X's score is the negative) when `player` is to move, both soft-max with exp(EU)"""
    w = winner(b)
    if w: return 1.0 if w == 'O' else -1.0
    if '.' not in b: return 0.0
    moves = [i for i in range(9) if b[i]=='.']
    other = 'X' if player=='O' else 'O'
    vals = [value(b[:i]+player+b[i+1:], other) for i in moves]
    own = vals if player=='O' else [-v for v in vals]
    ws = [math.exp(u) for u in own]; z = sum(ws)
    return sum(w/z*v for w, v in zip(ws, vals))
b0 = list('.........'); b0[0] = 'O'; b0[5] = 'X'; b0 = ''.join(b0)
moves = [i for i in range(9) if b0[i]=='.']
vals = [value(b0[:i]+'O'+b0[i+1:], 'X') for i in moves]
ws = [math.exp(v) for v in vals]; z = sum(ws)
pm = {i: w/z for i, w in zip(moves, ws)}
report('S24', pm[6])   # bottom-left = row 2, col 0 -> index 6
