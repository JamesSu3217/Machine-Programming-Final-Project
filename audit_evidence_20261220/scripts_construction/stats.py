import json, sys, csv, collections, hashlib, os, glob
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
BP = R + r'\build_problems'
P = json.load(open(BP + r'\problem_set\problems.json', encoding='utf-8'))
T = json.load(open(BP + r'\problem_set\truth.json', encoding='utf-8'))
C = collections.Counter
print('variants', C(p['variant'] for p in P))
main = [p for p in P if p['variant']=='main']
print('main n', len(main), 'seeds', len(set(p['seed'] for p in main)))
cat = lambda p: p['category'].split(':')[0]
print('category', C(cat(p) for p in main))
print('tier', C(p['tier'] for p in main))
ct = C((p['tier'], cat(p)) for p in main)
for t in ['T1','T2','T3','T4']:
    print(t, {c: ct[(t,c)] for c in ['compute','nested','process']})
samples = {'T1':1,'T2':1,'T3':3,'T4':3}
print('trials', sum(samples[p['tier']] for p in main))
print('trials by tier', {t: sum(samples[p['tier']] for p in main if p['tier']==t) for t in samples})
print('trials by cat', {c: sum(samples[p['tier']] for p in main if cat(p)==c) for c in ['compute','nested','process']})
print('track (problems)', C(p['track'] for p in main))
seedtrack = {p['seed']: p['track'] for p in main}
print('track (seeds)', C(seedtrack.values()))
# instance per seed
print('instances per seed', C(C(p['seed'] for p in main).values()))
# tier pairs for hard seeds
pairs = collections.defaultdict(dict)
for p in main: pairs[p['seed']][p['instance']] = p
pp = C()
for s, d in pairs.items():
    if d[1]['track'] != 'basic':
        pp[tuple(sorted([d[1]['tier'], d[2]['tier']]))] += 1
    else:
        pp[('basic',)+tuple(sorted([d[1]['tier'], d[2]['tier']]))] += 1
print('tier pairs', dict(pp))
# hard tier consistency with hand_computation >= 300
bad = []
for p in main:
    hc = p['metrics']['hand_computation']
    if p['track'] != 'basic':
        exp = 'T4' if hc >= 300 else 'T3'
        if exp != p['tier']: bad.append((p['id'], hc, p['tier']))
    else:
        f = p['metrics']['features']
        exp = 'T2' if any(f.values()) else 'T1'
        if exp != p['tier']: bad.append((p['id'], f, p['tier']))
print('tier rule violations', bad)
print('basic with hc>=300', sorted([(p['id'], p['metrics']['hand_computation'], p['tier']) for p in main if p['track']=='basic' and p['metrics']['hand_computation']>=300]))
# near-threshold
print('hard hc in [250,350]:', sorted([(p['metrics']['hand_computation'], p['id'], p['tier']) for p in main if p['track']!='basic' and 250<=p['metrics']['hand_computation']<=350]))
import statistics
hh=[p['metrics']['hand_computation'] for p in main if p['track']!='basic']
print('hard hc: n at exactly 300..310:', sum(1 for x in hh if 300<=x<=312), ' n in 280..299:', sum(1 for x in hh if 280<=x<300))
# source
seeds = list(csv.DictReader(open(R + r'\bench\seeds\seeds.csv', encoding='utf-8')))
print('seeds.csv rows', len(seeds), C(s['source'] for s in seeds), C(s['category'] for s in seeds), C(s['track'] for s in seeds), 'e4', C(s['e4'] for s in seeds), 'batch1', C(s['batch1'] for s in seeds))
print('source x cat', sorted(C((s['source'], s['category']) for s in seeds).items()))
print('pilot seeds', [(s['seed_id'], s['cand_id']) for s in seeds if s['cand_id'].startswith('pilot')])
# key answers: probability or not
nonprob = [(p['id'], round(T[p['id']]['answer'],4)) for p in main if not (0 <= T[p['id']]['answer'] <= 1)]
print('main key answers outside [0,1]:', len(nonprob), nonprob)
# questions that mention 'expected'
exp_q = [p['id'] for p in main if 'expect' in p['question'].lower() or 'average' in p['question'].lower() or 'mean' in p['question'].lower()]
print('main questions with expect/average/mean:', len(exp_q), exp_q)
small = sorted([(round(T[p['id']]['answer'],6), p['id']) for p in main if T[p['id']]['answer'] < 0.025])
print('main answers < 0.025 (abs floor 0.0005 binding):', small)
# writers / checkers
print('writer main', C(p['writer'] for p in main))
print('writer all165', C(p['writer'] for p in P if p['variant'] in ('main','sweep')))
ck = C(); same = []
for p in P:
    if p['variant'] in ('main','sweep'):
        for c in p['checkers']: ck[c]+=1
        if p['writer'] in p['checkers'] or len(set(p['checkers']))!=2: same.append(p['id'])
print('checker counts 165', ck, 'writer in checkers:', same)
print('check_result', C(json.dumps(p['check_result'], sort_keys=True) for p in P if p['variant'] in ('main','sweep')))
# writer for instance 1 vs 2
print('same writer both instances:', [s for s,d in pairs.items() if d[1]['writer']==d[2]['writer']])
# trials per writer
print('trials per writer', {w: sum(samples[p['tier']] for p in main if p['writer']==w) for w in sorted(set(p['writer'] for p in main))})
# assignments csv vs problems.json
A = list(csv.DictReader(open(BP + r'\assignments.csv', encoding='utf-8')))
print('assignments rows', len(A), C(a['variant'] for a in A))
byid = {p['id']: p for p in P}
mm = [a['instance'] for a in A if a['instance'] not in byid or byid[a['instance']]['writer']!=a['writer'] or sorted(byid[a['instance']]['checkers'])!=sorted([a['checker_1'],a['checker_2']])]
print('assignment mismatches vs problems.json', mm)
print('target_tier vs tier (hard):')
tt = C()
for a in A:
    if a['variant']=='main' and a['target_tier']:
        tt[(a['target_tier'], byid[a['instance']]['tier'], 'inst'+str(byid[a['instance']]['instance']))]+=1
print(dict(tt))
print('status', C(p['status'] for p in P))
print('sweep', [(p['id'], p['tier'], p['metrics']['hand_computation'], round(T[p['id']]['answer'],4), p['writer']) for p in P if p['variant']=='sweep'])
print('e4', C(p['variant'] for p in P if p['variant'].startswith('e4')), 'e4 seeds', len(set(p['seed'] for p in P if p['variant'].startswith('e4'))), 'modes', C(json.dumps(p.get('modes')) for p in P))
print('S56-2', byid['S56-2']['metrics'], T['S56-2']['answer'])
