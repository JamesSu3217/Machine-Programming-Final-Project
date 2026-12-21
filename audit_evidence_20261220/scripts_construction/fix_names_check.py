import json, re, sys
sys.stdout.reconfigure(encoding='utf-8')
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
P = {p['id']: p for p in json.load(open(R + r'\build_problems\problem_set\problems.json', encoding='utf-8'))}
Pf = {p['id']: p for p in json.load(open(R + r'\build_problems\problem_set_frozen_1204\problems.json', encoding='utf-8'))}
ids = 'S05 S20 S20-2 S28-2 S34-2 S36 S36-2 S45-2 S57 S57-2 S68 S71 S71-2 S73 S73-2 S75-2'.split()
for i in ids:
    p = P[i]; ref = p['reference']
    m = re.search(r'var NAMES = (\{.*?\});', ref)
    names = list(json.loads(m.group(1)).values()) if m else []
    qn = re.findall(r'"([^"]+)"', p['query']); qo = re.findall(r'"([^"]+)"', Pf[i]['query'])
    keyn = re.findall(r'v\.(\w+)', p['query'])
    inq = [n for n in qn if n.lower() in p['question'].lower()]
    missing = [n for n in names if n not in p['description']]
    spec_has = [n for n in (qn + keyn) if n.lower() in p['return_spec'].lower() or n.lower() in p['description'].lower()]
    print(i, '| new query literals', qn, 'keys', keyn, '| in question:', inq, '| in return_spec/description:', spec_has, '| NAMES missing from description:', missing)
    print('     Q:', p['question'][:150]); print('     RS:', p['return_spec'][:200])
