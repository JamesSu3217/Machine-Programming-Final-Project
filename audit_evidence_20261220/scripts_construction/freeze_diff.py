import json, sys, csv, collections, hashlib, os, glob, difflib, re
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
BP = R + r'\build_problems'
cur = BP + r'\problem_set'; fro = BP + r'\problem_set_frozen_1204'
def sha(path):
    return hashlib.sha256(open(path,'rb').read()).hexdigest()
def sha_refs(d):
    h = hashlib.sha256()
    fs = sorted(os.listdir(d + r'\reference'))
    for f in fs: h.update(open(os.path.join(d, 'reference', f),'rb').read())
    return h.hexdigest(), len(fs)
for name, d in [('current', cur), ('frozen_1204', fro)]:
    print(name, 'problems.json', sha(d + r'\problems.json'))
    print(name, 'truth.json   ', sha(d + r'\truth.json'))
    print(name, 'reference/*  ', sha_refs(d))
print('--- frozen FROZEN.txt:'); print(open(fro + r'\FROZEN.txt', encoding='utf-8').read())
# CRLF check
print('CRLF in current problems.json:', b'\r\n' in open(cur + r'\problems.json','rb').read())
Pc = {p['id']: p for p in json.load(open(cur + r'\problems.json', encoding='utf-8'))}
Pf = {p['id']: p for p in json.load(open(fro + r'\problems.json', encoding='utf-8'))}
Tc = json.load(open(cur + r'\truth.json', encoding='utf-8')); Tf = json.load(open(fro + r'\truth.json', encoding='utf-8'))
print('ids equal', set(Pc)==set(Pf), len(Pc), 'truth ids equal', set(Tc)==set(Tf))
chg = collections.defaultdict(list)
for i in Pc:
    for k in set(Pc[i])|set(Pf[i]):
        if Pc[i].get(k) != Pf[i].get(k): chg[i].append(k)
print('problems changed:', len(chg))
for i in sorted(chg): print('  ', i, sorted(chg[i]))
fieldset = collections.Counter(k for v in chg.values() for k in v)
print('fields changed overall:', fieldset)
# truth diffs
tch = {}
for i in Tc:
    a, b = Tc[i], Tf[i]
    if a != b:
        d = {}
        d['answer_same'] = (a['answer'] == b['answer'])
        d['answer'] = (b['answer'], a['answer'])
        da, db = a.get('dist'), b.get('dist')
        d['n_keys'] = (len(db), len(da)) if da is not None and db is not None else None
        d['sorted_probs_equal'] = sorted(da.values()) == sorted(db.values()) if da and db else None
        d['max_abs_sorted_diff'] = max(abs(x-y) for x,y in zip(sorted(da.values()), sorted(db.values()))) if da and db and len(da)==len(db) else None
        d['other_fields'] = [k for k in set(a)|set(b) if k not in ('dist','answer') and a.get(k)!=b.get(k)]
        tch[i] = d
print('truth changed:', len(tch))
for i in sorted(tch): print('  ', i, tch[i])
print('same set of 16?', sorted(tch)==sorted(chg))
claimed = 'S05 S20 S20-2 S28-2 S34-2 S36 S36-2 S45-2 S57 S57-2 S68 S71 S71-2 S73 S73-2 S75-2'.split()
print('matches claimed list:', sorted(chg)==sorted(claimed), ' tier/cat of the 16:', collections.Counter((Pc[i]['tier'], Pc[i]['category'].split(':')[0]) for i in chg))
print('trials on the 16:', sum({'T1':1,'T2':1,'T3':3,'T4':3}[Pc[i]['tier']] for i in chg))
# reference dir diffs
rc = set(os.listdir(cur + r'\reference')); rf = set(os.listdir(fro + r'\reference'))
print('ref file sets equal', rc==rf, len(rc))
rch = []
for f in sorted(rc):
    a = open(os.path.join(cur,'reference',f), encoding='utf-8').read(); b = open(os.path.join(fro,'reference',f), encoding='utf-8').read()
    if a != b: rch.append(f)
print('reference files changed:', len(rch), rch)
# show line-level diffs for reference programs & query for each changed problem; check numeric tokens unchanged
numre = re.compile(r'(?<![A-Za-z_])\d+\.?\d*(?:e-?\d+)?')
for i in sorted(chg):
    a = Pf[i]['reference']; b = Pc[i]['reference']
    dl = [l for l in difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm='', n=0) if not l.startswith(('---','+++','@@'))]
    na = collections.Counter(numre.findall(a)); nb = collections.Counter(numre.findall(b))
    print('=====', i, 'ref lines changed:', len(dl), '| numeric tokens identical:', na==nb, '| PARAMS line identical:', a.splitlines()[0]==b.splitlines()[0])
    if na != nb: print('    numeric diff:', (na-nb), (nb-na))
    for l in dl[:14]: print('     ', l[:230])
    if len(dl) > 14: print('      ... (%d more)' % (len(dl)-14))
    print('   query old:', Pf[i]['query']); print('   query new:', Pc[i]['query'])
    # file vs embedded
    fa = open(os.path.join(cur,'reference',i+'.wppl'), encoding='utf-8').read()
    print('   reference file == embedded reference (current):', fa.strip()==b.strip())
