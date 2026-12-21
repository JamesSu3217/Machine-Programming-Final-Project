"""Cross-directory consistency checks between the published Liar's Dice result files.
Usage: python -I crosscheck.py <liars-dice dir>
"""
import csv
import sys
from collections import Counter, defaultdict

ROOT = sys.argv[1]
R = ROOT + '/results/'


def rd(p):
    with open(p, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def num(x):
    if x in ('', None):
        return None
    if x in ('True', 'False'):
        return float(x == 'True')
    return float(x)


def same(a, b, tolr=1e-12):
    a, b = num(a), num(b)
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) <= tolr * max(1, abs(a), abs(b))


M = {(r['model'], r['setting'], r['method'], r['case']): r for r in rd(R + 'four_models_72/matched.csv')}
print('four_models matched', len(M))


def compare(name, rows, model_of, fields, setting_of=lambda r: r['setting'], method_of=lambda r: r['method']):
    bad = Counter()
    ex = []
    n = 0
    for r in rows:
        k = (model_of(r), setting_of(r), method_of(r), r['case'])
        if k not in M:
            bad['missing_in_matched'] += 1
            continue
        n += 1
        m = M[k]
        for fa, fb in fields:
            if fa not in r or fb not in m:
                bad['nofield_' + fa] += 1
                continue
            if r[fa] != m[fb] and not same_safe(r[fa], m[fb]):
                bad[fa] += 1
                if len(ex) < 6:
                    ex.append((k, fa, r[fa], m[fb]))
    print(name, 'rows compared', n, 'mismatches', dict(bad), ex)


def same_safe(a, b):
    try:
        return same(a, b)
    except ValueError:
        return False


std = [('target', 'target'), ('prediction', 'prediction'), ('first', 'first'), ('correct', 'correct'),
       ('input', 'input'), ('output', 'output'), ('total', 'total'), ('repairs', 'repairs')]

# Sonnet
s = rd(R + 'sonnet55_72/cases.csv')
compare('sonnet55_72/cases.csv', s, lambda r: 'Claude Sonnet 5.5', std + [('thinking', 'thinking'), ('stop_reason', 'stop')])
# DeepSeek
d = rd(R + 'deepseek_72/cases.csv')
compare('deepseek_72/cases.csv', d, lambda r: 'DeepSeek V4.1 Flash',
        std + [('thinking', 'thinking'), ('stop_reason', 'stop'), ('first_status', 'first_status'), ('final_status', 'status')])
# Terra
t = rd(R + 'terra_72/cases.csv')
tf = std + [('thinking', 'thinking'), ('stop', 'stop'), ('first_status', 'first_status'), ('status', 'status'),
            ('first_valid', 'first_valid'), ('repair_tokens', 'repair_tokens'), ('usd', 'cost'), ('cached', 'cached')]
compare('terra_72/cases.csv', t, lambda r: r['model'], tf)
compare('terra_72/matched.csv', rd(R + 'terra_72/matched.csv'), lambda r: r['model'], tf)
# GLM off
gf = std + [('first_status', 'first_status'), ('status', 'status'), ('first_valid', 'first_valid'),
            ('repair_tokens', 'repair_tokens'), ('cost', 'cost'), ('cached', 'cached'), ('source', 'source')]
compare('glm_off_72/cases.csv', rd(R + 'glm_off_72/cases.csv'), lambda r: r['model'], gf)
compare('glm_off_72/matched.csv', rd(R + 'glm_off_72/matched.csv'), lambda r: r['model'], gf)
compare('glm_on_webppl_72/cases.csv', rd(R + 'glm_on_webppl_72/cases.csv'), lambda r: r['model'], gf + [('thinking', 'thinking')])
compare('glm_on_webppl_72/matched.csv', rd(R + 'glm_on_webppl_72/matched.csv'), lambda r: r['model'], gf + [('thinking', 'thinking')])
compare('four_models_72/glm_direct_on.csv', rd(R + 'four_models_72/glm_direct_on.csv'), lambda r: r['model'],
        std + [('status', 'status'), ('stop', 'stop'), ('thinking', 'thinking'), ('cost', 'cost'), ('source', 'source')])

# repair-audit
ra = rd(R + 'sonnet55_72/repair-audit/cases.csv')
print('repair-audit rows', len(ra), Counter((r['thinking'], r['method']) for r in ra))
bad = []
for r in ra:
    k = ('Claude Sonnet 5.5', r['thinking'].title(), r['method'], r['case'])
    m = M[k]
    if not same_safe(r['prediction'], m['prediction']) or not same_safe(r['target'], m['target']) or r['tokens'] != m['total'] \
            or (r['prior_final'] == 'True') != (m['correct'] == '1') or (r['replay_correct'] == 'True') != (m['correct'] == '1'):
        bad.append((k, r['prediction'], m['prediction'], r['tokens'], m['total']))
