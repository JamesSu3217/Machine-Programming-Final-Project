"""Rebuild the Sonnet 5.5 matched 72-question report from local API records only."""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ldice import extension48, final24
from ldice.oracle import exact
from ldice.textbook.experiment import ROOT, prompt_for
from ldice.textbook.protocol import grade_value

RUNS = ROOT / 'runs/textbook'
OUT = RUNS / 'combined72/anthropic-sonnet55'
SETTINGS = [('Off', 'off'), ('On', 'thinking')]
METHODS = [('direct', 'Direct'), ('repair', 'Original WebPPL')]
LEVELS = ('T1', 'T2', 'T3', 'T4', 'joint', 'nested', 'sensor', 'dual')
METRICS = ('first', 'correct', 'repairs', 'input', 'output', 'thinking', 'total',
           'no_answer', 'refusals', 'truncated')


def read(path):
    return json.loads(path.read_text())


def collect():
    cases = final24.candidates() + extension48.candidates()
    assert len(cases) == len({c['id'] for c in cases}) == 72
    used = set()
    rows = []
    for setting, suffix in SETTINGS:
        for bank in ('final24', 'extension48'):
            p = RUNS / bank / ('anthropic-sonnet55-' + suffix)
            assert not read(p/'pending.json'), p
            cache = {}
            for f in (p/'cache').glob('*.json'):
                x = read(f)
                cache[x['called_at'], x['text']] = x
            for number, c in enumerate(cases, 1):
                if c['bank'] != bank:
                    continue
                cohort = ('Final 24' if number <= 24 else 'Pilot 12'
                          if c['position_id'] in extension48.SCREEN else 'Remaining 36')
                target = exact(c)['posterior']
                for mode, method in METHODS:
                    r = read(p/(c['id']+'_'+mode+'.json'))
                    assert r['problem'] == c['id'] and r['mode'] == mode
                    assert r['prompt'] == prompt_for(c, mode, False)[1]
                    assert r['provider'] == 'anthropic' and r['thinking'] == setting.lower()
                    cfg = r['settings']
                    assert cfg['max_tokens'] == (16000 if setting == 'Off' else 64000)
                    assert cfg['textbook_extra_body'] == (
                        {'thinking': {'type': 'between_tools'}, 'output_config': {'effort': 'medium'}}
                        if setting == 'Off' else {'thinking': {'type': 'adaptive'}})
                    attempts = r['attempts']
                    assert 1 <= len(attempts) <= (1 if mode == 'direct' else 3)
                    tokens = Counter()
                    for a in attempts:
                        x = cache[a['called_at'], a['response']]
                        assert x['response_model'] == r['model_id'] == 'claude-sonnet-5-5'
                        assert x['response_id'] not in used and x['stop_reason'] == a['stop_reason']
                        used.add(x['response_id'])
                        u = x['api_usage']
                        inputs = sum(u.get(k, 0) for k in ('input_tokens', 'cache_read_input_tokens',
                                                           'cache_creation_input_tokens'))
                        outputs = u['output_tokens']
                        thought = u['output_tokens_details']['thinking_tokens']
                        assert 0 <= thought <= outputs
                        assert a['usage'] == dict(inputTokens=inputs, outputTokens=outputs,
                                                  totalTokens=inputs+outputs)
                        tokens.update(input=inputs, output=outputs, total=inputs+outputs, thinking=thought,
                                      refusals=int(x['stop_reason']=='refusal'),
                                      truncated=int(x['stop_reason']=='max_tokens'))
                    key = r.get('key', r['grade'])
                    assert grade_value(target, key['value'])['status'] == key['status']
                    assert r['final_correct'] == (key['status']=='pass')
                    rows.append(dict(number=number, case=c['id'], position=c['position_id'],
                                     cohort=cohort, tier=c['difficulty'], policy=c['condition'],
                                     setting=setting, method=method, target=target, prediction=key['value'],
                                     first=int(r['first_attempt_correct']), correct=int(r['final_correct']),
                                     status=key['status'], no_answer=int(key['value'] is None),
                                     repairs=len(attempts)-1, stop_reason=attempts[-1]['stop_reason'], **tokens))
    assert len(rows) == 288 and len(used) == 288 + sum(r['repairs'] for r in rows)
    return rows


def groups(rows):
    return [[r for r in rows if r['setting']==s and r['method']==m]
            for s,_ in SETTINGS for _,m in METHODS]


def summary(g):
    t = {k:sum(r[k] for r in g) for k in METRICS}
    return dict(setting=g[0]['setting'], method=g[0]['method'], n=len(g),
                accuracy=t['correct']/len(g), mean_tokens=t['total']/len(g), **t)


def export(name, rows):
    with (OUT/(name+'.csv')).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def matched(rows):
    pairs = []
    for g in groups(rows):
        for tier in LEVELS[-3:]:
            subset = [r for r in g if r['tier']==tier]
            assert len(subset)==12
            for a,b in zip(subset[::2], subset[1::2]):
                assert a['position']==b['position']
                delta = b['target']-a['target']
                guess = None if a['no_answer'] or b['no_answer'] else b['prediction']-a['prediction']
                pairs.append(dict(setting=a['setting'], method=a['method'], tier=tier,
                                  position=a['position'], first=a['number'], second=b['number'],
                                  target_shift=delta, predicted_shift=guess,
                                  direction=int(guess is not None and guess*delta>0),
                                  both_correct=int(a['correct'] and b['correct'])))
    return pairs

