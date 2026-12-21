# Auditor recomputation of all Hold'em numbers from per-trial records (cases.csv / attempts.csv).
# Reference answers come from the auditor's own oracle (refs_*.json produced by verify_data.py),
# NOT from the target_* columns in the CSV.
import csv, json, random, re, sys
from fractions import Fraction as F
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np

A = Path(r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit')
R = A / 'wt_poker' / 'poker' / 'results'
S = A / 'scripts_poker'
cases = list(csv.DictReader(open(R / 'cases.csv', encoding='utf-8', newline='')))
attempts = list(csv.DictReader(open(R / 'attempts.csv', encoding='utf-8', newline='')))
refs = {**json.load(open(S / 'refs_river.json')), **json.load(open(S / 'refs_styles.json'))}
BENCH = {'holdem-v1': 'river', 'holdem-styles-v1': 'two-street'}
FAM = ['claude', 'gpt', 'deepseek', 'glm']
NAME = {'claude': 'Claude Sonnet 5.5', 'gpt': 'GPT-6.1 Terra', 'deepseek': 'DeepSeek V4.1 Flash', 'glm': 'GLM-5.2'}

# ---------- 1. independent re-scoring of every valid final prediction ----------
issues = Counter(); issue_rows = []
def rescore(r):
    ref = refs[r['case']]
    p = {k: F(r['prediction_' + k]) for k in ('win', 'tie', 'lose')}  # F(str) exactly like decimal text
    t = {k: F(ref[k]) for k in p}
    err = {k: abs(p[k] - t[k]) for k in p}
    tvd = sum(err.values()) / 2
    ev = (ref['pot'] + ref['bet']) * p['win'] + F(ref['pot'], 2) * p['tie'] - ref['bet'] * p['lose']
    tev = F(ref['call_ev'])
    act = 'call' if ev >= 0 else 'fold'
    regret = max(F(0), tev) - (tev if act == 'call' else 0)
    return dict(tvd=tvd, ok=tvd <= F(1, 1000), strict=max(err.values()) <= F(1, 10**6),
                textbook=all(err[k] <= max(F(1, 2000), t[k] / 50) for k in p),
                act=act, dec=act in ref['optimal'], regret=regret, sum_ok=abs(sum(p.values()) - 1) <= F(1, 10**6),
                rng_ok=all(0 <= v <= 1 for v in p.values()))
for r in cases:
    if r['valid'] == '1':
        g = rescore(r); r['_g'] = g
        chk = dict(correct=int(g['ok']) == int(r['correct']), strict=int(g['strict']) == int(r['strict_pass']),
                   textbook=int(g['textbook']) == int(r['textbook_pass']), decision=g['act'] == r['decision'],
                   decision_correct=int(g['dec']) == int(r['decision_correct']),
                   tvd=abs(float(g['tvd']) - float(r['tvd'])) < 1e-9, regret=abs(float(g['regret']) - float(r['regret'])) < 1e-9,
                   sum=g['sum_ok'], range=g['rng_ok'],
                   optimal=r['optimal'].split('|') == refs[r['case']]['optimal'],
                   target=all(abs(float(r['target_' + k]) - float(F(refs[r['case']][k]))) < 1e-12 for k in ('win', 'tie', 'lose')))
        for k, v in chk.items():
            if not v: issues[k] += 1; issue_rows.append((k, r['dataset'], r['model'], r['case'], r['method']))
    else:
        r['_g'] = None
        if r['correct'] != '0' or r['decision_correct'] != '0' or r['prediction_win'] or r['tvd']:
            issues['invalid_but_scored'] += 1; issue_rows.append(('invalid_but_scored', r['case'], r['model'], r['method']))
print('== 1. independent rescoring of valid final predictions: n valid =', sum(r['valid'] == '1' for r in cases))
print('   mismatches vs CSV columns:', dict(issues) or 'NONE'); print('  ', issue_rows[:20])

# ---------- 2. attempts <-> cases consistency ----------
byt = defaultdict(list)
for a in attempts:
    byt[(a['dataset'], a['model'], a['case'], a['method'])].append(a)
an = Counter()
for r in cases:
    seq = sorted(byt.pop((r['dataset'], r['model'], r['case'], r['method'])), key=lambda a: int(a['attempt']))
    r['_seq'] = seq
    web = r['method'] != 'Direct'
    if [int(a['attempt']) for a in seq] != list(range(1, len(seq) + 1)): an['noncontiguous'] += 1
    if not web and len(seq) != 1: an['direct_multi'] += 1
    if len(seq) > 3: an['over3'] += 1
    if any(a['valid'] == '1' for a in seq[:-1]): an['valid_then_repair'] += 1
    if web and seq[-1]['valid'] == '0' and len(seq) < 3: an['invalid_final_under3'] += 1
    if sum(int(a['total']) for a in seq) != int(r['total']): an['token_sum'] += 1
    if any(int(a['input']) + int(a['output']) != int(a['total']) for a in seq): an['in+out'] += 1
    if seq[0]['status'] != r['first_status'] or seq[-1]['status'] != r['final_status']: an['status_mismatch'] += 1
    if seq[0]['correct'] != r['first'] or seq[-1]['correct'] != r['correct']: an['correct_mismatch'] += 1
    if r['first'] == '1' and r['correct'] == '0': an['first_right_final_wrong'] += 1
    if web and int(r['repairs']) != len(seq) - 1: an['repairs_count'] += 1
    if any(a['model_id'] != r['model_id'] for a in seq): an['model_id'] += 1
    if any(a['setting'] != r['setting'] for a in seq): an['setting'] += 1
    for a in seq:
        if (a['raw_status'] == 'ok') != (a['valid'] == '1') and not (a['raw_status'] == 'ok' and a['status'] == 'invalid_output'): an['raw_vs_valid'] += 1
        if a['method'] == 'Direct' and a['docker_s']: an['direct_docker'] += 1
        if a['method'] != 'Direct' and not a['docker_s']: an['web_no_docker'] += 1
print('== 2. attempts/cases consistency. leftover attempt groups:', len(byt), '; anomalies:', dict(an) or 'NONE')

# ---------- 3. cell table ----------
cells = {}
for ds in BENCH:
    for fam in FAM:
        for st in ('Off', 'On'):
            model = fam + ('-think' if st == 'On' else '')
            d = {r['case']: r for r in cases if r['dataset'] == ds and r['model'] == model and r['method'] == 'Direct'}
            w = {r['case']: r for r in cases if r['dataset'] == ds and r['model'] == model and r['method'] != 'Direct'}
            assert d.keys() == w.keys()
            n = len(d)
            c = dict(benchmark=BENCH[ds], model=NAME[fam], thinking=st.lower(), n=n,
                     direct_correct=sum(x['_g'] is not None and x['_g']['ok'] for x in d.values()),
                     first_correct=sum(x['_seq'][0]['correct'] == '1' for x in w.values()),
                     final_correct=sum(x['_g'] is not None and x['_g']['ok'] for x in w.values()),
                     first_ran=sum(x['_seq'][0]['valid'] == '1' for x in w.values()),
                     fed_back=sum(len(x['_seq']) > 1 for x in w.values()),
                     recovered=sum(len(x['_seq']) > 1 and x['_g'] is not None and x['_g']['ok'] for x in w.values()),
                     never_ran=sum(x['valid'] == '0' for x in w.values()),
                     ran_wrong=sum(x['_g'] is not None and not x['_g']['ok'] for x in w.values()),
                     direct_invalid=sum(x['valid'] == '0' for x in d.values()),
                     direct_wrong=sum(x['_g'] is not None and not x['_g']['ok'] for x in d.values()),
                     direct_decision_correct=sum(x['_g'] is not None and x['_g']['dec'] for x in d.values()),
                     webppl_decision_correct=sum(x['_g'] is not None and x['_g']['dec'] for x in w.values()),
                     direct_strict=sum(x['_g'] is not None and x['_g']['strict'] for x in d.values()),
                     webppl_strict=sum(x['_g'] is not None and x['_g']['strict'] for x in w.values()),
                     direct_textbook=sum(x['_g'] is not None and x['_g']['textbook'] for x in d.values()),
                     webppl_textbook=sum(x['_g'] is not None and x['_g']['textbook'] for x in w.values()),
                     direct_tokens_total=sum(int(a['total']) for x in d.values() for a in x['_seq']),
                     webppl_tokens_total=sum(int(a['total']) for x in w.values() for a in x['_seq']),
                     repair_calls=sum(len(x['_seq']) - 1 for x in w.values()),
                     repair_tokens=sum(int(a['total']) for x in w.values() for a in x['_seq'][1:]),
                     probes_both=sum(x['correct'] == '1' and x['reversed'] == '1' and x['reweighted'] == '1' for x in w.values()))
            # paired board differences
            diffs = defaultdict(int)
            for k in d:
                diffs[d[k]['position']] += int(w[k]['_g'] is not None and w[k]['_g']['ok']) - int(d[k]['_g'] is not None and d[k]['_g']['ok'])
            c['_diffs'] = diffs
            cells[(BENCH[ds], NAME[fam], st.lower())] = c

def boot_project(totals, npairs, seed=72, B=10000):
    """Exact re-implementation of the documented procedure (random.Random(72).choices, sorted idx 250/9749)."""
    rng = random.Random(seed); k = len(totals)
    draws = sorted(100 * sum(rng.choices(totals, k=k)) / npairs for _ in range(B))
    return draws[250], draws[9749]

def boot_np(totals, npairs, seed, B=10000):
    rng = np.random.default_rng(seed); t = np.array(totals); k = len(t)
    s = t[rng.integers(0, k, size=(B, k))].sum(1) * 100 / npairs
    return float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))

