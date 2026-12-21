import csv
from collections import Counter, defaultdict
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_poker\poker\results'
cases = list(csv.DictReader(open(R + r'\cases.csv', encoding='utf-8', newline='')))
W = 'Original WebPPL'
t = defaultdict(lambda: [0, 0, 0, 0])
for r in cases:
    k = (r['dataset'], r['policy'])
    if r['method'] == 'Direct': t[k][0] += 1; t[k][1] += int(r['correct'])
    else: t[k][2] += int(r['first']); t[k][3] += int(r['correct'])
print('policy: pairs, Direct, Web first, Web final'); [print(' ', k, v) for k, v in sorted(t.items())]
# DeepSeek-off failure composition
for ds in ('holdem-v1', 'holdem-styles-v1'):
    for m in ('deepseek', 'glm', 'gpt', 'deepseek-think'):
        c = Counter(r['final_status'] for r in cases if r['dataset'] == ds and r['model'] == m and r['method'] == W)
        print(ds, m, dict(c))
# cells at ceiling
ce = defaultdict(lambda: [0, 0, 0])
for r in cases:
    k = (r['dataset'], r['model']); ce[k][2 if r['method'] == W else 1] += int(r['correct']); ce[k][0] += r['method'] == 'Direct'
print('cells (n, direct, web):'); [print(' ', k, v) for k, v in sorted(ce.items())]
print('direct cells at 100%:', {ds: sum(v[1] == v[0] for k, v in ce.items() if k[0] == ds) for ds in ('holdem-v1', 'holdem-styles-v1')})
print('web cells at 100%:', {ds: sum(v[2] == v[0] for k, v in ce.items() if k[0] == ds) for ds in ('holdem-v1', 'holdem-styles-v1')})
# breakdown.csv row count & range_size
b = list(csv.DictReader(open(R + r'\breakdown.csv', encoding='utf-8', newline='')))
print('breakdown rows', len(b), Counter(x['breakdown'] for x in b))
rs = defaultdict(lambda: [0, 0, 0])
for r in cases:
    if r['dataset'] == 'holdem-v1': rs[r['range_size']][0 if r['method'] == 'Direct' else 1] += int(r['correct']); rs[r['range_size']][2] += r['method'] == 'Direct'
print('river by range size (direct, web, n):', dict(rs))
