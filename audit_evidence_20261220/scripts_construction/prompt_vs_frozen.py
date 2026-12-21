import json, os, glob, collections, sys
sys.stdout.reconfigure(encoding='utf-8')
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
Pf = {p['id']: p for p in json.load(open(R + r'\build_problems\problem_set_frozen_1204\problems.json', encoding='utf-8'))}
d = R + r'\schemeB-pilot\results\e1'
C = collections.Counter(); bad = []; temps = collections.Counter(); regr = collections.Counter()
for mode in ['direct','repair']:
    for setting in sorted(os.listdir(os.path.join(d, mode))):
        for f in glob.glob(os.path.join(d, mode, setting, '*.json')):
            j = json.load(open(f, encoding='utf-8'))
            p = Pf[j['problem']]
            ok = p['description'] in j['prompt']
            if mode == 'direct': ok = ok and ('Question: ' + p['question']) in j['prompt']
            else: ok = ok and (p['return_spec'] in j['prompt'])
            C[(mode, ok)] += 1
            if not ok: bad.append(f[-40:])
            temps[(setting, str(j.get('temperature')))] += 1
            if 'regraded_1205' in j: regr[setting] += 1
print('prompt contains frozen description (+question / +return_spec):', dict(C)); print('bad', bad[:5])
print('temperature field by setting:', sorted(temps.items()))
print('regraded_1205 files by setting:', dict(regr), 'total', sum(regr.values()))