# ---------- 4. parse the report table ----------
tex = (A / 'wt_main' / 'Report' / 'tables' / 'full_results.tex').read_text(encoding='utf-8').splitlines()
sect = None; cur = None; reported = {}
for line in tex:
    m = re.search(r'\\textit\{(.+?)\}', line)
    if m: sect = m[1]; continue
    if '&' not in line or sect not in ("Hold'em river", "Hold'em two-street"): continue
    f = [x.strip() for x in line.rstrip('\\ ').split('&')]
    if f[0]: cur = f[0]
    d = re.match(r'\$([+-][\d.]+)\\;\[([-\d.]+), ([-\d.]+)\]\$', f[8])
    reported[('river' if 'river' in sect else 'two-street', cur, f[1])] = dict(
        n=int(f[2]), direct=float(f[3]), first=float(f[4]), final=float(f[5]), runs=float(f[6]), rec=f[7],
        delta=float(d[1]), lo=float(d[2]), hi=float(d[3]), tok=float(f[9]))

def fmt1(x): return float(f'{x:.1f}')
print('\n== 3/4. per-cell: reported (full_results.tex) vs recomputed')
hdr = 'bench|model|think|n|Direct rep/rec|First rep/rec|Final rep/rec|Runs rep/rec|Recov rep/rec|Delta rep/rec|CI rep|CI exact-replica|CI numpy(seed 1,2,3)|Tok rep/rec|all_ok'
print(hdr); allok = True; outrows = []
for key, c in cells.items():
    rp = reported[key]; n = c['n']
    tot = [c['_diffs'][b] for b in sorted(c['_diffs'])]
    lo, hi = boot_project(tot, n)
    nps = [boot_np(tot, n, s) for s in (1, 2, 3)]
    rec = f"{c['recovered']}/{c['fed_back']}" if c['fed_back'] else '---'
    vals = dict(direct=100 * c['direct_correct'] / n, first=100 * c['first_correct'] / n, final=100 * c['final_correct'] / n,
                runs=100 * c['first_ran'] / n, delta=100 * (c['final_correct'] - c['direct_correct']) / n,
                tok=c['webppl_tokens_total'] / c['direct_tokens_total'])
    ok = (rp['n'] == n and all(abs(rp[k] - vals[k]) <= 0.0501 for k in ('direct', 'first', 'final', 'runs', 'delta'))
          and abs(rp['tok'] - vals['tok']) <= 0.00501 and rp['rec'] == rec and abs(rp['lo'] - lo) <= 0.0501 and abs(rp['hi'] - hi) <= 0.0501)
    allok &= ok
    c.update(ci_lo=lo, ci_hi=hi)
    print('|'.join(map(str, [key[0], key[1], key[2], n, f"{rp['direct']}/{vals['direct']:.2f}", f"{rp['first']}/{vals['first']:.2f}",
          f"{rp['final']}/{vals['final']:.2f}", f"{rp['runs']}/{vals['runs']:.2f}", f"{rp['rec']}/{rec}", f"{rp['delta']}/{vals['delta']:.2f}",
          f"[{rp['lo']},{rp['hi']}]", f"[{lo:.2f},{hi:.2f}]", ' '.join(f'[{a:.1f},{b:.1f}]' for a, b in nps), f"{rp['tok']}/{vals['tok']:.3f}", ok])))
