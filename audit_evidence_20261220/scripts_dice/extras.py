"""Extra ledger numbers + retired-file consistency. Usage: python -I extras.py <tip liars-dice> <hist ea22a2a liars-dice>"""
import csv
import sys
from collections import Counter, defaultdict

TIP, OLD = sys.argv[1:3]
RUN_ERRORS = {"syntax_error", "runtime_error", "no_model", "timeout", "no_code", "format_mismatch"}


def rd(p):
    with open(p, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


M = rd(TIP + '/results/four_models_72/matched.csv')
K = {(r['model'], r['setting'], r['method'], r['case']): r for r in M}
print('== ledger per model/setting/method')
for key in sorted({(r['model'], r['setting'], r['method']) for r in M}):
    g = [r for r in M if (r['model'], r['setting'], r['method']) == key]
    calls = sum(1 + int(r['repairs']) for r in g)
    print(key, 'trials', len(g), 'calls', calls, 'correct', sum(int(r['correct']) for r in g),
          'in', sum(int(r['input']) for r in g), 'out', sum(int(r['output']) for r in g), 'think', sum(int(r['thinking']) for r in g),
          'total', sum(int(r['total']) for r in g), 'cost', round(sum(float(r['cost']) for r in g), 4), g[0]['currency'],
          'max out/trial', max(int(r['output']) for r in g),
          'first_status', dict(Counter(r['first_status'] for r in g)), 'final', dict(Counter(r['status'] for r in g)),
          'stop', dict(Counter(r['stop'] for r in g)), 'source', dict(Counter(r['source'] for r in g)),
          'repairs dist', dict(Counter(r['repairs'] for r in g)))
print('total calls', sum(1 + int(r['repairs']) for r in M), 'total tokens', sum(int(r['total']) for r in M))
usd = sum(float(r['cost']) for r in M if r['currency'] == 'USD')
cny = sum(float(r['cost']) for r in M if r['currency'] == 'CNY')
print('cost USD (3 models)', round(usd, 4), 'CNY (GLM)', round(cny, 4))
for m in ('Claude Sonnet 5.5', 'GPT-6.1 Terra', 'DeepSeek V4.1 Flash', 'GLM-5.2'):
    print('  ', m, round(sum(float(r['cost']) for r in M if r['model'] == m), 4))

print('== degenerate WebPPL by family (final ran-wrong, pred in {0,1})')
deg = [r for r in M if r['method'] != 'Direct' and r['status'] not in RUN_ERRORS and r['correct'] == '0' and float(r['prediction']) in (0.0, 1.0)]
print(Counter((r['model'], r['setting'], r['tier']) for r in deg))
print('degenerate & decision correct', sum((float(r['prediction']) >= .5) == (float(r['target']) >= .5) for r in deg), 'of', len(deg))
print('== non-degenerate ran-wrong by model/setting')
nd = [r for r in M if r['method'] != 'Direct' and r['status'] not in RUN_ERRORS and r['correct'] == '0' and float(r['prediction']) not in (0.0, 1.0)]
print(len(nd), Counter((r['model'], r['setting']) for r in nd))
# how many of those equal the "uninformative bid" twin for private_hand questions
import json
ans = {}
for line in open(TIP + '/dataset/answers.jsonl', encoding='utf-8'):
    a = json.loads(line)
    ans[a['id']] = a['posterior']
tw = [(r['model'], r['setting'], r['case']) for r in nd if r['case'].endswith('_private_hand') and abs(float(r['prediction']) - ans[r['case'].replace('_private_hand', '_nonadversarial')]) < 1e-9]
print('ran-wrong private_hand predictions equal to nonadversarial twin:', Counter((m, s) for m, s, _ in tw))
print('private_hand questions:', sorted(c for c in ans if c.endswith('_private_hand')))
ph = [c for c in ans if c.endswith('_private_hand')]
for m in ('Claude Sonnet 5.5', 'GPT-6.1 Terra', 'DeepSeek V4.1 Flash', 'GLM-5.2'):
    for s in ('Off', 'On'):
        print('  private_hand', m, s, 'direct', sum(int(K[(m, s, 'Direct', c)]['correct']) for c in ph), 'webppl', sum(int(K[(m, s, 'Original WebPPL', c)]['correct']) for c in ph), 'of', len(ph))

print('== retired pilot files vs final matched')
for name, model, mcol in (('results/glm_pilot/cases.csv', 'GLM-5.2', None), ('results/terra_pilot/cases.csv', 'GPT-6.1 Terra', None)):
    rows = rd(OLD + '/' + name)
    print(name, 'rows', len(rows), 'cols', list(rows[0]))
    bad = []
    for r in rows:
        k = (model, r['setting'], r['method'], r['case'])
        m = K[k]
        for a, b in (('prediction', 'prediction'), ('correct', 'correct'), ('first', 'first'), ('total', 'total'), ('repairs', 'repairs')):
            if a in r:
                x, y = r[a], m[b]
                try:
                    same = (x == y) or (x != '' and y != '' and abs(float(x) - float(y)) < 1e-12)
                except ValueError:
                    same = False
                if not same:
                    bad.append((k, a, x, y))
    print('   mismatches vs final matched.csv', len(bad), bad[:5])
t14 = rd(OLD + '/results/glm_on_t14/matched.csv')
print('glm_on_t14/matched.csv rows', len(t14), 'cols', list(t14[0]))
bad = []
for r in t14:
    k = ('GLM-5.2', 'On', r['method'], r['case'])
    m = K[k]
    if r.get('correct') != m['correct'] or r.get('total') != m['total']:
        bad.append((k, r.get('correct'), m['correct'], r.get('total'), m['total']))
print('   mismatches', len(bad), bad[:5])
ab = rd(OLD + '/results/sonnet55_72/ablation24/cases.csv')
print('ablation24 rows', len(ab), 'cols', list(ab[0]))
print('   groups', Counter((r['setting'], r['method']) for r in ab))
bad = []
for r in ab:
    if r['method'] == 'Enhanced WebPPL':
        continue
    k = ('Claude Sonnet 5.5', r['setting'], r['method'], r['case'])
    m = K[k]
    if r['correct'] not in (m['correct'], {'1': 'True', '0': 'False'}[m['correct']]) or r['total'] != m['total']:
        bad.append((k, r['correct'], m['correct'], r['total'], m['total']))
print('   Direct/Original rows vs final matched mismatches', len(bad), bad[:5])
enh = [r for r in ab if r['method'] == 'Enhanced WebPPL']
print('   Enhanced correct', Counter((r['setting'], r['correct']) for r in enh))
