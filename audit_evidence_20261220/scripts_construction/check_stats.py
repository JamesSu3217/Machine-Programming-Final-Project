import json, csv, collections, os, glob, re, statistics
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
BP = R + r'\build_problems'; C = collections.Counter
P = {p['id']: p for p in json.load(open(BP + r'\problem_set\problems.json', encoding='utf-8'))}
ids165 = [i for i, p in P.items() if p['variant'] in ('main','sweep')]
fam_model = {'claude':'claude-sonnet-5-5','gpt':'gpt-6.1-terra','gemini':'gemini-4-hydrogen','deepseek':'deepseek-flash','glm':'glm-5.2','qwen':'qwen3.8-max'}
rounds = C(); status = C(); issues_types = C(); bad = []; fc_rounds = C(); stor_text_mismatch = []; times = []
checker_model_bad = []; writer_model_bad = []; n_items = []; statuses = C()
for i in ids165:
    d = os.path.join(BP, 'check', i)
    sr = json.load(open(os.path.join(d, 'story_result.json'), encoding='utf-8'))
    status[sr['status']] += 1; rounds[sr['rounds']] += 1
    if sr['writer'] != P[i]['writer'] or sorted(sr['checkers']) != sorted(P[i]['checkers']) or sr['writer'] in sr['checkers']: bad.append(i)
    for h in sr['history']:
        for it in h['issues']: issues_types[it.get('type')] += 1
    if sr['final']['problem'].strip() != P[i]['description'].strip(): stor_text_mismatch.append(i)
    last = sr['rounds']
    # checker files in the last round: families and models
    fams = []
    for f in os.listdir(d):
        m = re.match(r'check_r(\d+)_(\w+)_try(\d+)\.json', f)
        if m:
            j = json.load(open(os.path.join(d, f), encoding='utf-8'))
            rec = j['record'] if isinstance(j['record'], dict) else {}
            if int(m.group(1)) == last: fams.append(m.group(2))
            if rec.get('model') != fam_model[m.group(2)] or rec.get('config') != m.group(2)+'-think': checker_model_bad.append((i, f, rec.get('model'), rec.get('config')))
            times.append(rec.get('time'))
            try:
                rep = json.loads(j['reply']); n_items.append(len(rep.get('facts', []))); statuses.update(x.get('status') for x in rep.get('facts', []))
            except Exception: pass
        m2 = re.match(r'story_v(\d+)_try(\d+)\.json', f)
        if m2:
            j = json.load(open(os.path.join(d, f), encoding='utf-8')); rec = j['record']
            if rec.get('model') != fam_model[P[i]['writer']]: writer_model_bad.append((i, f, rec.get('model')))
    if sorted(set(fams)) != sorted(P[i]['checkers']): bad.append((i, 'last-round checkers', fams))
    fr = [f for f in os.listdir(d) if re.match(r'factcheck_round\d+_result\.json', f)]
    fc_rounds[len(fr)] += 1
print('story status', status, 'rounds', rounds, 'factcheck rounds', fc_rounds)
print('writer/checker inconsistencies', bad)
print('checker model/config inconsistencies', checker_model_bad[:5], len(checker_model_bad))
print('writer model inconsistencies', writer_model_bad[:5], len(writer_model_bad))
print('final story text != problems.json description:', stor_text_mismatch)
print('issue types in history (final versions):', issues_types)
print('check replies: items per reply min/median/max', min(n_items), statistics.median(n_items), max(n_items), 'statuses', statuses)
print('check file times range', min(t for t in times if t), max(t for t in times if t))
fr = json.load(open(os.path.join(BP, 'check', 'S25', 'factcheck_round1_result.json'), encoding='utf-8')); print('factcheck_result keys', list(fr.keys()), {k: str(v)[:200] for k, v in fr.items()})
fcw = C()
for i in ids165:
    d = os.path.join(BP, 'check', i)
    j = json.load(open(os.path.join(d, 'factcheck_round1_try1.json'), encoding='utf-8'))
    rec = j['record']; fcw[(rec.get('config') == P[i]['writer']+'-think')] += 1
print('factcheck done by the assigned writer (think config):', fcw)
# check.csv history incl. superseded
ck = list(csv.DictReader(open(BP + r'\logs\check.csv', encoding='utf-8')))
print('check.csv', len(ck), C((r['step'], r['verdict']) for r in ck))
print('story_check verdict by family', sorted(C((r['family'], r['verdict']) for r in ck if r['step']=='story_check').items()))
print('factcheck verdict by family', sorted(C((r['family'], r['verdict']) for r in ck if r['step']=='factcheck').items()))
print('rounds in check.csv', C((r['step'], r['round']) for r in ck))
print('round-3 rows', [(r['time'], r['seed'], r['step'], r['family'], r['verdict'], r['n_issues'], r['note'][:60]) for r in ck if r['round']=='3'])
print('notes', C(r['note'][:50] for r in ck if r['note']))
# latency of story_check calls by config before/after 11/28
calls = [json.loads(l) for l in open(BP + r'\logs\calls.jsonl', encoding='utf-8') if l.strip()]
for per, f in [('<=11/25', lambda t: t < '2026-11-28'), ('>=11/28', lambda t: t >= '2026-11-28')]:
    print(per, {cfg: (round(statistics.median(x),1), len(x)) for cfg in sorted(set(c['config'] for c in calls if c['step']=='story_check')) for x in [[c['latency_s'] for c in calls if c['step']=='story_check' and c['config']==cfg and c['status']=='ok' and f(c['time'])]] if x})
