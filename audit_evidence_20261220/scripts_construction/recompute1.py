# Independent recomputation from the PROBLEM TEXT only (no fact list / reference program read). Exact fractions.
import json
from fractions import Fraction as F
from math import comb
from functools import lru_cache
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
T = json.load(open(R + r'\build_problems\problem_set\truth.json', encoding='utf-8'))
def report(i, mine):
    t = T[i]['answer']; m = float(mine)
    print('%-6s mine=%s (%.10f)  truth=%.10f  absdiff=%.2e  %s' % (i, mine if len(str(mine))<40 else '<frac>', m, t, abs(m-t), 'MATCH' if abs(m-t) < 1e-9 else 'DIFF'))
# S11
fair, hw = F(55,100), F(95,100)
ppass = {(1,1): F(85,100), (1,0): F(30,100), (0,1): F(75,100), (0,0): F(25,100)}
num = den = 0
for f in (0,1):
    for h in (0,1):
        w = (fair if f else 1-fair) * (hw if h else 1-hw) * (1-ppass[(f,h)])
        den += w; num += w*h
report('S11', num/den)
# S07-2
p = F(7,10)
report('S07-2', sum(comb(3+k,k) * p**4 * (1-p)**k for k in range(4)))
# S58: fortune 3, target 22, p=0.45, bold-ish strategy, at most 8 bets
pw = F(45,100)
@lru_cache(None)
def out(i, bets):
    if i >= 22: return F(1)
    if i <= 0: return F(0)
    if bets == 8: return F(0)
    b = min(i, 11-i) if i < 11 else min(i, 22-i)
    return pw*out(i+b, bets+1) + (1-pw)*out(i-b, bets+1)
report('S58', out(3,0))
# S16-2: 36 cards, 4 aces, Paolo gets 9; names ace of hearts (uniform among his aces)
def hyp(k): return F(comb(4,k)*comb(32,9-k), comb(36,9))
w = {k: hyp(k) * F(k,4) * F(1,k) for k in range(1,5)}   # P(k aces) * P(AH among them) * P(names AH)
report('S16-2', sum(w[k] for k in (2,3,4)) / sum(w.values()))
