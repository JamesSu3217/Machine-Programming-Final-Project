# Auditor deep-dive: semantic probes, failure taxonomy, threshold sensitivity, tokens/latency, exact bootstrap.
import csv, json, random
from fractions import Fraction as F
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np

A = Path(r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit')
R = A / 'wt_poker' / 'poker' / 'results'; S = A / 'scripts_poker'
cases = list(csv.DictReader(open(R / 'cases.csv', encoding='utf-8', newline='')))
attempts = list(csv.DictReader(open(R / 'attempts.csv', encoding='utf-8', newline='')))
refs = {**json.load(open(S / 'refs_river.json')), **json.load(open(S / 'refs_styles.json'))}
W = 'Original WebPPL'

print('== A. semantic probe flags (cases.csv columns reversed / reweighted)')
for ds in ('holdem-v1', 'holdem-styles-v1'):
    w = [r for r in cases if r['dataset'] == ds and r['method'] == W]
    val = [r for r in w if r['valid'] == '1']; cor = [r for r in w if r['correct'] == '1']
    print(ds, 'web trials', len(w), 'valid', len(val), 'correct', len(cor),
          '| probes present on valid:', sum(r['reversed'] != '' and r['reweighted'] != '' for r in val),
          '| probes present on invalid:', sum(r['reversed'] != '' or r['reweighted'] != '' for r in w if r['valid'] == '0'))
    print('   correct & both pass:', sum(r['reversed'] == '1' and r['reweighted'] == '1' for r in cor),
          '| correct: reversed pass', sum(r['reversed'] == '1' for r in cor), 'reweighted pass', sum(r['reweighted'] == '1' for r in cor))
    for r in cor:
        if not (r['reversed'] == '1' and r['reweighted'] == '1'):
            print('   EXCEPTION', r['model'], r['case'], 'reversed', r['reversed'], 'reweighted', r['reweighted'], 'repairs', r['repairs'])
    wr = [r for r in val if r['correct'] == '0']
    print('   valid-but-wrong programs:', len(wr), 'probe pattern', Counter((r['reversed'], r['reweighted']) for r in wr))
# which boards have uniform weights (a uniform-weight program can only be 'correct' there)
pos = {}
for sub in ('', 'holdem-styles-v1'):
    for l in (A / 'wt_poker' / 'poker' / 'data' / sub / 'positions.jsonl').read_text(encoding='utf-8').splitlines():
        p = json.loads(l); pos[p['position_id']] = p
print('   uniform-weight boards:', [k for k, p in pos.items() if len({h['weight'] for h in p['hands']}) == 1])

print('\n== B. failure taxonomy by cell (final status)')
tab = defaultdict(Counter)
for r in cases:
    tab[(r['dataset'], r['method'], r['model'])][r['final_status']] += 1
for k in sorted(tab): print('  ', k, dict(tab[k]))
print('  first-attempt raw_status (WebPPL):', Counter((a['dataset'], a['raw_status'], a['status']) for a in attempts if a['method'] == W and a['attempt'] == '1'))
print('  all attempts raw_status x status:', Counter((a['method'], a['raw_status'], a['status']) for a in attempts))
print('  attempts count per web trial:', Counter((r['dataset'], r['repairs'], r['final_status']) for r in cases if r['method'] == W))
print('  Direct invalid trials:', [(r['dataset'], r['model'], r['case'], r['output'], r['total']) for r in cases if r['method'] == 'Direct' and r['valid'] == '0'])
print('  stop reasons:', Counter((a['model'].split('-')[0], a['stop']) for a in attempts))
# output tokens vs cap
cap = {'Off': 16000, 'On': 64000}
print('  attempts with output >= 95% of cap:', [(a['model'], a['case'], a['method'], a['output']) for a in attempts if int(a['output']) >= 0.95 * cap[a['setting']]])
print('  max output by setting:', {s: max(int(a['output']) for a in attempts if a['setting'] == s) for s in cap})

print('\n== C. TVD-threshold sensitivity (final answers; invalid = miss)')
def tv(r):
    ref = refs[r['case']]
    return sum(abs(F(r['prediction_' + k]) - F(ref[k])) for k in ('win', 'tie', 'lose')) / 2
for r in cases: r['_tv'] = tv(r) if r['valid'] == '1' else None
ths = [F(1, 10**6), F(1, 10**5), F(1, 10**4), F(1, 1000), F(5, 1000), F(1, 100), F(2, 100), F(5, 100)]
print('   thresholds:', [float(t) for t in ths])
for ds in ('holdem-v1', 'holdem-styles-v1'):
    for st in ('All', 'Off', 'On'):
        sel = [r for r in cases if r['dataset'] == ds and st in ('All', r['setting'])]
        d = [r for r in sel if r['method'] == 'Direct']; w = [r for r in sel if r['method'] == W]
        print('  ', ds, st, 'n', len(d), 'Direct', [sum(r['_tv'] is not None and r['_tv'] <= t for r in d) for t in ths],
              'WebPPL', [sum(r['_tv'] is not None and r['_tv'] <= t for r in w) for t in ths])
print('   per-cell Direct at thresholds (supplement):')
for m in sorted({r['model'] for r in cases}):
    d = [r for r in cases if r['dataset'] == 'holdem-styles-v1' and r['model'] == m and r['method'] == 'Direct']
    w = [r for r in cases if r['dataset'] == 'holdem-styles-v1' and r['model'] == m and r['method'] == W]
    print('    ', m, 'Direct', [sum(r['_tv'] is not None and r['_tv'] <= t for r in d) for t in ths], 'WebPPL', [sum(r['_tv'] is not None and r['_tv'] <= t for r in w) for t in ths])
print('   wrong-but-valid Direct TVDs (sorted):')
for ds in ('holdem-v1', 'holdem-styles-v1'):
    xs = sorted((float(r['_tv']), r['model'], r['case']) for r in cases if r['dataset'] == ds and r['method'] == 'Direct' and r['valid'] == '1' and r['correct'] == '0')
    print('    ', ds, len(xs), [(round(a, 5), b, c) for a, b, c in xs])
print('   wrong-but-valid WebPPL TVDs (sorted):')
for ds in ('holdem-v1', 'holdem-styles-v1'):
    xs = sorted((float(r['_tv']), r['model'], r['case']) for r in cases if r['dataset'] == ds and r['method'] == W and r['valid'] == '1' and r['correct'] == '0')
    print('    ', ds, len(xs), [(round(a, 5), b, c) for a, b, c in xs])
# decimals reported by Direct answers
def decs(s):
    return len(s.split('.')[1]) if '.' in s and 'e' not in s.lower() else 0
print('   Direct prediction decimal places (max over 3 comps) by model, supplement:')
for m in sorted({r['model'] for r in cases}):
    c = Counter(max(decs(r['prediction_' + k]) for k in ('win', 'tie', 'lose')) for r in cases
                if r['dataset'] == 'holdem-styles-v1' and r['model'] == m and r['method'] == 'Direct' and r['valid'] == '1')
    print('    ', m, dict(sorted(c.items())))

print('\n== D. tokens / reasoning / latency by model x setting x method')
g = defaultdict(list)
for a in attempts: g[(a['dataset'], a['model'], a['method'])].append(a)
for k in sorted(g):
    xs = g[k]; rr = [a['reported_reasoning'] for a in xs]
    known = [int(float(x)) for x in rr if x != '']
    lat = [float(a['api_s']) for a in xs]
    print('  ', k, 'calls', len(xs), 'tot', sum(int(a['total']) for a in xs), 'in', sum(int(a['input']) for a in xs), 'out', sum(int(a['output']) for a in xs),
          '| reasoning known', len(known), 'sum', sum(known), 'n>0', sum(x > 0 for x in known),
          '| api_s med %.1f max %.1f' % (float(np.median(lat)), max(lat)))
dk = [float(a['docker_s']) for a in attempts if a['docker_s']]
print('   docker_s: n', len(dk), 'max', max(dk), 'min', min(dk))
print('   total api_s sum (h):', sum(float(a['api_s']) for a in attempts) / 3600)
print('   total tokens all attempts:', sum(int(a['total']) for a in attempts))

print('\n== E. exact bootstrap distribution vs project MC (two-street panels)')
def exact_ci(totals, n):
    dist = {0: F(1)}
    k = len(totals)
    for _ in range(k):
        nd = defaultdict(F)
        for s, p in dist.items():
            for t in totals: nd[s + t] += p / k
        dist = nd
    xs = sorted(dist); cum = F(0); lo = hi = None
    for s in xs:
        cum += dist[s]
        if lo is None and cum >= F(25, 1000): lo = s
        if hi is None and cum >= F(975, 1000): hi = s
    p_le0 = sum(p for s, p in dist.items() if s <= 0)
    return 100 * lo / n, 100 * hi / n, float(p_le0)
def proj(totals, n, seed):
    rng = random.Random(seed); k = len(totals)
    d = sorted(100 * sum(rng.choices(totals, k=k)) / n for _ in range(10000)); return d[250], d[9749]
panels = {'two-street off pooled': ([1, 3, 0, 1, 1, 1, 0, 2], 64), 'two-street all pooled': ([1, 4, 0, 1, 2, 0, -1, 2], 128),
          'two-street on pooled': ([0, 1, 0, 0, 1, -1, -1, 0], 64), 'river all pooled': ([-4, -1, 0, -2, -1, -1, 0, -1, -4, -3, -1, 0, 1, -3, 2], 360),
          'river off pooled': ([-4, -1, 0, -2, -1, -1, 0, -1, -3, -2, -1, 0, 1, -3, 2], 180)}
for name, (t, n) in panels.items():
    lo, hi, p0 = exact_ci(t, n)
    seeds = Counter(proj(t, n, s) for s in range(40))
    print('  ', name, 'exact percentile CI [%.3f, %.3f]' % (lo, hi), 'P*(delta<=0) = %.5f' % p0, '| project-procedure over seeds 0..39:', dict(seeds), '| seed72:', proj(t, n, 72))
# per-cell two-street endpoints under seeds
cells = defaultdict(lambda: defaultdict(int))
for r in cases:
    if r['dataset'] != 'holdem-styles-v1': continue
    cells[r['model']][r['position']] += (1 if r['method'] == W else -1) * int(r['correct'])
for m, b in cells.items():
    t = [b[k] for k in sorted(b)]
    lo, hi, p0 = exact_ci(t, 16)
    print('   cell', m, 'board totals', t, 'exact CI [%.2f, %.2f]' % (lo, hi), '| seeds 0..39:', dict(Counter(proj(t, 16, s) for s in range(40))))

print('\n== F. board-level structure')
for ds in ('holdem-v1', 'holdem-styles-v1'):
    b = defaultdict(lambda: [0, 0, 0])
    for r in cases:
        if r['dataset'] == ds:
            b[r['position']][0 if r['method'] == 'Direct' else 1] += int(r['correct']); b[r['position']][2] += 1
    print('  ', ds, {k: tuple(v) for k, v in sorted(b.items())})
print('   by policy:', {k: v for k, v in sorted(Counter((r['dataset'], r['policy'], r['method'], r['correct']) for r in cases).items())})
# switch boards decisions
sw = defaultdict(lambda: defaultdict(list))
for r in cases:
    if r['dataset'] == 'holdem-styles-v1': sw[(r['method'], r['model'], r['position'], r['switch'])]['d'].append(r['decision_correct'] == '1'); sw[(r['method'], r['model'], r['position'], r['switch'])]['c'].append(r['correct'] == '1')
for meth in ('Direct', W):
    for flag in ('1', '0'):
        ks = [k for k in sw if k[0] == meth and k[3] == flag]
        print('  ', meth, 'switch' if flag == '1' else 'stable', 'boards x settings', len(ks), 'both decisions right', sum(all(sw[k]['d']) for k in ks), 'both probs right', sum(all(sw[k]['c']) for k in ks))
ks = {(k[1], k[2]) for k in sw}
print('   fully-correct pairs: Direct', sum(all(sw[('Direct', m, p, f)]['c']) for (_, m, p, f) in [k for k in sw if k[0] == 'Direct']),
      'WebPPL', sum(all(sw[(W, m, p, f)]['c']) for (_, m, p, f) in [k for k in sw if k[0] == W]), 'of', len(ks))
# river all-variants
rv = defaultdict(list)
for r in cases:
    if r['dataset'] == 'holdem-v1': rv[(r['method'], r['model'], r['position'])].append(r['correct'] == '1')
print('   river all-3-variants correct: Direct', sum(all(v) for k, v in rv.items() if k[0] == 'Direct'), 'WebPPL', sum(all(v) for k, v in rv.items() if k[0] == W), 'of', len(rv) // 2)
# jointly valid
for ds in ('holdem-v1', 'holdem-styles-v1'):
    pr = defaultdict(dict)
    for r in cases:
        if r['dataset'] == ds: pr[(r['model'], r['case'])][r['method']] = r
    jv = [v for v in pr.values() if v['Direct']['valid'] == '1' and v[W]['valid'] == '1']
    print('  ', ds, 'jointly valid', len(jv), 'dec D', sum(v['Direct']['decision_correct'] == '1' for v in jv), 'dec W', sum(v[W]['decision_correct'] == '1' for v in jv),
          'mean TVD D %.5f W %.5f' % (np.mean([float(v['Direct']['tvd']) for v in jv]), np.mean([float(v[W]['tvd']) for v in jv])),
          'mean regret D %.3f W %.3f' % (np.mean([float(v['Direct']['regret']) for v in jv]), np.mean([float(v[W]['regret']) for v in jv])))
    print('     both correct', sum(v['Direct']['correct'] == '1' and v[W]['correct'] == '1' for v in pr.values()),
          'D only', sum(v['Direct']['correct'] == '1' and v[W]['correct'] == '0' for v in pr.values()),
          'W only', sum(v['Direct']['correct'] == '0' and v[W]['correct'] == '1' for v in pr.values()),
          'neither', sum(v['Direct']['correct'] == '0' and v[W]['correct'] == '0' for v in pr.values()))
    wd = [v for v in pr.values() if v[W]['decision_correct'] == '0']
    print('     WebPPL decision misses', len(wd), 'of which invalid', sum(v[W]['valid'] == '0' for v in wd),
          '| Direct decision misses', sum(v['Direct']['decision_correct'] == '0' for v in pr.values()), 'of which invalid', sum(v['Direct']['valid'] == '0' for v in pr.values() if v['Direct']['decision_correct'] == '0'))
