# Independent recomputation from the PROBLEM TEXT only. S52 exact fractions (equal costs cancel); S18-2 floats (exp/ln).
import json, math
from fractions import Fraction as F
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
T = json.load(open(R + r'\build_problems\problem_set\truth.json', encoding='utf-8'))
def report(i, mine, tol=1e-9):
    t = T[i]['answer']; m = float(mine)
    print('%-6s mine=%.12f  truth=%.12f  absdiff=%.2e  %s' % (i, m, t, abs(m-t), 'MATCH' if abs(m-t) < tol else 'DIFF'))
# ---- S52
N = [0,1,2]; pj = F(8,10)
prior = {0: (1-pj)**2, 1: 2*pj*(1-pj), 2: pj**2}
def true(u, scope, n):
    if u == 'null': return True
    return n == 0 if scope == 'surface' else n < 2
qud = {'howmany': lambda n: n, 'all': lambda n: n == 2, 'none': lambda n: n == 0}
def L0(u, scope, q, ans):
    ok = [n for n in N if true(u, scope, n)]
    return F(sum(1 for n in ok if qud[q](n) == ans), len(ok))
def S1(u, n, scope, q):
    w = {uu: L0(uu, scope, q, qud[q](n))**4 for uu in ('null','every-not')}   # exp(4(ln P - c)) with equal c
    return w[u] / sum(w.values())
ps = {'surface': F(65,100), 'inverse': F(35,100)}; pq = {'howmany': F(25,100), 'all': F(45,100), 'none': F(30,100)}
def L1(u):
    w = {n: prior[n] * sum(ps[s]*pq[q]*S1(u, n, s, q) for s in ps for q in pq) for n in N}
    z = sum(w.values()); return {n: v/z for n, v in w.items()}
w = {u: L1(u)[1] for u in ('null','every-not')}
ans = w['every-not']/sum(w.values()); print('S52 exact:', ans); report('S52', ans)
# ---- S18-2
S = [0,1,2,3]
words = ['terrible','bad','good','amazing']
theta = {('was','terrible'): [.9,.45,.4,.2], ('was','bad'): [.85,.8,.3,.25], ('was','good'): [.4,.45,.7,.9], ('was','amazing'): [.1,.1,.45,.8],
         ('not','terrible'): [.25,.55,.7,.95], ('not','bad'): [.25,.45,.8,.9], ('not','good'): [.6,.55,.05,.25], ('not','amazing'): [.95,.65,.6,.45]}
U = list(theta); cost = {u: (0.25 if u[0]=='not' else 0.0) for u in U}
L0 = {u: [x/sum(theta[u]) for x in theta[u]] for u in U}
E0 = {u: sum(s*L0[u][s] for s in S) for u in U}
phis = [k/10 for k in range(9)]
def S1(s, phi):
    w = {u: math.exp(2*(phi*math.log(L0[u][s]) + (1-phi)*E0[u] - cost[u])) for u in U}
    z = sum(w.values()); return {u: v/z for u, v in w.items()}
s1 = {(s, k): S1(s, phis[k]) for s in S for k in range(9)}
def P1(u):
    w = {(s,k): s1[(s,k)][u] for s in S for k in range(9)}; z = sum(w.values())
    return {sk: v/z for sk, v in w.items()}
w2 = {}
for u in U:
    p1 = P1(u)
    ps0 = sum(v for (s,k), v in p1.items() if s == 0)
    pphi = sum(v for (s,k), v in p1.items() if k == 1)
    es = sum(s*v for (s,k), v in p1.items())
    w2[u] = math.exp(2*(0.25*math.log(ps0) + 0.2*es + 0.55*math.log(pphi) - cost[u]))
z = sum(w2.values())
report('S18-2', sum(v for u, v in w2.items() if u[0]=='not')/z)
