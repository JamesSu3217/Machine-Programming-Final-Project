import json, collections, os, glob, re
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
BP = R + r'\build_problems'; C = collections.Counter
P = {p['id']: p for p in json.load(open(BP + r'\problem_set\problems.json', encoding='utf-8'))}
V = {os.path.basename(f)[:-3]: open(f, encoding='utf-8').read() for f in glob.glob(BP + r'\verify\*.py')}
A = {os.path.basename(f)[:-5]: json.load(open(f, encoding='utf-8')) for f in glob.glob(BP + r'\answers\*.json')}
fp_doc = sorted(k for k, v in V.items() if re.search(r'floating point|floating-point|in floats?\b', v, re.I))
fp_op = sorted(k for k, v in V.items() if re.search(r'math\.(exp|log|sqrt|erf|pow)\(', v))
print('declare floating point in text:', len(fp_doc)); print('use math.exp/log/sqrt/erf:', len(fp_op))
both = sorted(set(fp_doc)|set(fp_op))
mainids = {i for i,p in P.items() if p['variant']=='main'}
print('union', len(both), '| main:', len([k for k in both if k in mainids]), '| by tier:', C(P[k]['tier'] for k in both if k in mainids), '| by cat:', C(P[k]['category'].split(':')[0] for k in both if k in mainids))
print(both)
print('op but not declared:', sorted(set(fp_op)-set(fp_doc)), ' declared but no op:', sorted(set(fp_doc)-set(fp_op)))
# python_dist denominators: float-derived fractions have power-of-two denominators
p2 = []
for k, a in A.items():
    dens = [int(v.split('/')[1]) for v in a['python_dist'].values() if '/' in v]
    if dens and all((d & (d-1)) == 0 for d in dens): p2.append(k)
print('python_dist with ALL denominators a power of two (i.e. floats converted to Fraction):', len(p2), '| main:', len([k for k in p2 if k in mainids]))
print('p2 minus fp-union:', sorted(set(p2)-set(both)), ' fp-union minus p2:', sorted(set(both)-set(p2)))
# S57-2 approx note
print([l for l in V['S57-2'].splitlines() if 'approx' in l.lower() or '1e-40' in l or 'limit' in l.lower()])
f = json.load(open(BP + r'\facts\S57-2.json', encoding='utf-8'))
print('S57-2 facts keys', list(f.keys()))
print([ (k, str(v)[:300]) for k, v in f.items() if 'note' in k.lower()])