print('repair-audit mismatches vs matched', len(bad), bad[:5])
print('repair-audit needs_repair', Counter(r['needs_repair'] for r in ra), 'attempts', Counter(r['attempts'] for r in ra),
      'prior_grade', Counter(r['prior_grade'] for r in ra), 'replay_grade', Counter(r['replay_grade'] for r in ra),
      'stop', Counter(r['stop'] for r in ra), 'delta nonzero', sum(1 for r in ra if r['delta'] not in ('0.0', '', '0')))

# attempts files
for name, model, setting in (('deepseek_72/attempts.csv', 'DeepSeek V4.1 Flash', None),
                             ('glm_off_72/attempts.csv', 'GLM-5.2', 'Off'),
                             ('glm_on_webppl_72/attempts.csv', 'GLM-5.2', 'On')):
    a = rd(R + name)
    agg = defaultdict(lambda: Counter())
    for x in a:
        st = setting or x['setting']
        meth = x.get('method', 'Original WebPPL')
        k = (model, st, meth, x['case'])
        agg[k]['n'] += 1
        for f in ('input', 'output', 'total'):
            agg[k][f] += int(x[f])
        agg[k]['last_status'] = x['status']
    bad = []
    for k, c in agg.items():
        m = M[k]
        if c['n'] != int(m['repairs']) + 1 or c['input'] != int(m['input']) or c['output'] != int(m['output']) or c['total'] != int(m['total']) or c['last_status'] != m['status']:
            bad.append((k, dict(c), m['repairs'], m['input'], m['output'], m['total'], m['status']))
    print(name, 'calls', len(a), 'trials', len(agg), 'mismatch', len(bad), bad[:3])
    print('   stop reasons', Counter(x['stop'] for x in a), 'status', Counter(x['status'] for x in a))
    print('   attempt index', Counter(x['attempt'] for x in a))
    if 'source' in a[0]:
        print('   source', Counter((x['source'], x.get('method', 'Original WebPPL')) for x in a))

# summaries vs matched
comp = rd(R + 'four_models_72/comparison.csv')
bad = []
for c in comp:
    g = [m for k, m in M.items() if k[:3] == (c['model'], c['setting'], c['method'])]
    for f in ('first', 'correct', 'input', 'output', 'cached', 'thinking', 'total', 'repairs', 'repaired', 'recovered', 'repair_tokens'):
        if sum(int(x[f]) for x in g) != int(c[f]):
            bad.append((c['model'], c['setting'], c['method'], f))
    if c['method'] != 'Direct' and sum(int(x['first_valid']) for x in g) != int(c['first_valid']):
        bad.append(('first_valid', c['model']))
    if sum(x['stop'] in ('length', 'max_tokens') for x in g) != int(c['truncated']) or sum(x['prediction'] == '' for x in g) != int(c['no_answer']):
        bad.append(('trunc/no_answer', c['model'], c['setting'], c['method']))
print('comparison.csv vs matched mismatches', bad)
# tiers
tiers = rd(R + 'four_models_72/tiers.csv')
bad = []
for c in tiers:
    g = [m for k, m in M.items() if k[:3] == (c['model'], c['setting'], c['method']) and m['tier'] == c['tier']]
    if len(g) != int(c['n']) or sum(int(x['correct']) for x in g) != int(c['correct']) or sum(int(x['total']) for x in g) != int(c['total']):
        bad.append((c['tier'], c['model'], c['setting'], c['method']))
print('tiers.csv mismatches', bad, 'rows', len(tiers))
# compare the summary csvs among directories
def keyed(rows, with_setting, default_setting=None):
    return {(r['model'], r['setting'] if with_setting else default_setting, r['method']): r for r in rows}
fm = keyed(comp, True)
for name, rows in (('terra_72/comparison.csv', keyed(rd(R + 'terra_72/comparison.csv'), True)),
                   ('glm_off_72/comparison.csv', keyed(rd(R + 'glm_off_72/comparison.csv'), False, 'Off')),
                   ('glm_on_webppl_72/comparison.csv', keyed(rd(R + 'glm_on_webppl_72/comparison.csv'), False, 'On'))):
    bad = []
    for k, r in rows.items():
        for f in ('first', 'correct', 'input', 'output', 'total', 'repairs', 'repaired', 'recovered', 'repair_tokens'):
            if int(r[f]) != int(fm[k][f]):
                bad.append((k, f, r[f], fm[k][f]))
    print(name, 'groups', len(rows), 'mismatch vs four_models comparison', bad)
