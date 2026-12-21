import json, collections, os, re, difflib
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
M = json.load(open(R + r'\pilot\models.json', encoding='utf-8'))
print('models.json top keys', list(M.keys())[:30])
def walk(o, path=''):
    if isinstance(o, dict):
        if 'model' in o and isinstance(o['model'], str):
            print('  ', path, '| model:', o.get('model'), '| keys:', [k for k in o if k not in ('model',)][:12], '| key_env:', o.get('api_key_env') or o.get('key_env'), '| base:', (o.get('base_url') or o.get('base_url_env') or '')[:60])
        for k, v in o.items(): walk(v, path + '/' + k)
walk(M)
txt = open(R + r'\pilot\models.json', encoding='utf-8').read()
print('secret-like strings in models.json:', re.findall(r'sk-[A-Za-z0-9_\-]{10,}|AIza[0-9A-Za-z_\-]{20,}|[A-Za-z0-9]{32,}', txt)[:3])
PP = json.load(open(R + r'\pilot\problems\problems.json', encoding='utf-8')); PT = json.load(open(R + r'\pilot\problems\truth.json', encoding='utf-8'))
HP = json.load(open(R + r'\schemeB-pilot\hard\problems.json', encoding='utf-8')); HT = json.load(open(R + r'\schemeB-pilot\hard\truth.json', encoding='utf-8'))
print('pilot problems', len(PP), [p['id'] for p in PP]); print('hard problems', len(HP), [p['id'] for p in HP])
B = {p['id']: p for p in json.load(open(R + r'\build_problems\problem_set\problems.json', encoding='utf-8'))}
BT = json.load(open(R + r'\build_problems\problem_set\truth.json', encoding='utf-8'))
pil = {p['id']: p for p in PP + HP}; pt = dict(PT); pt.update(HT)
def ans(t): return t.get('answer') if isinstance(t, dict) else t
for s, pid in [('S11','P04'), ('S47','P01'), ('S51','P10'), ('S36','H09'), ('S57','H04')]:
    a = pil[pid]; print('=====', s, '<-', pid, '| pilot title:', a.get('title'), '| pilot answer:', ans(pt[pid]) if pid in pt else None, '| bench answers:', round(BT[s]['answer'],5), round(BT[s+'-2']['answer'],5))
    print('   pilot desc:', a['description'][:420].replace('\n',' '))
    print('   bench desc:', B[s]['description'][:300].replace('\n',' '))
    r = difflib.SequenceMatcher(None, a['description'], B[s]['description'], autojunk=False).ratio(); print('   text similarity ratio (pilot vs bench inst1): %.2f' % r)
    na = set(re.findall(r'\d+\.?\d*', a['description'])); nb = set(re.findall(r'\d+\.?\d*', B[s]['description'])); print('   numbers pilot:', sorted(na)[:20], '| bench:', sorted(nb)[:20])
# max similarity of any pilot/hard problem text to any bench main problem
best = []
for pid, a in pil.items():
    m = max(((difflib.SequenceMatcher(None, a['description'], b['description'], autojunk=False).quick_ratio(), bid) for bid, b in B.items() if b['variant']=='main'))
    best.append((round(m[0],2), pid, m[1]))
print('max quick_ratio pilot->bench:', sorted(best, reverse=True)[:8])
# answers equal?
banswers = {round(BT[i]['answer'],6) for i in B if B[i]['variant']=='main'}
print('pilot answers that coincide with a bench answer (6 dp):', [(pid, ans(t)) for pid, t in pt.items() if isinstance(ans(t), (int,float)) and round(ans(t),6) in banswers])