print('ALL 16 CELLS CONSISTENT WITH TABLE (tolerance: display rounding):', allok)

# ---------- 5. panels ----------
print('\n== 5. panel totals')
def panel(bench, think=None):
    cs = [c for k, c in cells.items() if k[0] == bench and (think is None or k[2] == think)]
    agg = {f: sum(c[f] for c in cs) for f in cs[0] if isinstance(cs[0][f], int)}
    boards = defaultdict(int)
    for c in cs:
        for b, v in c['_diffs'].items(): boards[b] += v
    tot = [boards[b] for b in sorted(boards)]
    agg['delta_pp'] = 100 * (agg['final_correct'] - agg['direct_correct']) / agg['n']
    agg['ci'] = boot_project(tot, agg['n']); agg['ci_np'] = [boot_np(tot, agg['n'], s) for s in (1, 2, 3)]
    agg['board_totals'] = tot
    return agg
for bench in ('river', 'two-street'):
    for think in (None, 'off', 'on'):
        p = panel(bench, think)
        print(bench, think or 'all', {k: p[k] for k in ('n', 'direct_correct', 'first_correct', 'final_correct', 'first_ran', 'fed_back', 'recovered',
              'repair_calls', 'repair_tokens', 'never_ran', 'ran_wrong', 'direct_invalid', 'direct_wrong', 'direct_decision_correct',
              'webppl_decision_correct', 'direct_strict', 'webppl_strict', 'direct_textbook', 'webppl_textbook', 'direct_tokens_total',
              'webppl_tokens_total', 'probes_both')},
              'delta %.4f' % p['delta_pp'], 'CI replica [%.3f, %.3f]' % p['ci'], 'CI numpy', [(round(a, 2), round(b, 2)) for a, b in p['ci_np']],
              'board totals', p['board_totals'])

