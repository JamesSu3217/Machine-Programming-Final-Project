"""Offline dataset/prompt checks using a COPY of the project's pure functions (no WebPPL, no network).
Usage: python -I dataset_checks.py <pkg_tip dir> <pkg_ea22 dir> <oracle_indep.json>
"""
import importlib
import json
import re
import sys
from collections import Counter, defaultdict

TIP, OLD, ORACLE = sys.argv[1:4]
oracle = {r['id']: r for r in json.load(open(ORACLE))}


def load(pkg):
    for k in [k for k in sys.modules if k == 'ldice' or k.startswith('ldice.')]:
        del sys.modules[k]
    sys.path.insert(0, pkg)
    try:
        mods = {n: importlib.import_module('ldice.' + n) for n in
                ('prompts', 'oracle', 'final24', 'extension48', 'advanced', 'joint', 'challenge', 'textbook.experiment', 'textbook.protocol')}
    finally:
        sys.path.remove(pkg)
    return mods


tip = load(TIP)
cases = [json.loads(l) for l in open(TIP + '/dataset/cases.jsonl', encoding='utf-8')]
answers = [json.loads(l) for l in open(TIP + '/dataset/answers.jsonl', encoding='utf-8')]

# 1. regenerate cases from the generators
gen = list(tip['final24'].generate()) + list(tip['extension48'].generate())
print('generated', len(gen), 'equal to dataset/cases.jsonl:', gen == cases)
if gen != cases:
    print('  differing ids', [a['id'] for a, b in zip(gen, cases) if a != b][:10])

# 2. project oracle vs answers.jsonl and vs auditor oracle
bad = []
for c, a in zip(cases, answers):
    g = tip['oracle'].exact(c)
    if g['posterior_exact'] != a['posterior_exact'] or g['posterior_exact'] != oracle[c['id']]['posterior_exact']:
        bad.append(c['id'])
    for k, v in g.items():
        if k in a and a[k] != v:
            bad.append((c['id'], k))
print('project oracle vs answers/auditor mismatches', bad)

# 3. questions.md / answers.md regenerate
q = ['# Liar’s Dice · 72 questions', '', 'Treat each question independently. Give one probability between zero and one.', '']
key = ['# Answer key', '', '| No. | Case | Target | Decision |', '|---|---|---:|---|']
for i, (c, k) in enumerate(zip(cases, answers), 1):
    q.extend([f'## Question {i:02}', '', tip['prompts'].scenario(c).strip().replace('\n', '\n\n'), ''])
    key.append(f"| {i:02} | {c['id']} | {k['posterior']:.9f} | {k['action']} |")
qfile = open(TIP + '/dataset/questions.md', encoding='utf-8', newline='').read()
afile = open(TIP + '/dataset/answers.md', encoding='utf-8', newline='').read()
print('questions.md regenerated identical:', qfile.replace('\r\n', '\n') == '\n'.join(q))
print('answers.md regenerated identical:', afile.replace('\r\n', '\n') == '\n'.join(key) + '\n')

# 4. prompts: same information in both methods; leakage
pf = tip['textbook.experiment'].prompt_for
leak = []
info = []
lens = Counter()
for c, a in zip(cases, answers):
    scen = tip['prompts'].scenario(c).strip()
    desc, question = scen.rsplit('\n', 1)
    sd, pd = pf(c, 'direct')
    sw, pw = pf(c, 'repair')
    if desc not in pd or desc not in pw:
        info.append(c['id'])
    if question not in pd:
        info.append((c['id'], 'question missing in direct'))
    if question in pw:
        lens['question_line_in_webppl'] += 1
    for name, p in (('direct', pd), ('webppl', pw)):
        if c['id'] in p or a['posterior_exact'] in p:
            leak.append((c['id'], name, 'id/exact'))
        for dec in (f"{a['posterior']:.4f}", f"{a['posterior']:.3f}"):
            if dec in p:
                leak.append((c['id'], name, dec))
print('prompt info problems', info)
print('prompt leakage hits', leak)
print('webppl prompts containing the final question line:', lens['question_line_in_webppl'], 'of 72')
c0 = cases[2]
print('--- DIRECT system:', pf(c0, 'direct')[0])
print(pf(c0, 'direct')[1])
print('--- WEBPPL system:', pf(c0, 'repair')[0])
print(pf(c0, 'repair')[1])
print('--- return_spec claim word by family:', Counter((c['difficulty'], 'final' if 'final claim' in pf(c, 'repair')[1].split('Requirements:')[1] else 'fixed') for c in cases))
print('--- last line (question) variants:', Counter(tip['prompts'].scenario(c).strip().rsplit('\n', 1)[1] for c in cases))

# 5. old (ea22a2a) code + old data produce the same prompts?
old = load(OLD)
old_cases = [json.loads(l) for l in open(OLD + '/data/final24/cases.jsonl', encoding='utf-8')] + \
            [json.loads(l) for l in open(OLD + '/data/extension48/cases.jsonl', encoding='utf-8')]
old_answers = [json.loads(l) for l in open(OLD + '/data/final24/answers.jsonl', encoding='utf-8')] + \
              [json.loads(l) for l in open(OLD + '/data/extension48/answers.jsonl', encoding='utf-8')]
