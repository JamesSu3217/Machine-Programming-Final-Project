"""Auditor's independent recomputation of the Liar's Dice numbers from results/four_models_72/matched.csv.

Usage: python -I recompute.py <liars-dice dir> <oracle_indep.json> <out dir>
No project code is imported. Targets come from the auditor's own oracle.
"""
import csv
import json
import math
import random
import sys
from collections import Counter, defaultdict, OrderedDict

ROOT, ORACLE, OUT = sys.argv[1:4]
RUN_ERRORS = {"syntax_error", "runtime_error", "no_model", "timeout", "no_code", "format_mismatch"}
MODELS = ['Claude Sonnet 5.5', 'GPT-6.1 Terra', 'DeepSeek V4.1 Flash', 'GLM-5.2']
SIMPLE = ('T1', 'T2', 'T3', 'T4')
COMBO = ('joint', 'nested', 'sensor', 'dual')


def tol(p):
    return max(0.0005, 0.02 * abs(p))


def rd(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


oracle = {r['id']: r for r in json.load(open(ORACLE))}
order = list(oracle)
rows = rd(ROOT + '/results/four_models_72/matched.csv')
print('matched rows', len(rows))
keyset = Counter((r['model'], r['setting'], r['method'], r['case']) for r in rows)
print('unique keys', len(keyset), 'max dup', max(keyset.values()))
print('groups', sorted(Counter((r['model'], r['setting'], r['method']) for r in rows).items()))

issues = []
T = {}
for r in rows:
    o = oracle[r['case']]
    tgt = o['posterior']
    if float(r['target']) != tgt:
        issues.append(('target_mismatch', r['model'], r['setting'], r['method'], r['case'], r['target'], tgt))
    if order[int(r['number']) - 1] != r['case'] or r['position'] != o['position_id'] or r['tier'] != o['family']:
        issues.append(('meta_mismatch', r['case']))
    pred = float(r['prediction']) if r['prediction'] != '' else None
    ok = pred is not None and abs(pred - tgt) <= tol(tgt)
    if int(r['correct']) != int(ok):
        issues.append(('correct_mismatch', r['model'], r['setting'], r['method'], r['case'], r['prediction'], tgt, r['correct']))
    if pred is not None and not (0 <= pred <= 1):
        issues.append(('pred_out_of_range', r['model'], r['setting'], r['method'], r['case'], pred))
    st, fst = r['status'], r['first_status']
    if r['method'] == 'Direct':
        exp = 'no_answer' if pred is None else ('pass' if ok else 'wrong_answer')
        if st != exp:
            issues.append(('direct_status', r['model'], r['setting'], r['case'], st, exp))
        if r['first'] != r['correct'] or r['repairs'] != '0':
            issues.append(('direct_first_final', r['model'], r['setting'], r['case']))
    else:
        if (st in RUN_ERRORS) != (pred is None):
            issues.append(('webppl_status_vs_pred', r['model'], r['setting'], r['case'], st, r['prediction']))
        if st in RUN_ERRORS and int(r['repairs']) != 2:
            issues.append(('failed_without_2_repairs', r['model'], r['setting'], r['case'], st, r['repairs']))
        if int(r['first_valid']) != int(fst not in RUN_ERRORS):
            issues.append(('first_valid', r['model'], r['setting'], r['case']))
        if (int(r['repairs']) > 0) != (fst in RUN_ERRORS):
            issues.append(('repairs_vs_first_status', r['model'], r['setting'], r['case'], fst, r['repairs']))
        if int(r['repairs']) == 0 and r['first'] != r['correct']:
            issues.append(('first_ne_final_no_repair', r['model'], r['setting'], r['case']))
        if int(r['first']) and fst in RUN_ERRORS:
            issues.append(('first_correct_but_error', r['model'], r['setting'], r['case']))
        if int(r['recovered']) != int(int(r['repairs']) > 0 and int(r['correct'])):
            issues.append(('recovered', r['model'], r['setting'], r['case']))
        # grader status vs key: pass iff tv<1e-3 ; a "pass" distribution must be key-correct unless target tiny
        if st == 'pass' and not ok:
            issues.append(('dist_pass_but_key_wrong', r['model'], r['setting'], r['case'], pred, tgt))
        if st == 'wrong_distribution' and ok:
            issues.append(('dist_wrong_but_key_pass', r['model'], r['setting'], r['case'], pred, tgt))
    if int(r['input']) + int(r['output']) != int(r['total']):
        issues.append(('token_sum', r['model'], r['setting'], r['method'], r['case']))
    if int(r['total']) <= 0 or int(r['output']) <= 0:
        issues.append(('zero_tokens', r['model'], r['setting'], r['method'], r['case'], r['input'], r['output']))
    T[(r['model'], r['setting'], r['method'], r['case'])] = dict(r, pred=pred, ok=ok, tgt=tgt)

print('ISSUES', len(issues))
for i in issues:
    print('  ', i)
print('status counts by method:')
for m in ('Direct', 'Original WebPPL'):
    print(m, 'first', Counter(r['first_status'] for r in rows if r['method'] == m))
    print(m, 'final', Counter(r['status'] for r in rows if r['method'] == m))
print('stop counts', Counter((r['model'], r['setting'], r['method'], r['stop']) for r in rows if r['stop'] not in ('stop', 'end_turn')))
print('source counts', Counter((r['model'], r['setting'], r['method'], r['source']) for r in rows))


def decision_ok(pred, tgt):
    if pred is None:
        return False
    return (pred >= 0.5) == (tgt >= 0.5)


def regret(pred, tgt):
    reward = (2 * tgt - 1) * (1 if pred >= 0.5 else -1)
    return max(0.0, abs(2 * tgt - 1) - reward)


# ---------------------------------------------------------------- cells
cells = []
trials = []
for model in MODELS:
    for setting in ('Off', 'On'):
        D = [T[(model, setting, 'Direct', c)] for c in order]
        W = [T[(model, setting, 'Original WebPPL', c)] for c in order]
        cell = OrderedDict(model=model, thinking=setting.lower(), n=len(D))
        cell['direct_correct'] = sum(d['ok'] for d in D)
        cell['first_correct'] = sum(int(w['first']) for w in W)
        cell['final_correct'] = sum(w['ok'] for w in W)
        cell['first_ran'] = sum(w['first_status'] not in RUN_ERRORS for w in W)
        cell['fed_back'] = sum(int(w['repairs']) > 0 for w in W)
        cell['recovered'] = sum(int(w['repairs']) > 0 and w['ok'] for w in W)
        cell['repair_calls'] = sum(int(w['repairs']) for w in W)
        cell['never_ran'] = sum(w['status'] in RUN_ERRORS for w in W)
        cell['ran_wrong'] = sum(w['status'] not in RUN_ERRORS and not w['ok'] for w in W)
        cell['degenerate'] = sum(w['status'] not in RUN_ERRORS and not w['ok'] and w['pred'] in (0.0, 1.0) for w in W)
        cell['degenerate_any'] = sum(w['pred'] in (0.0, 1.0) for w in W)
        cell['direct_no_number'] = sum(d['pred'] is None for d in D)
        cell['direct_truncated'] = sum(d['stop'] in ('length', 'max_tokens') for d in D)
        cell['direct_wrong_number'] = sum(d['pred'] is not None and not d['ok'] for d in D)
        cell['direct_decision_correct'] = sum(decision_ok(d['pred'], d['tgt']) for d in D)
        cell['webppl_decision_correct'] = sum(decision_ok(w['pred'], w['tgt']) for w in W)
        cell['direct_tokens_total'] = sum(int(d['total']) for d in D)
        cell['webppl_tokens_total'] = sum(int(w['total']) for w in W)
        cell['token_ratio'] = round(cell['webppl_tokens_total'] / cell['direct_tokens_total'], 4)
        cell['delta_pp'] = round(100 * (cell['final_correct'] - cell['direct_correct']) / 72, 2)
        cell['direct_strict_1e-6'] = sum(d['pred'] is not None and abs(d['pred'] - d['tgt']) <= 1e-6 for d in D)
        cell['webppl_strict_1e-6'] = sum(w['pred'] is not None and abs(w['pred'] - w['tgt']) <= 1e-6 for w in W)
        # bootstrap: (a) exact replication of the project's algorithm/seed  (b) independent seed
        clusters = OrderedDict()
        for d, w in zip(D, W):
            clusters.setdefault(d['position'], []).append(int(w['ok']) - int(d['ok']))
        units = [(sum(v), len(v)) for v in clusters.values()]
        cell['positions'] = len(units)
        for tag, seed in (('repl', 72), ('aud', 20261220)):
            rng = random.Random(seed)
            diffs = []
            for _ in range(10000):
                ch, sz = zip(*rng.choices(units, k=len(units)))
                diffs.append(100 * sum(ch) / sum(sz))
            diffs.sort()
            cell['ci_lo_' + tag] = round(diffs[250], 2)
            cell['ci_hi_' + tag] = round(diffs[9749], 2)
        # alternative estimator: mean of per-question diffs with fixed denominator 72 (ratio vs fixed)
        rng = random.Random(7)
        diffs = []
        for _ in range(10000):
            ch, sz = zip(*rng.choices(units, k=len(units)))
            diffs.append(100 * sum(ch) / 72)
        diffs.sort()
        cell['ci_lo_fixed72'] = round(diffs[250], 2)
        cell['ci_hi_fixed72'] = round(diffs[9749], 2)
        cells.append(cell)
        for d, w in zip(D, W):
            o = oracle[d['case']]
            trials.append(OrderedDict(
                number=d['number'], question_id=d['case'], position_id=d['position'], family=d['tier'],
                policy=o['policy'], model=model, thinking=setting.lower(), oracle=d['tgt'],
                direct_pred='' if d['pred'] is None else d['pred'], direct_correct=int(d['ok']),
                direct_status=d['status'], direct_stop=d['stop'], direct_tokens=d['total'],
                webppl_first_status=w['first_status'],
                # repair is only triggered when the first program produced no valid probability, so the
                # first-attempt prediction equals the final one when repairs==0 and is missing otherwise
                webppl_first_pred=('' if (int(w['repairs']) > 0 or w['pred'] is None) else w['pred']),
                webppl_first_correct=w['first'],
                webppl_final_pred='' if w['pred'] is None else w['pred'], webppl_final_correct=int(w['ok']),
                webppl_final_status=w['status'], webppl_repairs=w['repairs'], webppl_stop=w['stop'],
                webppl_tokens=w['total'], direct_source=d['source'], webppl_source=w['source']))

with open(OUT + '/dice_cells.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(cells[0]))
    w.writeheader()
    w.writerows(cells)
with open(OUT + '/dice_trials.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(trials[0]))
    w.writeheader()
    w.writerows(trials)

print('\n=== CELLS')
for c in cells:
    print(json.dumps(c))

# ---------------------------------------------------------------- table rows as in full_results.tex
print('\n=== full_results rows (Direct, First, Final, Runs, Recovered, Delta[CI], Tokens)')
for c in cells:
    rec = '---' if c['fed_back'] == 0 else '%d/%d' % (c['recovered'], c['fed_back'])
    print('%-20s %-3s n=%d  %.1f  %.1f  %.1f  %.1f  %s  %+.1f [%.1f, %.1f]  %.2f' % (
        c['model'], c['thinking'], c['n'], 100 * c['direct_correct'] / 72, 100 * c['first_correct'] / 72,
        100 * c['final_correct'] / 72, 100 * c['first_ran'] / 72, rec, c['delta_pp'],
        c['ci_lo_repl'], c['ci_hi_repl'], c['token_ratio']))

# ---------------------------------------------------------------- family pools
print('\n=== family pools (all four models)')
fam_n = Counter(oracle[c]['family'] for c in order)
print('family counts', dict(fam_n), 'positions', len({oracle[c]['position_id'] for c in order}))
for setting in ('Off', 'On'):
    for name, fams in (('T1-T4', SIMPLE), ('combined', COMBO)):
        d = [T[(m, setting, 'Direct', c)] for m in MODELS for c in order if oracle[c]['family'] in fams]
        w = [T[(m, setting, 'Original WebPPL', c)] for m in MODELS for c in order if oracle[c]['family'] in fams]
        print(setting, name, 'n', len(d), 'direct', sum(x['ok'] for x in d), 'webppl final', sum(x['ok'] for x in w),
              'webppl first', sum(int(x['first']) for x in w),
              'tokens D', sum(int(x['total']) for x in d), 'W', sum(int(x['total']) for x in w),
              'ratio', round(sum(int(x['total']) for x in w) / sum(int(x['total']) for x in d), 4))
print('per-model combined-family direct ON:')
for m in MODELS:
    d = [T[(m, 'On', 'Direct', c)] for c in order if oracle[c]['family'] in COMBO]
    w = [T[(m, 'On', 'Original WebPPL', c)] for c in order if oracle[c]['family'] in COMBO]
    trunc = [x for x in d if x['stop'] in ('length', 'max_tokens')]
    print(' ', m, 'direct', sum(x['ok'] for x in d), '/', len(d), 'webppl', sum(x['ok'] for x in w),
          'truncated', len(trunc), 'no number', sum(x['pred'] is None for x in d))
for m in MODELS:
    for s in ('Off', 'On'):
        d = [T[(m, s, 'Direct', c)] for c in order]
        tr = [x for x in d if x['stop'] in ('length', 'max_tokens')]
        if tr:
            wok = sum(T[(m, s, 'Original WebPPL', x['case'])]['ok'] for x in tr)
            print('  truncated direct', m, s, len(tr), 'families', Counter(x['tier'] for x in tr),
                  'webppl correct on those', wok, 'out tokens min/max', min(int(x['output']) for x in tr), max(int(x['output']) for x in tr),
                  'pred present', sum(x['pred'] is not None for x in tr))
print('per family per model/setting correct counts (direct/webppl final):')
for fam in SIMPLE + COMBO:
    line = [fam, fam_n[fam]]
    for m in MODELS:
        for s in ('Off', 'On'):
            d = sum(T[(m, s, 'Direct', c)]['ok'] for c in order if oracle[c]['family'] == fam)
            w = sum(T[(m, s, 'Original WebPPL', c)]['ok'] for c in order if oracle[c]['family'] == fam)
            line.append('%s-%s %d/%d' % (m.split()[0], s, d, w))
    print('  ', line)

# ---------------------------------------------------------------- silent errors
W = [t for k, t in T.items() if k[2] == 'Original WebPPL']
ran_wrong = [t for t in W if t['status'] not in RUN_ERRORS and not t['ok']]
never = [t for t in W if t['status'] in RUN_ERRORS]
deg = [t for t in ran_wrong if t['pred'] in (0.0, 1.0)]
print('\n=== silent errors: programs', len(W), 'ran_wrong', len(ran_wrong), 'never_ran', len(never), 'correct', sum(t['ok'] for t in W))
print('degenerate (exactly 0 or 1) among ran_wrong', len(deg), Counter((t['model'], t['setting']) for t in deg))
print('degenerate values', Counter((t['model'], t['setting'], t['pred']) for t in deg))
print('ran_wrong by model/setting', Counter((t['model'], t['setting']) for t in ran_wrong))
print('never_ran by model/setting', Counter((t['model'], t['setting']) for t in never))
print('never_ran final statuses', Counter(t['status'] for t in never))
print('near-degenerate (<1e-9 or >1-1e-9 but not exact)', [(t['model'], t['setting'], t['case'], t['pred']) for t in ran_wrong if t['pred'] not in (0.0, 1.0) and (t['pred'] < 1e-6 or t['pred'] > 1 - 1e-6)])
tg = sorted(o['posterior'] for o in oracle.values())
print('oracle min/max', tg[0], tg[-1], 'n in [0.07,0.92]', sum(0.07 < x < 0.92 for x in tg))
print('degenerate direct answers', Counter((t['model'], t['setting']) for k, t in T.items() if k[2] == 'Direct' and t['pred'] in (0.0, 1.0)))

# ---------------------------------------------------------------- decisions
print('\n=== decisions (missing prediction = incorrect)')
for s in ('Off', 'On'):
    d = [T[(m, s, 'Direct', c)] for m in MODELS for c in order]
    w = [T[(m, s, 'Original WebPPL', c)] for m in MODELS for c in order]
    print(s, 'prob-correct direct', sum(x['ok'] for x in d), 'webppl', sum(x['ok'] for x in w), 'of', len(d),
          '| decision-correct direct', sum(decision_ok(x['pred'], x['tgt']) for x in d),
          'webppl', sum(decision_ok(x['pred'], x['tgt']) for x in w),
          '| missing direct', sum(x['pred'] is None for x in d), 'webppl', sum(x['pred'] is None for x in w),
          '| decision among valid direct', sum(decision_ok(x['pred'], x['tgt']) for x in d if x['pred'] is not None),
          'webppl', sum(decision_ok(x['pred'], x['tgt']) for x in w if x['pred'] is not None))
    print('   first-program acc', sum(int(x['first']) for x in w))

# ---------------------------------------------------------------- Claude silent errors / misattribution
print('\n=== Claude WebPPL wrong')
cl = [t for t in ran_wrong if t['model'] == 'Claude Sonnet 5.5']
print('n', len(cl))
nonadv = {}
for cid in order:
    if cid.endswith('_private_hand'):
        nonadv[cid] = oracle[cid.replace('_private_hand', '_nonadversarial')]['posterior']
for t in sorted(cl, key=lambda x: (x['setting'], int(x['number']))):
    cid = t['case']
    eq_non = cid in nonadv and abs(t['pred'] - nonadv[cid]) < 1e-9
    dirok = T[('Claude Sonnet 5.5', t['setting'], 'Direct', cid)]['ok']
    print('  ', t['setting'], t['number'], cid, 'pred', t['pred'], 'target', t['tgt'], 'equals nonadversarial twin', eq_non, 'direct ok same setting', dirok)

# ---------------------------------------------------------------- GLM token per question
for s in ('Off', 'On'):
    d = sum(int(T[('GLM-5.2', s, 'Direct', c)]['total']) for c in order)
    w = sum(int(T[('GLM-5.2', s, 'Original WebPPL', c)]['total']) for c in order)
    print('GLM', s, 'tokens/q direct', round(d / 72, 2), 'webppl', round(w / 72, 2))

# ---------------------------------------------------------------- range claims
offd = [c['delta_pp'] for c in cells if c['thinking'] == 'off']
ond = [c['delta_pp'] for c in cells if c['thinking'] == 'on']
print('delta off range', min(offd), max(offd), 'on range', min(ond), max(ond))
print('on token ratios', [(c['model'], c['token_ratio']) for c in cells if c['thinking'] == 'on'])
print('pooled over four dice cells OFF: direct', sum(c['direct_correct'] for c in cells if c['thinking'] == 'off'),
      'first', sum(c['first_correct'] for c in cells if c['thinking'] == 'off'),
      'final', sum(c['final_correct'] for c in cells if c['thinking'] == 'off'))
print('pooled over four dice cells ON: direct', sum(c['direct_correct'] for c in cells if c['thinking'] == 'on'),
      'first', sum(c['first_correct'] for c in cells if c['thinking'] == 'on'),
      'final', sum(c['final_correct'] for c in cells if c['thinking'] == 'on'))
