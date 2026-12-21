"""Reconcile DeepSeek API usage, grading and repair history without calling the API."""
import csv
from collections import Counter
from pathlib import Path
import sys
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ldice import extension48, final24
from ldice.oracle import exact
from ldice.textbook import protocol
from ldice.textbook.deepseek_batch import response_path
from ldice.textbook.experiment import CONFIG, ROOT, prompt_for
from report_sonnet55_72 import groups, summary, matched, LEVELS, METHODS, read

BASE = ROOT/'runs/textbook'
OUT = BASE/'combined72/deepseek-flash'


def export(name, rows):
    with (OUT/(name+'.csv')).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def collect():
    cases = final24.candidates()+extension48.candidates()
    seen = set()
    source = set()
    rows, calls = [], []
    for state in ('off','on'):
        cfg = next(x for x in CONFIG['models'] if x['name'].startswith('deepseek') and x['thinking']==state)
        for bank in ['final24','extension48']:
            folder = BASE/bank/('deepseek-flash-'+state)
            for queue in folder.glob('*-pending.json'):
                assert not read(queue), queue
            source.update(read(f)['response_id'] for f in (folder/'cache').glob('*.json'))
        for i,c in enumerate(cases,1):
            folder = BASE/c['bank']/('deepseek-flash-'+state)
            target = exact(c)['posterior']
            for mode,method in METHODS:
                path = folder/(c['id']+'_'+mode+'.json')
                r = read(path)
                system, prompt = prompt_for(c, mode)
                assert r['prompt']==prompt and r['settings']==cfg and r['problem']==c['id']
                assert r['mode']==mode and r['thinking']==state
                attempts = r['attempts']
                assert 1 <= len(attempts) <= (3 if mode=='repair' else 1)
                assert len(attempts)==r['n_calls']==r['n_attempts']
                assert r['first_attempt_correct']==((attempts[0]['key'] or {}).get('status')=='pass')
                messages = [dict(role='system',content=system),dict(role='user',content=prompt)]
                totals = Counter()
                for j,a in enumerate(attempts,1):
                    assert a['input']==messages[-1]['content']
                    body = dict(model=cfg['model'],max_tokens=cfg['max_tokens'],messages=messages,
                                **cfg['textbook_extra_body'])
                    if i==1 and mode=='direct' and state=='off':
                        x = dict(r, text=r['response'])
                        source.add(x['response_id'])
                    else:
                        x = read(response_path(folder,body))
                    assert x['response_id'] not in seen
                    seen.add(x['response_id'])
                    assert x['text']==a['response'] and x['response_model']=='deepseek-flash'
                    assert x['stop_reason']==a['stop_reason'] and x['called_at']==a['called_at']
                    u = x['api_usage']
                    assert u['prompt_tokens']+u['completion_tokens']==u['total_tokens']
                    assert a['usage']==dict(inputTokens=u['prompt_tokens'], outputTokens=u['completion_tokens'],
                                           totalTokens=u['total_tokens'])
                    thought = (u.get('completion_tokens_details') or {}).get('reasoning_tokens')
                    if thought is None:
                        assert not x['reasoning_block']
                        thought = 0
                    assert 0<=thought<=u['completion_tokens']
                    status = a['grade']['status']
                    retry = status in protocol.RUN_ERRORS and j<3
                    assert retry == (j<len(attempts)), (path,j,status)
                    if retry:
                        messages.extend([dict(role='assistant',content=a['response'] or '(empty reply)'),
                                         dict(role='user',content=protocol.FEEDBACK_TEMPLATE.format(
                                             error=protocol.error_message(a['grade'])))])
                    tokens = dict(input=u['prompt_tokens'],output=u['completion_tokens'],
                                  thinking=thought,total=u['total_tokens'])
                    totals.update(tokens)
                    calls.append(dict(number=i,case=c['id'],setting=state.title(),method=method,
                                      attempt=j,status=status,score=(a['key'] or {}).get('status','no_answer'),
                                      stop=x['stop_reason'],**tokens))
                key = r.get('key',r['grade'])
                assert protocol.grade_value(target,key['value'])['status']==key['status']
                assert r['final_correct']==(key['status']=='pass')
                cohort = ('Final 24' if i<=24 else 'Pilot 12' if c['position_id'] in extension48.SCREEN
                          else 'Remaining 36')
                rows.append(dict(number=i,case=c['id'],position=c['position_id'],tier=c['difficulty'],
                                 policy=c['condition'],cohort=cohort,setting=state.title(),method=method,
                                 target=target,prediction=key['value'],status=key['status'],
                                 first=int(r['first_attempt_correct']),correct=int(r['final_correct']),
                                 first_status=attempts[0]['grade']['status'],final_status=a['grade']['status'],
                                 stop_reason=a['stop_reason'],repairs=len(attempts)-1,
                                 first_tokens=attempts[0]['usage']['totalTokens'],
                                 no_answer=int(key['value'] is None),
                                 refusals=sum(t['stop_reason'] in ('refusal','content_filter') for t in attempts),
                                 truncated=sum(t['stop_reason']=='length' for t in attempts),**totals))
    assert len(rows)==288 and len(calls)==len(seen) and source==seen
    return rows,calls

