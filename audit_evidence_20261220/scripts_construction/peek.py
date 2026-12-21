import json, sys, csv, collections
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
P = json.load(open(R + r'\build_problems\problem_set\problems.json', encoding='utf-8'))
T = json.load(open(R + r'\build_problems\problem_set\truth.json', encoding='utf-8'))
print(type(P), len(P), type(T), len(T))
if isinstance(P, dict):
    print(list(P.keys())[:5])
    items = P.get('problems', P)
else:
    items = P
p0 = items[0] if isinstance(items, list) else list(items.values())[0]
for k, v in p0.items():
    s = json.dumps(v, ensure_ascii=False)
    print('  ', k, ':', s[:300])
if isinstance(T, dict):
    k0 = list(T.keys())[0]
    print('truth key0', k0, json.dumps(T[k0], ensure_ascii=False)[:600])
# an e4 one
for p in items:
    if p.get('variant','').startswith('e4'):
        print('--- e4 example')
        for k, v in p.items():
            print('  ', k, ':', json.dumps(v, ensure_ascii=False)[:200])
        break
print(open(R + r'\build_problems\assignments.csv', encoding='utf-8').read()[:1500])
print(open(R + r'\bench\seeds\seeds.csv', encoding='utf-8').read()[:1500])
