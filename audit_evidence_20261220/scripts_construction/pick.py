import json, collections, hashlib
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
P = json.load(open(R + r'\build_problems\problem_set\problems.json', encoding='utf-8'))
T = json.load(open(R + r'\build_problems\problem_set\truth.json', encoding='utf-8'))
cells = collections.defaultdict(list)
for p in P:
    if p['variant']=='main': cells[(p['tier'], p['category'].split(':')[0])].append(p)
h = lambda i: hashlib.sha256(('audit-20261220:'+i).encode()).hexdigest()
for k in sorted(cells):
    ps = sorted(cells[k], key=lambda p: h(p['id']))
    print(k, len(ps), [(p['id'], p['title'][:40], len(p['description']), p['writer'], round(T[p['id']]['answer'],6)) for p in ps[:3]])
