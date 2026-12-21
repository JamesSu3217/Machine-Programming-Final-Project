import json, sys, csv, collections, os, glob, re
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
BP = R + r'\build_problems'
calls = [json.loads(l) for l in open(BP + r'\logs\calls.jsonl', encoding='utf-8') if l.strip()]
C = collections.Counter
print('calls by date', sorted(C(c['time'][:10] for c in calls).items()))
print('status', C(c['status'] for c in calls), 'ok', sum(1 for c in calls if c['status']=='ok'))
print('total cost', round(sum(c.get('cost_usd',0) for c in calls),2))
print('steps', C(c['step'] for c in calls))
print('config by step', sorted(C((c['step'], c['config']) for c in calls).items()))
d4 = [c for c in calls if c['time'].startswith('2026-12-04')]
print('12/04 calls: n', len(d4), 'first', d4[0]['time'], 'last', d4[-1]['time'], 'seeds', sorted(set(c['seed'] for c in d4)))
print('12/04 cost', round(sum(c.get('cost_usd',0) for c in d4),2))
for sd in ['S11','S60-2','S60']:
    xs = [c for c in calls if c['seed']==sd]
    print(sd, [(c['time'], c['tag'], c['status']) for c in xs])
# models used in construction
print('models', C(c['model'] for c in calls))
# e1 timestamps
d = R + r'\schemeB-pilot\results\e1'
mn = {}; mx = {}
n = 0
tsre = re.compile(r'"called_at": "([^"]+)"')
for mode in ['direct','repair']:
    for setting in sorted(os.listdir(os.path.join(d, mode))):
        ts = []
        for f in glob.glob(os.path.join(d, mode, setting, '*.json')):
            txt = open(f, encoding='utf-8').read()
            ts += tsre.findall(txt); n += 1
        print(mode, setting, 'files', len(glob.glob(os.path.join(d, mode, setting, '*.json'))), 'min', min(ts), 'max', max(ts))
print('files', n)
print(open(R + r'\schemeB-pilot\concurrency.json', encoding='utf-8').read()[:3000])