p4 = {(r['model'], r['setting']): r for r in rd(R + 'four_models_72/paired.csv')}
for name in ('terra_72/paired.csv', 'glm_off_72/paired.csv'):
    bad = [(r['model'], r['setting']) for r in rd(R + name) if any(r[f] != p4[(r['model'], r['setting'])][f] for f in r)]
    print(name, 'mismatch vs four_models paired', bad)

# sonnet totals / deepseek totals
for name, model in (('sonnet55_72/totals.csv', 'Claude Sonnet 5.5'), ('deepseek_72/totals.csv', 'DeepSeek V4.1 Flash')):
    bad = []
    for r in rd(R + name):
        k = (model, r['setting'], r['method'])
        for f in ('first', 'correct', 'input', 'output', 'total', 'repairs', 'thinking'):
            if int(r[f]) != int(fm[k][f]):
                bad.append((k, f, r[f], fm[k][f]))
    print(name, 'mismatch vs four_models comparison', bad)

# Sonnet decision / strict columns recomputed
bad = []
agg = Counter()
for r in s:
    tgt = float(r['target'])
    if r['prediction'] == '':
        dc = 0
        sp = 0
    else:
        p = float(r['prediction'])
        dc = int((p >= .5) == (tgt >= .5))
        sp = int(abs(p - tgt) <= 1e-6)
    if dc != int(r['decision_correct']) or sp != int(r['strict_pass']):
        bad.append((r['case'], r['setting'], r['method']))
    agg[(r['setting'], r['method'], 'decision')] += dc
    agg[(r['setting'], r['method'], 'strict')] += sp
    agg[(r['setting'], r['method'], 'refusal')] += int(r['refusals'])
print('sonnet decision/strict recompute mismatches', bad)
print('sonnet agg', sorted(agg.items()))
print('sonnet classification', Counter((r['setting'], r['method'], r['classification']) for r in s if r['correct'] == '0'))
print('sonnet stop reasons', Counter((r['setting'], r['method'], r['stop_reason']) for r in s))
print('sonnet refusal rows', [(r['number'], r['case'], r['setting'], r['method'], r['stop_reason'], r['input'], r['output'], r['total']) for r in s if r['stop_reason'] == 'refusal'])
# failures.csv = subset
f = rd(R + 'sonnet55_72/failures.csv')
print('failures rows', len(f), Counter((r['setting'], r['method']) for r in f))
diag = [(r['number'], r['setting'], r['classification'], r['prediction'], r['target'], r['diagnostic_only_value']) for r in f if r['diagnostic_only_value']]
print('diagnostic rows', len(diag), 'all within 1e-8 of target', all(abs(float(x[5]) - float(x[4])) <= 1e-8 for x in diag))
# probes
pr = rd(R + 'sonnet55_72/probes.csv')
print('probes rows', len(pr), 'passed', Counter((r['setting'], r['passed']) for r in pr))
fails = sorted({(r['setting'], int(r['number'])) for r in pr if r['passed'] == '0'})
print('probe fails', fails)
print('unique source hashes', len({r['source_hash'] for r in pr}))
# deepseek extras
print('deepseek no_answer rows', [(r['number'], r['case'], r['setting'], r['method'], r['stop_reason'], r['final_status'], r['repairs'], r['output']) for r in d if r['no_answer'] == '1'][:20])
print('deepseek first_status', Counter((r['setting'], r['method'], r['first_status']) for r in d))
print('deepseek final_status', Counter((r['setting'], r['method'], r['final_status']) for r in d))
# no-answer direct rows overall
print('direct no-number rows:')
for k, m in sorted(M.items()):
    if k[2] == 'Direct' and m['prediction'] == '':
        print('  ', k, 'stop', m['stop'], 'out', m['output'], 'thinking', m['thinking'], 'status', m['status'])
# max output tokens per group vs caps
for model in ('Claude Sonnet 5.5', 'GPT-6.1 Terra', 'DeepSeek V4.1 Flash', 'GLM-5.2'):
    for st in ('Off', 'On'):
        for me in ('Direct', 'Original WebPPL'):
            g = [m for k, m in M.items() if k[:3] == (model, st, me)]
            print(model, st, me, 'max output (sum over attempts)', max(int(x['output']) for x in g), 'thinking sum', sum(int(x['thinking']) for x in g),
                  'rows with thinking>0', sum(int(x['thinking']) > 0 for x in g))
