"""Audit the full GLM Thinking Off run and compare the four matched models offline."""
import csv
from collections import Counter
from .glm_off import PILOT, OUT, ROOT, prompt_for, tasks, response_path
from .glm_report import estimate
from .compare72 import CASES, MODELS, METHODS, paired, read
from .protocol import RUN_ERRORS, grade_value
from ..oracle import exact

DEST=ROOT/'results/glm_off_72'
GLM='GLM-5.2'


def write(name, rows):
    with (DEST/name).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def collect():
    archive={}
    for folder in (OUT,PILOT):
        for path in (folder/'cache').glob('*.json'):
            raw=read(path)
            if raw['request']['thinking']['type']=='enabled':
                assert folder==PILOT
                continue
            assert response_path(folder,raw['request'])==path
            archive[raw['called_at'],raw['text']]=raw
    pilot={c['id'] for c,_ in tasks('pilot')}
    seen=set()
    rows=[]
    calls=[]
    for mode,method in zip(('direct','repair'),METHODS):
        for n,c in enumerate(CASES,1):
            tag=f"glm_{c['id']}_{mode}.json"
            source='pilot' if c['id'] in pilot else ('batch1' if mode=='direct' else 'batch2')
            if n==1 and mode=='direct':
                source='smoke'
                folder=PILOT.parent/'glm-smoke'
                r=read(folder/(c['id']+'.json'))
                raw=read(folder/'response.json')
                data=raw['data']
                assert data['choices'][0]['message']['content']==r['response']
                archive[r['called_at'],r['response']]=dict(data,request=raw['request'])
            else:
                r=read((PILOT if source=='pilot' else OUT)/tag)
            assert r['problem']==c['id'] and r['thinking']=='off' and r['mode']==mode
            system,prompt=prompt_for(c,mode,False)
            assert r['prompt']==prompt
            a=r['attempts']
            assert 1<=len(a)<=(3 if mode=='repair' else 1)
            assert all(x['grade']['status'] in RUN_ERRORS for x in a[:-1])
            if mode=='repair' and a[-1]['grade']['status'] in RUN_ERRORS:
                assert len(a)==3
            count=Counter()
            target=exact(c)['posterior']
            for j,x in enumerate(a):
                raw=archive[x['called_at'],x['response']]
                assert raw['id'] not in seen and raw['model']=='glm-5.2'
                seen.add(raw['id'])
                body=raw['request']
                assert body['thinking']=={'type':'disabled'} and body['max_tokens']==16000
                assert body['messages'][:2]==[dict(role='system',content=system),dict(role='user',content=prompt)]
                assert len(body['messages'])==2+2*j and body['messages'][-1]['content']==x['input']
                u=raw['usage']
                assert u==x['usage'] and u['total_tokens']==u['prompt_tokens']+u['completion_tokens']
                value=(x['key'] or {}).get('value')
                ok=int(grade_value(target,value)['status']=='pass')
                usage=dict(input=u['prompt_tokens'],output=u['completion_tokens'],total=u['total_tokens'],
                           cached=(u.get('prompt_tokens_details') or {}).get('cached_tokens',0),cost=estimate(u))
                calls.append(dict(number=n,case=c['id'],source=source,method=method,attempt=j+1,
                                  status=x['grade']['status'],correct=ok,stop=x['stop_reason'],currency='CNY',**usage))
                count.update(usage)
                if j==0:
                    first=ok
                else:
                    count.update(repair_tokens=usage['total'],repair_cost=usage['cost'])
            assert first==r['first_attempt_correct'] and ok==r['final_correct']
            rows.append(dict(model=GLM,setting='Off',method=method,number=n,case=c['id'],source=source,
                position=c['position_id'],tier=c['difficulty'],target=target,prediction=value,
                first=first,correct=ok,first_status=a[0]['grade']['status'],status=a[-1]['grade']['status'],
                first_valid=int(a[0]['grade']['status'] not in RUN_ERRORS) if mode=='repair' else '',
                repaired=int(len(a)>1),repairs=len(a)-1,recovered=int(len(a)>1 and ok),
                repair_tokens=count['repair_tokens'],repair_cost=round(count['repair_cost'],9),
                currency='CNY',input=count['input'],output=count['output'],cached=count['cached'],
                total=count['total'],cost=round(count['cost'],9)))
    assert len(seen)==len(archive)==len(calls)
    assert Counter(x['source'] for x in rows)==dict(pilot=24,smoke=1,batch1=59,batch2=60)
    return rows,calls


