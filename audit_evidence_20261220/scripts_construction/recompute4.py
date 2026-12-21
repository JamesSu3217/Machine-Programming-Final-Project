# Independent recomputation of S61 (bnlearn alarm sub-network) from the PROBLEM TEXT only:
# parse the Markdown tables in the description, brute-force the joint in exact fractions.
import json, re, itertools
from fractions import Fraction as F
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
P = {p['id']: p for p in json.load(open(R + r'\build_problems\problem_set\problems.json', encoding='utf-8'))}
T = json.load(open(R + r'\build_problems\problem_set\truth.json', encoding='utf-8'))
def solve(pid, evidence, qvar, qval):
    d = P[pid]['description']
    blocks = re.split(r'\nProbabilities for (\w+) \(', d)[1:]
    cpt, values, parents = {}, {}, {}
    for var, body in zip(blocks[0::2], blocks[1::2]):
        rows = [[c.strip() for c in l.strip().strip('|').split('|')] for l in body.splitlines() if l.strip().startswith('|')]
        header, data = rows[0], rows[2:]
        pcols = [h for h in header if ' = ' not in h]
        vals = [h.split(' = ')[1] for h in header if ' = ' in h]
        assert all(h.split(' = ')[0] == var for h in header if ' = ' in h)
        parents[var], values[var] = pcols, vals
        cpt[var] = {}
        for r in data:
            key = tuple(r[:len(pcols)]); probs = [F(x) for x in r[len(pcols):]]
            assert sum(probs) == 1, (var, key, probs)
            cpt[var][key] = dict(zip(vals, probs))
    order = list(cpt)   # tables are listed parents-first in the text
    for v in order: assert all(p in order[:order.index(v)] for p in parents[v]), v
    for v in order:   # every parent combination has a row
        n = 1
        for p in parents[v]: n *= len(values[p])
        assert len(cpt[v]) == n, (v, len(cpt[v]), n)
    free = [v for v in order if v not in evidence]
    num = den = F(0)
    for combo in itertools.product(*[values[v] for v in free]):
        a = dict(zip(free, combo)); a.update(evidence)
        w = F(1)
        for v in order:
            w *= cpt[v][tuple(a[p] for p in parents[v])][a[v]]
            if w == 0: break
        den += w
        if a[qvar] == qval: num += w
    return num/den, len(order)
ans, nv = solve('S61', {'PRESS': 'ZERO', 'MINVOL': 'NORMAL', 'EXPCO2': 'HIGH'}, 'DISCONNECT', 'TRUE')
print('S61 vars', nv, 'mine', float(ans), 'truth', T['S61']['answer'], 'absdiff %.2e' % abs(float(ans)-T['S61']['answer']), 'MATCH' if abs(float(ans)-T['S61']['answer'])<1e-9 else 'DIFF')
