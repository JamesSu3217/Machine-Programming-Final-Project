import csv, sys
R = sys.argv[1] + '/results/'
rd = lambda p: list(csv.DictReader(open(p, newline='', encoding='utf-8')))
s = rd(R + 'sonnet55_72/cases.csv'); d = rd(R + 'deepseek_72/cases.csv')
ADV = ('nested', 'sensor', 'dual')
def g(rows, setting, method, pred):
    return [r for r in rows if r['setting'] == setting and r['method'] == method and pred(r)]
c = lambda rows: sum(int(r['correct']) for r in rows); t = lambda rows: sum(int(r['total']) for r in rows)
print('SONNET findings.md checks')
x = g(s, 'Off', 'Direct', lambda r: r['tier'] in ADV and r['cohort'] == 'Remaining 36'); print(' adv excl pilot off direct', c(x), len(x), '(doc 4/30)')
x = g(s, 'On', 'Direct', lambda r: r['tier'] in ADV and r['cohort'] == 'Remaining 36'); print(' adv excl pilot on direct', c(x), len(x), '(doc 28/30)')
for st in ('Off', 'On'):
    x = g(s, st, 'Original WebPPL', lambda r: r['tier'] in ADV and r['cohort'] == 'Remaining 36'); print(' adv excl pilot', st, 'webppl', c(x), len(x), '(doc 30/30)')
x = g(s, 'On', 'Direct', lambda r: r['tier'] in ADV); print(' 36 adv on direct tokens', t(x), 'correct', c(x), '(doc 448,266 / 34)')
x = g(s, 'On', 'Original WebPPL', lambda r: r['tier'] in ADV); print(' 36 adv on webppl tokens', t(x), 'correct', c(x), '(doc 89,926 / 36)')
x = g(s, 'On', 'Direct', lambda r: r['tier'] == 'sensor'); print(' sensor on direct mean tokens', round(t(x) / len(x)), '(doc 18,374)')
x = g(s, 'Off', 'Direct', lambda r: r['tier'] == 'dual' and r['prediction'] != ''); print(' dual off direct among answered', c(x), len(x), '(doc 1/10)')
print(' off webppl vs on direct tokens', t(g(s, 'Off', 'Original WebPPL', lambda r: True)), t(g(s, 'On', 'Direct', lambda r: True)), 'saving', round(1 - 133700 / 560791, 4), '(doc 76.2%)')
print(' total tokens', t(s), '(doc 995,905)')
print('DEEPSEEK findings.md checks')
x = g(d, 'Off', 'Direct', lambda r: r['tier'] in ADV); y = g(d, 'Off', 'Original WebPPL', lambda r: r['tier'] in ADV); print(' adv off', c(x), c(y), len(x), '(doc 2/36, 23/36)')
T14 = ('T1', 'T2', 'T3', 'T4')
x = g(d, 'Off', 'Direct', lambda r: r['tier'] in T14); y = g(d, 'Off', 'Original WebPPL', lambda r: r['tier'] in T14); print(' T1-4 off', c(x), c(y), len(x), '(doc 26/30, 19/30)')
x = g(d, 'On', 'Direct', lambda r: r['tier'] in ADV); y = g(d, 'On', 'Original WebPPL', lambda r: r['tier'] in ADV); print(' adv on', c(x), c(y), '(doc 36/36, 35/36)')
x = g(d, 'On', 'Direct', lambda r: r['tier'] == 'sensor'); print(' sensor on direct mean tokens', round(t(x) / len(x)), '(doc 27,173)')
print(' on direct miss', [r['number'] for r in g(d, 'On', 'Direct', lambda r: r['correct'] == '0')], 'on webppl miss', [(r['number'], r['prediction']) for r in g(d, 'On', 'Original WebPPL', lambda r: r['correct'] == '0')], '(doc Q6; Q42 0.569434)')
y = g(d, 'Off', 'Original WebPPL', lambda r: True)
print(' off webppl repaired trials', sum(int(r['repairs']) > 0 for r in y), 'recovered after 1 repair', sum(r['repairs'] == '1' and r['correct'] == '1' for r in y), 'after 2', sum(r['repairs'] == '2' and r['correct'] == '1' for r in y),
      'valid-but-wrong after repair', sum(int(r['repairs']) > 0 and r['correct'] == '0' and r['final_status'] == 'wrong_distribution' for r in y), 'never ran', sum(r['no_answer'] == '1' for r in y), '(doc 25; 6; 4; 4; 11)')