def main():
    rows = collect()
    OUT.mkdir(parents=True, exist_ok=True)
    export('cases', rows)
    template = Path(__file__).with_name('sonnet55_72.html').read_text()
    (OUT/'dashboard.html').write_text(template.replace('__DATA__', json.dumps(rows)))
    totals = list(map(summary, groups(rows)))
    export('totals', totals)
    pairs = matched(rows)
    export('pairs', pairs)
    report = ['# Sonnet 5.5 · Liar’s Dice · 72 questions', '',
              'Anthropic Messages API, one sample per question per condition. WebPPL uses the original prompt, exact enumeration and up to two repairs for execution errors. The numeric tolerance is max(0.0005, 0.02 × target). Missing answers fail. Off uses between_tools with medium effort and a 16,000-token output cap. On uses adaptive thinking with a 64,000-token cap. Thinking tokens are included in output. Usage includes repair calls.', '',
              '| Setting | Method | First | Final | Accuracy | Input | Output | Thinking | Total | Mean | Repairs |',
              '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for t in totals:
        report.append('| {setting} | {method} | {first}/72 | {correct}/72 | {accuracy:.1%} | {input:,} | {output:,} | {thinking:,} | {total:,} | {mean_tokens:,.1f} | {repairs} |'.format(**t))
    report += ['', '## Paired method differences', '',
               '| Setting | WebPPL minus Direct (pp) | Token savings | Both pass | Direct only | WebPPL only | Neither |',
               '|---|---:|---:|---:|---:|---:|---:|']
    for idx in [0,2]:
        a,b = totals[idx:idx+2]
        changes = Counter((l['correct'],r['correct']) for l,r in zip(*groups(rows)[idx:idx+2]))
        report.append(f"| {a['setting']} | {100*(b['accuracy']-a['accuracy']):+.1f} | {1-b['total']/a['total']:.1%} | {changes[1,1]} | {changes[1,0]} | {changes[0,1]} | {changes[0,0]} |")
    new = [r for r in rows if r['cohort']=='Remaining 36']
    report += ['',f"The complete comparison covers {sum(1+r['repairs'] for r in rows)} calls and {sum(r['total'] for r in rows):,} tokens. The remaining 36 questions account for {sum(1+r['repairs'] for r in new)} calls and {sum(r['total'] for r in new):,} tokens.",'']
    parts = [('Cohort', 'cohort', ['Final 24','Pilot 12','Remaining 36']),
             ('Tier','tier',LEVELS),
             ('Block','block',['T1–T4','Joint','New advanced','New advanced excluding pilot'])]
    summary_rows = []
    for title,key,labels in parts:
        report += ['## '+title+' results','', 'Each cell shows correct answers and mean total tokens per question.','',
                   '| Group | Off Direct | Off WebPPL | On Direct | On WebPPL |',
                   '|---|---:|---:|---:|---:|']
        for label in labels:
            if key=='block':
                part=[r for r in rows if {'T1–T4':r['tier'] in LEVELS[:4],
                      'Joint':r['tier']=='joint', 'New advanced':r['tier'] in LEVELS[-3:],
                      'New advanced excluding pilot':r['tier'] in LEVELS[-3:] and r['cohort']=='Remaining 36'}[label]]
            else:
                part=[r for r in rows if r[key]==label]
            values=[dict(group=title,label=label,**summary(g)) for g in groups(part)]
            summary_rows.extend(values)
            report.append('| '+label+' | '+' | '.join('{correct}/{n} · {mean_tokens:,.0f}'.format(**t) for t in values)+' |')
        report.append('')
    export('breakdown',summary_rows)
    report+=['## Matched evidence changes','','The 18 pairs change one observation. Direction checks the sign of the predicted shift. Missing answers fail both checks.','',
             '| Setting | Method | Both correct | Correct direction |','|---|---|---:|---:|']
    for g in groups(pairs):
        report.append(f"| {g[0]['setting']} | {g[0]['method']} | {sum(x['both_correct'] for x in g)}/18 | {sum(x['direction'] for x in g)}/18 |")
    report+=['','## Error audit','','| Setting | Method | Numeric misses | Missing | Refusal calls | Truncated calls |','|---|---|---:|---:|---:|---:|']
    for t in totals:
        report.append(f"| {t['setting']} | {t['method']} | {72-t['correct']-t['no_answer']} | {t['no_answer']} | {t['refusals']} | {t['truncated']} |")
    report+=['','The 72 questions share 34 position IDs. These are descriptive results from one model. The extension emphasizes difficult cases and the pilot overrepresents T2. Compare the advanced subset separately. A shift in the observed score can reflect sampling, completion limits or item mix.','']
    print('\n'.join(report))
    report += ['## Per-question predictions','','A cross marks an incorrect or missing answer.','',
               '| Question | Target | Off Direct | Off WebPPL | On Direct | On WebPPL |',
               '|---|---:|---:|---:|---:|---:|']
    for row in zip(*groups(rows)):
        a=row[0]
        assert len({r['case'] for r in row})==1
        cells=[('missing' if r['no_answer'] else f"{r['prediction']:.6f}")+('' if r['correct'] else ' ✗') for r in row]
        report.append(f"| {a['number']} {a['case']} | {a['target']:.6f} | "+' | '.join(cells)+' |')
    (OUT/'comparison.md').write_text('\n'.join(report)+'\n')


if __name__ == '__main__':
    main()