# compare with project's own summary/panels CSV
print('\n== 5b. project summary.csv / panels.csv vs recomputed')
bad = 0
for r in csv.DictReader(open(R / 'summary.csv', encoding='utf-8')):
    fam = r['model'].split('-')[0]; c = cells[(BENCH[r['dataset']], NAME[fam], r['setting'].lower())]
    pairs = [('n', 'n'), ('direct_correct', 'direct_correct'), ('web_first', 'first_correct'), ('web_correct', 'final_correct'), ('first_valid', 'first_ran'),
             ('repaired', 'fed_back'), ('recovered', 'recovered'), ('repair_calls', 'repair_calls'), ('repair_tokens', 'repair_tokens'),
             ('direct_decisions', 'direct_decision_correct'), ('web_decisions', 'webppl_decision_correct'), ('direct_tokens', 'direct_tokens_total'),
             ('web_tokens', 'webppl_tokens_total'), ('direct_strict', 'direct_strict'), ('web_strict', 'webppl_strict'),
             ('direct_textbook', 'direct_textbook'), ('web_textbook', 'webppl_textbook'), ('web_correct_both_probes', 'probes_both')]
    for a, b in pairs:
        if int(r[a]) != c[b]: bad += 1; print('  MISMATCH', r['dataset'], r['model'], a, r[a], c[b])
    if abs(float(r['low_pp']) - c['ci_lo']) > 1e-9 or abs(float(r['high_pp']) - c['ci_hi']) > 1e-9: bad += 1; print('  CI MISMATCH', r['dataset'], r['model'])
