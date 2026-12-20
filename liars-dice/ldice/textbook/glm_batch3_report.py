"""Offline matched Thinking On Original WebPPL comparison for Liar's Dice."""
import csv
from collections import Counter
from .glm_batch3 import PILOT, OUT, ROOT, prompt_for, tasks, response_path
from .glm_off_report import GLM, summary
from .glm_report import estimate
from .compare72 import CASES, MODELS, read
from .protocol import RUN_ERRORS, grade_value
from ..oracle import exact

DEST=ROOT/'results/glm_on_webppl_72'
METHOD='Original WebPPL'


def write(name,rows):
    with (DEST/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def collect():
    rows,calls=[],[]
    pilot={c['id'] for c,_ in tasks('pilot')}
    seen=set()
    for n,c in enumerate(CASES,1):
        source='pilot' if c['id'] in pilot else 'batch3'
        folder=PILOT if source=='pilot' else OUT
        r=read(folder/f"glm-think_{c['id']}_repair.json")
        system,prompt=prompt_for(c,'repair',False)
        assert r['problem']==c['id'] and r['mode']=='repair' and r['thinking']=='on'
        assert r['prompt']==prompt and not r['settings']['enhanced']
        target=exact(c)['posterior']
        attempts=r['attempts']
        assert 1<=len(attempts)<=3
        assert all(x['grade']['status'] in RUN_ERRORS for x in attempts[:-1])
        assert len(attempts)==3 or attempts[-1]['grade']['status'] not in RUN_ERRORS
        messages=[dict(role='system',content=system)]
        count=Counter()
        for j,x in enumerate(attempts):
            messages.append(dict(role='user',content=x['input']))
            assert messages[1]['content']==prompt
            body=dict(model='glm-5.2',max_tokens=64000,messages=messages,thinking={'type':'enabled'})
            raw=read(response_path(folder,body))
            assert raw['request']==body and raw['model']=='glm-5.2'
            assert raw['id'] not in seen and raw['text']==x['response']
            seen.add(raw['id'])
            messages.append(dict(role='assistant',content=raw['text'] or '(empty reply)'))
            u=raw['usage']
            assert u==x['usage'] and u['total_tokens']==u['prompt_tokens']+u['completion_tokens']
            value=(x['key'] or {}).get('value')
            ok=int(grade_value(target,value)['status']=='pass')
            usage=dict(input=u['prompt_tokens'],output=u['completion_tokens'],total=u['total_tokens'],
                       thinking=u['completion_tokens_details']['reasoning_tokens'],
                       cached=(u.get('prompt_tokens_details') or {}).get('cached_tokens',0),cost=estimate(u))
            assert 0<=usage['thinking']<=usage['output']
            calls.append(dict(number=n,case=c['id'],source=source,attempt=j+1,
                              status=x['grade']['status'],correct=ok,stop=x['stop_reason'],currency='CNY',**usage))
            count.update(usage)
            if j==0:
                first=ok
            else:
                count.update(repair_tokens=usage['total'],repair_cost=usage['cost'])
        assert first==r['first_attempt_correct'] and ok==r['final_correct']
        status=attempts[0]['grade']['status']
        rows.append(dict(model=GLM,setting='On',method=METHOD,number=n,case=c['id'],source=source,
            position=c['position_id'],tier=c['difficulty'],target=target,prediction=value,
            first=first,correct=ok,first_status=status,status=attempts[-1]['grade']['status'],
            first_valid=int(status not in RUN_ERRORS),repaired=int(j>0),repairs=j,recovered=int(j>0 and ok),
            repair_tokens=count['repair_tokens'],repair_cost=round(count['repair_cost'],9),
            currency='CNY',input=count['input'],output=count['output'],cached=count['cached'],
            thinking=count['thinking'],total=count['total'],cost=round(count['cost'],9)))
    assert len(list((OUT/'cache').glob('*.json')))==sum(x['source']=='batch3' for x in calls)
    assert Counter(x['source'] for x in rows)==dict(pilot=12,batch3=60)
    return rows,calls


def totals(group):
    d=summary(group)
    d['reasoning']=sum(x['thinking'] for x in group)
    d['execution_rate']=d['first_valid']/len(group)
    d['recovery_rate']=d['recovered']/d['repaired'] if d['repaired'] else ''
    return d


def main():
    rows,calls=collect()
    with (ROOT/'results/terra_72/matched.csv').open() as f:
        for x in csv.DictReader(f):
            if x['setting']!='On' or x['method']!=METHOD:
                continue
            d=dict(x,currency='USD',cost=float(x['usd']),repair_cost=float(x['repair_usd']),source='archive')
            for k in ('number','first','correct','input','output','cached','total','repairs','repaired','recovered','repair_tokens','first_valid','thinking'):
                d[k]=int(d[k])
            rows.append({k:d[k] for k in rows[0]})
    summary_rows,tiers=[],[]
    for model in (GLM,*MODELS):
        group=[x for x in rows if x['model']==model]
        assert len(group)==72
        for c,x in zip(CASES,group):
            assert x['case']==c['id'] and x['position']==c['position_id']
            assert abs(float(x['target'])-exact(c)['posterior'])<1e-9
        summary_rows.append(totals(group))
        for tier in dict.fromkeys(x['tier'] for x in group):
            tiers.append(dict(tier=tier,**totals([x for x in group if x['tier']==tier])))
    batches=[dict(source=s,**totals([x for x in rows if x['source']==s])) for s in ('pilot','batch3')]
    DEST.mkdir(exist_ok=True)
    write('attempts.csv',calls)
    write('cases.csv',rows[:72])
    write('matched.csv',rows)
    write('comparison.csv',summary_rows)
    write('batches.csv',batches)
    write('tiers.csv',tiers)
    report(summary_rows,batches)


def report(groups,batches):
    lines=['# Liar’s Dice · Thinking On · Original WebPPL',
           '', 'All four models use the same 72 questions and the original prompt. Only GLM Batch 3 required new API calls. The 12 GLM pilot questions are included once. Each row includes all repair calls.','',
           '| Model | First | Final | Final accuracy | Tokens | Mean tokens | Reasoning tokens | Estimated cost |',
           '|---|---:|---:|---:|---:|---:|---:|---:|']
    for d in groups:
        lines.append('| {model} | {first}/72 | {correct}/72 | {accuracy:.1%} | {total:,} | {avg_tokens:,.1f} | {reasoning:,} | {currency} {cost:.4f} |'.format(**d))
    lines+=['','## Execution and repair','',
            '| Model | First valid | Repaired trials | Repair calls | Recovered | Repair tokens |',
            '|---|---:|---:|---:|---:|---:|']
    for d in groups:
        lines.append('| {model} | {first_valid}/72 | {repaired} | {repairs} | {recovered} | {repair_tokens:,} |'.format(**d))
    lines+=['','The target probability must be within 2% relative error or 0.0005 absolute error, whichever tolerance is larger. Execution and format errors qualify for at most two repairs. A valid but inaccurate probability ends the trial. See the [shared metrics](../../REPAIR_METRICS.md).',
            '', '## GLM cost breakdown','']
    for b in batches:
        lines.append('- {source} · {correct}/{n} correct · {total:,} tokens · CNY {cost:.4f}'.format(**b))
    lines+=['','[BigModel rates](https://docs.bigmodel.cn/cn/guide/start/pricing) in CNY per million tokens are 8 for uncached input, 2 for cached input and 28 for output. Reasoning is included in output. Other models use the [archived USD estimates](../terra_72/README.md). Tokenizers differ across providers. No currency conversion or local execution cost is included.',
            '', '[GLM attempts](attempts.csv) · [GLM scores](cases.csv) · [All matched questions](matched.csv) · [Results by tier](tiers.csv) · [Summary](comparison.csv)']
    (DEST/'README.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':
    main()