print('old cases', len(old_cases), 'identical JSON to tip dataset/cases.jsonl:', old_cases == cases)
print('old answers', len(old_answers), 'identical JSON to tip dataset/answers.jsonl:', old_answers == answers)
if old_answers != answers:
    d = [(a['id'], sorted(set(a) ^ set(b)), [k for k in a if k in b and a[k] != b[k]]) for a, b in zip(old_answers, answers) if a != b]
    print('  answer diffs', len(d), d[:5])
opf = old['textbook.experiment'].prompt_for
diff = [(c['id'], m) for c in cases for m in ('direct', 'repair') if opf(c, m) != pf(c, m)]
print('prompt_for(old code) != prompt_for(tip code):', diff)
import inspect
print('old prompt_for signature', inspect.signature(opf))
print('old protocol constants equal:', all(getattr(old['textbook.protocol'], k) == getattr(tip['textbook.protocol'], k) for k in ('DIRECT_TEMPLATE', 'FEEDBACK_TEMPLATE', 'DIRECT_SYSTEM', 'RUN_ERRORS', 'TRY_AGAIN')),
      'tolerance same at samples:', all(old['textbook.protocol'].tolerance(x) == tip['textbook.protocol'].tolerance(x) for x in (0.01, 0.02, 0.025, 0.5, 0.9)))
print('MAX_TRIES old/tip', old['textbook.experiment'].MAX_TRIES, tip['textbook.experiment'].MAX_TRIES)

# 6. family / position / design checks using AUDITOR oracle
fam = Counter(c['difficulty'] for c in cases)
print('family counts', dict(fam))
pos = defaultdict(list)
for c in cases:
    pos[c['position_id']].append(c['id'])
print('positions', len(pos), 'size distribution', Counter(len(v) for v in pos.values()))
print('positions spanning >1 family', {p: sorted({oracle[i]['family'] for i in v}) for p, v in pos.items() if len({oracle[i]['family'] for i in v}) > 1})
print('policy counts', Counter(c['condition'] for c in cases))
print('hidden dice counts', Counter(c['hidden_dice'] for c in cases), 'own dice len', Counter(len(c['own_dice']) for c in cases))
tol = lambda p: max(0.0005, 0.02 * abs(p))
for f in ('nested', 'sensor', 'dual', 'joint', 'T1', 'T2', 'T3', 'T4'):
    ps = [oracle[c['id']]['posterior'] for c in cases if c['difficulty'] == f]
    print(f, 'n', len(ps), '>=0.5:', sum(p >= .5 for p in ps), '<0.5:', sum(p < .5 for p in ps), 'min', round(min(ps), 4), 'max', round(max(ps), 4))
print('all 72: accept', sum(oracle[c['id']]['posterior'] >= .5 for c in cases))
for f in ('nested', 'sensor', 'dual'):
    ids = [c['id'] for c in cases if c['difficulty'] == f]
    gaps = []
    onediff = []
    for a, b in zip(ids[::2], ids[1::2]):
        assert oracle[a]['position_id'] == oracle[b]['position_id']
        gaps.append(abs(oracle[a]['posterior'] - oracle[b]['posterior']))
        la = tip['prompts'].scenario(next(c for c in cases if c['id'] == a)).splitlines()
        lb = tip['prompts'].scenario(next(c for c in cases if c['id'] == b)).splitlines()
        onediff.append(len(la) == len(lb) and sum(x != y for x, y in zip(la, lb)) == 1)
    print(f, 'pairs', len(gaps), 'min |shift|', round(min(gaps), 4), 'all pairs differ in exactly one line:', all(onediff))
    worst = None
    for i in ids:
        p = oracle[i]['posterior']
        for name, v in oracle[i]['aud_shortcuts'].items():
            ratio = abs(v - p) / tol(p)
            if worst is None or ratio < worst[0]:
                worst = (round(ratio, 2), i, name, round(v, 5), round(p, 5))
        for name, v in (oracle[i]['answers_shortcuts'] or {}).items():
            ratio = abs(v - p) / tol(p)
            if ratio < worst[0]:
                worst = (round(ratio, 2), i, 'answers:' + name, round(v, 5), round(p, 5))
    print('   smallest shortcut miss / tolerance (must be >2):', worst)
# auditor shortcuts vs stored shortcuts where comparable
cmpbad = []
for c in cases:
    o = oracle[c['id']]
    st = o['answers_shortcuts'] or {}
    for name in ('ignore_history', 'ignore_sensor'):
        if name in st and name in o['aud_shortcuts'] and abs(st[name] - o['aud_shortcuts'][name]) > 1e-12:
            cmpbad.append((c['id'], name, st[name], o['aud_shortcuts'][name]))
    if 'ignore_B' in st and abs(st['ignore_B'] - o['aud_shortcuts']['ignore_B']) > 1e-12:
        cmpbad.append((c['id'], 'ignore_B', st['ignore_B'], o['aud_shortcuts']['ignore_B']))
print('auditor shortcut values vs answers.jsonl shortcuts: mismatches', cmpbad[:6], len(cmpbad))
# T2: ignoring the report must fail
t2 = [(c['id'], round(abs(oracle[c['id']]['aud_shortcuts']['ignore_signal'] - oracle[c['id']]['posterior']) / tol(oracle[c['id']]['posterior']), 2)) for c in cases if c['difficulty'] == 'T2']
print('T2 ignore-signal miss/tolerance min', min(t2, key=lambda x: x[1]))
# duplicate targets among questions
dups = defaultdict(list)
for c in cases:
    dups[oracle[c['id']]['posterior_exact']].append(c['id'])
print('identical targets shared by >1 question', {k: v for k, v in dups.items() if len(v) > 1})
