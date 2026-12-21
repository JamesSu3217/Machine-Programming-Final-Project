import json, collections, os, glob, re
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
BP = R + r'\build_problems'; C = collections.Counter
P = {p['id']: p for p in json.load(open(BP + r'\problem_set\problems.json', encoding='utf-8'))}
Pf = {p['id']: p for p in json.load(open(BP + r'\problem_set_frozen_1204\problems.json', encoding='utf-8'))}
T = json.load(open(BP + r'\problem_set\truth.json', encoding='utf-8'))
d = R + r'\schemeB-pilot\results\e1'
ids = C()
for mode in ['direct','repair']:
    for setting in os.listdir(os.path.join(d, mode)):
        for f in os.listdir(os.path.join(d, mode, setting)):
            ids[f.split('__')[0]] += 1
var = C(P[i]['variant'] if i in P else 'UNKNOWN' for i in ids)
print('distinct problem ids in e1 results:', len(ids), 'by variant:', var)
print('any sweep/e4 ids in results:', [i for i in ids if i in P and P[i]['variant']!='main'][:5])
print('result dirs under schemeB-pilot/results:', os.listdir(R + r'\schemeB-pilot\results'))
# E4 answers
E = {os.path.basename(f)[:-5]: json.load(open(f, encoding='utf-8')) for f in glob.glob(BP + r'\e4\answers\*.json')}
print('e4 answers', len(E), 'keys', list(next(iter(E.values())).keys()))
e = E['S11']; print({k: (str(v)[:200]) for k, v in e.items()})
print('e4 status', C(str(e.get('status')) for e in E.values()), 'times', min(e.get('time','') for e in E.values()), max(e.get('time','') for e in E.values()))
e4 = [p for p in P.values() if p['variant'].startswith('e4')]
print('e4 problems', len(e4), 'in frozen identical:', all(P[p['id']]==Pf[p['id']] for p in e4), '| sweep identical in frozen:', all(P[i]==Pf[i] for i,p in P.items() if p['variant']=='sweep'))
print('e4 truth sample', {i: T[i] for i in ['S11-e4o','S11-e4n','S04-e4o']})
rows = []
for s in sorted(set(p['seed'] for p in e4)):
    o, n, m = T[s+'-e4o']['answer'], T[s+'-e4n']['answer'], T[s]['answer']
    rows.append((s, round(o,5), round(n,5), round(m,5), 'n==main' if abs(n-m)<1e-9 else 'n!=main', round(abs(o-n)/max(abs(o),1e-12),3)))
print('n==main count', sum(1 for r in rows if r[4]=='n==main'), 'min rel gap o vs n', min(r[5] for r in rows))
print([r for r in rows if r[4]!='n==main' or r[5]<0.1])
# e4 descriptions contain code?
print('e4o with code-ish text:', sum(1 for p in e4 if p['variant']=='e4_original' and ('var ' in p['description'] or 'Infer' in p['description'])), 'of 22')
sw = json.load(open(BP + r'\sweeps.json', encoding='utf-8')); print('sweeps.json ids', sum(len(v) for k, v in sw.items() if k!='_comment'))
