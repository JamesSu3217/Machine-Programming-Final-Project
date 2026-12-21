import csv, sys
from collections import defaultdict
rows = list(csv.DictReader(open(sys.argv[1], newline='', encoding='utf-8')))
tols = [('tau', None), ('1e-2', 1e-2), ('5e-3', 5e-3), ('1e-3', 1e-3), ('1e-4', 1e-4), ('1e-6', 1e-6)]
agg = defaultdict(lambda: defaultdict(int))
for r in rows:
    if r['prediction'] == '':
        continue
    p, t = float(r['prediction']), float(r['target'])
    e = abs(p - t)
    for name, tol in tols:
        ok = e <= (max(0.0005, 0.02 * t) if tol is None else tol)
        agg[(r['model'], r['setting'], r['method'])][name] += ok
print('correct counts /72 by tolerance')
for k in sorted(agg):
    print(k, {n: agg[k][n] for n, _ in tols})
# pass under tau only thanks to relative part: err in (0.001, tau]
lo = defaultdict(int)
for r in rows:
    if r['prediction'] == '' or r['correct'] != '1':
        continue
    e = abs(float(r['prediction']) - float(r['target']))
    if e > 1e-3:
        lo[(r['model'], r['setting'], r['method'])] += 1
print('correct under tau with abs error > 0.001:', dict(lo))
# near-miss: fails tau but within 2*tau
nm = defaultdict(int)
for r in rows:
    if r['prediction'] == '' or r['correct'] == '1':
        continue
    t = float(r['target']); e = abs(float(r['prediction']) - t)
    if e <= 2 * max(0.0005, 0.02 * t):
        nm[(r['model'], r['setting'], r['method'])] += 1
print('wrong but within 2*tau:', dict(nm))
