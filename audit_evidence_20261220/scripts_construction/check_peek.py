import json, csv, collections, os, glob, re
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
BP = R + r'\build_problems'; C = collections.Counter
P = {p['id']: p for p in json.load(open(BP + r'\problem_set\problems.json', encoding='utf-8'))}
ids165 = [i for i, p in P.items() if p['variant'] in ('main','sweep')]
print('check dirs', len(os.listdir(BP + r'\check')), 'cover 165', set(os.listdir(BP + r'\check'))==set(ids165))
print('S01 files', os.listdir(BP + r'\check\S01')); print('S08-2 files', os.listdir(BP + r'\check\S08-2'))
names = C(re.sub(r'S\d+(-\d)?', 'Sxx', f) for d in os.listdir(BP + r'\check') for f in os.listdir(os.path.join(BP, 'check', d)))
print(names)
j = json.load(open(BP + r'\check\S08-2\story_result.json', encoding='utf-8')); print('story_result', json.dumps(j, ensure_ascii=False)[:1200])
j = json.load(open(BP + r'\check\S08-2\factcheck_result.json', encoding='utf-8')) if os.path.exists(BP + r'\check\S08-2\factcheck_result.json') else None; print('factcheck_result', json.dumps(j, ensure_ascii=False)[:800])
f0 = [f for f in os.listdir(BP + r'\check\S08-2') if f.startswith('check_r1')][0]
j = json.load(open(os.path.join(BP, 'check', 'S08-2', f0), encoding='utf-8')); print(f0, list(j.keys())); print({k: str(v)[:300] for k, v in j.items() if k not in ('prompt','system','user','messages')})