def summary(rows):
    r=rows[0]
    d=dict(model=r['model'],method=r['method'],n=len(rows),currency=r['currency'])
    for k in ('first','correct','input','output','cached','total','cost','repairs','repaired','recovered','repair_tokens','repair_cost'):
        d[k]=round(sum(x[k] for x in rows),9)
    assert d['first']+d['recovered']==d['correct']
    d.update(accuracy=d['correct']/len(rows),avg_tokens=round(d['total']/len(rows),1),
             first_valid=sum(x['first_valid'] for x in rows) if r['method']==METHODS[1] else '')
    return d


def main():
    rows,calls=collect()
    groups=[dict(source=s,**summary([x for x in rows if x['source']==s])) for s in ('batch1','batch2','smoke')]
    with (ROOT/'results/terra_72/matched.csv').open() as f:
        for x in csv.DictReader(f):
            if x['setting']!='Off':
                continue
            data=dict(x,currency='USD',cost=float(x['usd']),repair_cost=float(x['repair_usd']),source='archive')
            for k in ('number','first','correct','input','output','cached','total','repairs','repaired','recovered','repair_tokens','first_valid'):
                if data[k]!='':
                    data[k]=int(data[k])
            rows.append({k:data[k] for k in rows[0]})
    totals=[]
    changes=[]
    tiers=[]
    for model in (GLM,*MODELS):
        both=[]
        for method in METHODS:
            group=[x for x in rows if x['method']==method and x['model']==model]
            assert len(group)==72
            for c,x in zip(CASES,group):
                assert x['case']==c['id'] and x['position']==c['position_id']
                assert abs(float(x['target'])-exact(c)['posterior'])<1e-9
            totals.append(summary(group))
            for tier in dict.fromkeys(x['tier'] for x in group):
                tiers.append(dict(tier=tier,**summary([x for x in group if x['tier']==tier])))
            # The shared helper uses cost ratios only. Each pair uses a single currency.
            both.append([dict(x,usd=x['cost'],repair_usd=x['repair_cost'],thinking=0) for x in group])
        changes.append(paired(*both))
    DEST.mkdir(exist_ok=True)
    write('attempts.csv',calls)
    write('cases.csv',rows[:144])
    write('matched.csv',rows)
    write('comparison.csv',totals)
    write('batches.csv',groups)
    write('paired.csv',changes)
    write('tiers.csv',tiers)
    lines=['# Liar’s Dice · Thinking Off · 72 matched questions','',
           'Each model answered each question once per method. Original WebPPL permits up to two repairs for execution or format errors. Valid numerical mistakes receive no feedback. First and final counts include all 72 trials.','',
           '| Model | Method | First | Final | Accuracy | Mean tokens | Estimated API cost |',
           '|---|---|---:|---:|---:|---:|---:|']
    for d in totals:
        lines.append('| {model} | {method} | {first} | {correct} | {accuracy:.1%} | {avg_tokens:,.1f} | {currency} {cost:.4f} |'.format(**d))
    lines += ['', '## Paired changes from Direct to final WebPPL','',
              '| Model | Change (pp) | 95% interval | WebPPL only correct | Direct only correct | Token change | Cost change |',
              '|---|---:|---:|---:|---:|---:|---:|']
    for d in changes:
        lines.append('| {model} | {delta_pp:+.1f} | [{low_pp:+.1f}, {high_pp:+.1f}] | {web_only} | {direct_only} | {token_change_pct:+.1f}% | {cost_change_pct:+.1f}% |'.format(**d))
    lines += ['', 'Intervals use 10,000 paired bootstrap samples of the 34 positions. Each sampled position retains all its questions. Intervals do not describe repeated generations.','',
              'GLM includes 24 pilot trials and one Direct smoke trial. [New batches](batches.csv) exclude those earlier trials. [Attempt records](attempts.csv) include repairs. [GLM case scores](cases.csv) and [all four models](matched.csv) use the [shared repair metrics](../../REPAIR_METRICS.md).','',
              'Estimated GLM charges use [BigModel rates](https://docs.bigmodel.cn/cn/guide/start/pricing) of CNY 8 per million uncached input tokens, 2 for cached input and 28 for output. The other models use [archived USD estimates](../terra_72/README.md). Compare percentage changes within models. Tokenizers vary across providers. No currency conversion, credits or local execution costs are included.']
    (DEST/'README.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':
    main()