def main():
    rows, calls = collect()
    OUT.mkdir(exist_ok=True, parents=True)
    export('cases', rows)
    export('attempts', calls)
    totals = [summary(g) for g in groups(rows)]
    export('totals', totals)
    pairs = matched(rows)
    export('pairs', pairs)
    page = Path(__file__).with_name('sonnet55_72.html').read_text()
    page = (page.replace('Sonnet 5.5','DeepSeek V4.1 Flash').replace('Anthropic Messages API','DeepSeek API')
            .replace('between_tools with medium effort','disabled thinking')
            .replace('adaptive thinking','enabled thinking'))
    (OUT/'dashboard.html').write_text(page.replace('__DATA__',json.dumps(rows)))
    lines=['# DeepSeek V4.1 Flash · Liar’s Dice · 72 questions','',
           'Official DeepSeek API, model alias deepseek-flash. One sample per condition, with the same original prompts and question order across conditions. The off and on settings used disabled and enabled thinking with output limits of 16,000 and 64,000 tokens. Correct probabilities fall within max(0.0005, 0.02 × target). Missing predictions fail. Original WebPPL permits two repairs in total for execution errors or invalid return types, including format_mismatch. Valid Boolean answers receive no probability feedback.', '',
           '## Results','',
           '| Setting | Method | First | Final | Accuracy | Input | Output | Reasoning | Total | Repairs |',
           '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for t in totals:
        lines.append('| {setting} | {method} | {first}/72 | {correct}/72 | {accuracy:.1%} | {input:,} | {output:,} | {thinking:,} | {total:,} | {repairs} |'.format(**t))
    total=sum(a['total'] for a in calls)
    pilot_numbers={r['number'] for r in rows if r['cohort']=='Pilot 12'}
    previous=sum(a['total'] for a in calls if a['setting']=='Off' and
                 (a['number'] in pilot_numbers or
                  (a['number']==1 and a['method']=='Direct')))
    assert previous==79434
    lines+=['',f"All {len(calls)} calls used {total:,} tokens. This includes 31 earlier calls ({previous:,} tokens). The new run accounted for {len(calls)-31} calls and {total-previous:,} tokens. Reasoning tokens are part of output. For disabled thinking, missing reasoning counts with no reasoning block are recorded as zero. Local execution time is excluded.",'']
    breakdown=[]
    for field, labels in [('cohort',['Final 24','Pilot 12','Remaining 36']),('tier',LEVELS),
                          ('block',['T1–T4','Joint','New advanced'])]:
        lines+=['## '+field.title()+' results','','Correct answers and mean total tokens per question, including repairs.','',
                '| Group | Off Direct | Off WebPPL | On Direct | On WebPPL |',
                '|---|---:|---:|---:|---:|']
        for label in labels:
            if field=='block':
                tiers={'T1–T4':LEVELS[:4],'Joint':['joint'],'New advanced':LEVELS[-3:]}[label]
                part=[r for r in rows if r['tier'] in tiers]
            else:
                part=[r for r in rows if r[field]==label]
            stats=[dict(group=field,label=label,**summary(g)) for g in groups(part)]
            breakdown.extend(stats)
            lines.append('| '+label+' | '+' | '.join('{correct}/{n} · {mean_tokens:,.0f}'.format(**t) for t in stats)+' |')
        lines.append('')
    export('breakdown',breakdown)
    lines+=['## Repairs and evidence pairs','']
    for i in [0,2]:
        d,w=totals[i:i+2]
        g=groups(rows)[i+1]
        fixed=sum(r['repairs']>0 for r in g)
        expense=sum(r['total']-r['first_tokens'] for r in g)
        lines.append(f"- {d['setting']}: WebPPL minus Direct was {(w['accuracy']-d['accuracy'])*100:+.1f} percentage points. Total token use changed by {w['total']/d['total']-1:+.1%}. {fixed} programs received repairs and {w['correct']-w['first']} were recovered. Repairs used {expense:,} tokens.")
    lines+=['','| Setting | Method | Both answers correct | Shift direction correct | Missing answers | Truncated calls |','|---|---|---:|---:|---:|---:|']
    for t,g in zip(totals,groups(pairs)):
        lines.append(f"| {t['setting']} | {t['method']} | {sum(x['both_correct'] for x in g)}/18 | {sum(x['direction'] for x in g)}/18 | {t['no_answer']} | {t['truncated']} |")
    lines+=['','The paired analysis uses the 18 matched pairs in Nested, Sensor and Dual. Missing results fail both checks. All 72 questions come from 34 positions and share some evidence. The extension deliberately selects evidence-sensitive problems. Scores are descriptive and token counts are model-specific.','']
    print('\n'.join(lines))
    (OUT/'comparison.md').write_text('\n'.join(lines))


if __name__=='__main__':
    main()
