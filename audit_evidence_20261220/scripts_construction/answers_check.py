import json, csv, collections, os, glob, re, hashlib
from fractions import Fraction
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
BP = R + r'\build_problems'; C = collections.Counter
A = {os.path.basename(f)[:-5]: json.load(open(f, encoding='utf-8')) for f in sorted(glob.glob(BP + r'\answers\*.json'))}
P = {p['id']: p for p in json.load(open(BP + r'\problem_set\problems.json', encoding='utf-8'))}
Pf = {p['id']: p for p in json.load(open(BP + r'\problem_set_frozen_1204\problems.json', encoding='utf-8'))}
T = json.load(open(BP + r'\problem_set\truth.json', encoding='utf-8'))
Tf = json.load(open(BP + r'\problem_set_frozen_1204\truth.json', encoding='utf-8'))
ids165 = [i for i, p in P.items() if p['variant'] in ('main','sweep')]
print('answers n', len(A), 'covers 165:', set(A)==set(ids165))
print('status', C(a['status'] for a in A.values()))
print('keys', sorted(C(k for a in A.values() for k in a).items()))
print('time range', min(a['time'] for a in A.values()), max(a['time'] for a in A.values()))
print('answers by date', sorted(C(a['time'][:10] for a in A.values()).items()))
tvs = sorted((a['tv_webppl_python'], i) for i, a in A.items())
print('recorded tv max', tvs[-3:], 'n tv==0', sum(1 for t,_ in tvs if t==0))
# independent recomputation of TV from the two stored distributions
worst = []; keymis = []; fracfail = []; approx = []
for i, a in A.items():
    w = a['dist']; py = {}
    for k, v in a['python_dist'].items():
        try: py[k] = Fraction(v)
        except Exception: fracfail.append((i, v[:40])); py[k] = None
    if any(v is None for v in py.values()): continue
    if set(w) != set(py): keymis.append((i, len(set(w)-set(py)), len(set(py)-set(w))))
    keys = set(w)|set(py)
    tv = 0.5*sum(abs(float(py.get(k,0)) - w.get(k,0.0)) for k in keys)
    worst.append((tv, i))
    if abs(sum(py.values()) - 1) != 0: approx.append((i, float(sum(py.values())-1)))
    if any(len(str(v)) > 2000 for v in a['python_dist'].values()): pass
worst.sort()
print('my TV: max', worst[-5:], 'n computed', len(worst))
print('key-set mismatches (webppl vs python):', keymis[:10], len(keymis))
print('fraction parse failures:', fracfail[:5], len(fracfail))
print('python dist not summing exactly to 1:', approx[:10], len(approx))
# does python_dist look like exact fractions (strings with '/')?
print('python_dist value forms:', C(('/' in v) for a in A.values() for v in a['python_dist'].values()))
# answers vs frozen truth (pre-rename): answer & dist equality
bad = []
for i in ids165:
    a = A[i]; t = Tf[i]
    if abs(a['answer'] - t['answer']) > 1e-12 or a['dist'] != t['dist']:
        bad.append((i, a['answer'], t['answer'], a['dist']==t['dist']))
print('answers/*.json vs frozen truth.json mismatches:', bad)
bad2 = [(i, A[i]['answer'], T[i]['answer']) for i in ids165 if abs(A[i]['answer']-T[i]['answer'])>1e-12]
print('answers vs current truth answer mismatches:', bad2)
# tier/hand in answers vs problems
print('tier mismatches', [(i, A[i]['tier'], P[i]['tier']) for i in ids165 if A[i]['tier']!=P[i]['tier']], 'hc mismatches', [(i) for i in ids165 if A[i]['hand_computation']!=P[i]['metrics']['hand_computation']])
print('feature_warnings', [(i, a['feature_warnings']) for i, a in A.items() if a['feature_warnings']])
# PARAMS in problems.json reference vs answers values
pm = []
for i in ids165:
    m = re.match(r'var PARAMS = (\{.*?\});\n', P[i]['reference'], re.S)
    try:
        pr = json.loads(m.group(1))
        if pr != A[i]['values']: pm.append(i)
    except Exception as e: pm.append((i, 'parse', str(e)[:40]))
print('PARAMS vs answers.values mismatches:', pm)
# verify files
V = {os.path.basename(f)[:-3]: open(f, encoding='utf-8').read() for f in glob.glob(BP + r'\verify\*.py')}
print('verify files', len(V), 'use fractions:', sum(1 for v in V.values() if 'Fraction' in v), 'float( in file:', [k for k, v in V.items() if re.search(r'\bfloat\(|math\.exp|math\.log|\*\*\s*0\.\d|getcontext|Decimal', v)])
print('verify imports:', C(m for v in V.values() for m in re.findall(r'^(?:from|import)\s+([\w\.]+)', v, re.M)))
same = [s for s in sorted(V) if s.endswith('-2') and V[s]==V[s[:-2]]]
print('second-instance verify identical to first:', len(same), 'of', sum(1 for s in V if s.endswith('-2')))
print('verify files with subprocess/webppl/reference refs:', [k for k, v in V.items() if re.search(r'subprocess|webppl|\.wppl|reference', v, re.I)])
# bnlearn verify
for k in ['S41','S60','S57-2']:
    print('-----', k); print(V[k][:900])