print('  summary.csv mismatches:', bad)
bad = 0
for r in csv.DictReader(open(R / 'panels.csv', encoding='utf-8')):
    p = panel(BENCH[r['dataset']], None if r['setting'] == 'All' else r['setting'].lower())
    for a, b in [('n', 'n'), ('direct_correct', 'direct_correct'), ('web_first', 'first_correct'), ('web_correct', 'final_correct'), ('first_valid', 'first_ran'),
                 ('repaired', 'fed_back'), ('recovered', 'recovered'), ('repair_calls', 'repair_calls'), ('repair_tokens', 'repair_tokens'),
                 ('direct_decisions', 'direct_decision_correct'), ('web_decisions', 'webppl_decision_correct'), ('direct_tokens', 'direct_tokens_total'),
                 ('web_tokens', 'webppl_tokens_total'), ('direct_strict', 'direct_strict'), ('web_strict', 'webppl_strict'),
                 ('direct_textbook', 'direct_textbook'), ('web_textbook', 'webppl_textbook'), ('web_correct_both_probes', 'probes_both')]:
        if int(r[a]) != p[b]: bad += 1; print('  MISMATCH', r['dataset'], r['setting'], a, r[a], p[b])
    if abs(float(r['low_pp']) - p['ci'][0]) > 1e-9 or abs(float(r['high_pp']) - p['ci'][1]) > 1e-9: bad += 1; print('  CI MISMATCH', r['dataset'], r['setting'], r['low_pp'], r['high_pp'], p['ci'])
print('  panels.csv mismatches:', bad)

# ---------- 6. machine-readable outputs ----------
cols = ['benchmark', 'model', 'thinking', 'n', 'direct_correct', 'first_correct', 'final_correct', 'first_ran', 'fed_back', 'recovered', 'never_ran',
        'ran_wrong', 'direct_decision_correct', 'webppl_decision_correct', 'direct_tokens_total', 'webppl_tokens_total',
        'direct_invalid', 'direct_wrong', 'repair_calls', 'repair_tokens', 'direct_strict', 'webppl_strict', 'direct_textbook', 'webppl_textbook',
        'probes_both', 'ci_lo', 'ci_hi']
with open(S / 'poker_cells.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader()
    for c in cells.values(): w.writerow(c)
tr = defaultdict(dict)
for r in cases:
    tr[(r['dataset'], r['model'], r['case'])][r['method']] = r
with open(S / 'poker_trials.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['benchmark', 'board_id', 'policy', 'turn_action', 'case', 'model', 'thinking', 'direct_correct', 'webppl_first_correct', 'webppl_final_correct',
                'direct_status', 'webppl_first_status', 'webppl_final_status', 'webppl_attempts', 'direct_decision_correct', 'webppl_decision_correct',
                'direct_tokens', 'webppl_tokens', 'webppl_reversed', 'webppl_reweighted'])
    for (ds, model, case), m in tr.items():
        d, x = m['Direct'], m['Original WebPPL']
        w.writerow([BENCH[ds], d['position'], d['policy'], d['turn_action'], case, NAME[model.split('-')[0]], d['setting'].lower(),
                    int(d['_g'] is not None and d['_g']['ok']), x['_seq'][0]['correct'], int(x['_g'] is not None and x['_g']['ok']),
                    d['final_status'], x['first_status'], x['final_status'], len(x['_seq']),
                    int(d['_g'] is not None and d['_g']['dec']), int(x['_g'] is not None and x['_g']['dec']), d['total'], x['total'], x['reversed'], x['reweighted']])
print('\nwrote poker_cells.csv (%d rows) and poker_trials.csv (%d rows)' % (len(cells), len(tr)))
