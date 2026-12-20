"""Offline matched GLM T1–T4 report and a budget for the remaining Direct calls."""
import csv
from statistics import mean, median
from .glm_t14 import ROOT, OUT, PILOT, CASES, TIERS, read, request, response_path, plan
from .glm_report import estimate
from .protocol import grade_value
from ..oracle import exact

DEST=ROOT/'results/glm_on_t14'


def load(name):
    with (ROOT/'results'/name).open() as f:
        return list(csv.DictReader(f))


def write(name,rows):
    with (DEST/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def direct(n,c,source,seen,folder=None):
    folder=folder or (PILOT if source=='pilot' else OUT)
    body=request(c)
    raw=read(response_path(folder,body))
    row=read(folder/f"glm-think_{c['id']}_direct.json")
    assert raw['request']==body and raw['model']=='glm-5.2' and raw['id'] not in seen
    seen.add(raw['id'])
    assert row['n_calls']==1 and row['response']==raw['text'] and row['problem']==c['id']
    assert row['mode']=='direct' and row['thinking']=='on' and row['prompt']==body['messages'][1]['content']
    u=raw['usage']
    assert u==row['usage'] and u['total_tokens']==u['prompt_tokens']+u['completion_tokens']
    target=exact(c)['posterior']
    value=row['grade']['value']
    assert (grade_value(target,value)['status']=='pass')==row['final_correct']
    return dict(number=n,case=c['id'],tier=c['difficulty'],source=source,method='Direct',
                target=target,prediction=value,first=int(row['final_correct']),correct=int(row['final_correct']),
                status=row['grade']['status'],stop=raw['stop_reason'],input=u['prompt_tokens'],
                output=u['completion_tokens'],cached=u['prompt_tokens_details']['cached_tokens'],
                thinking=u['completion_tokens_details']['reasoning_tokens'],total=u['total_tokens'],
                repairs=0,repair_tokens=0,cost=estimate(u))


def summary(label,group):
    d=dict(group=label,method=group[0]['method'],n=len(group))
    for key in ('first','correct','input','output','cached','thinking','total','repairs','repair_tokens','cost'):
        d[key]=round(sum(r[key] for r in group),8)
    d.update(accuracy=d['correct']/len(group),avg_tokens=round(d['total']/len(group),2),
             truncated=sum(x['stop']=='length' for x in group))
    return d


def budget(rows):
    history=load('terra_72/matched.csv')
    history=[x for x in history if x['setting']=='On' and x['method']=='Direct']
    remaining=load('glm_pilot/remaining_batches.csv')
    advanced=[x for x in rows if x['tier'] not in TIERS]
    assert len(advanced)==6
    projections=[]
    for batch,tier in enumerate(('joint','nested','sensor','dual'),6):
        future=[x for x in remaining if int(x['batch'])==batch]
        assert all(x['tier']==tier and x['case'] not in {r['case'] for r in rows} for x in future)
        n=len(future)
        sample=[x for x in rows if x['tier']==tier]
        if sample:
            per_case=mean(x['cost'] for x in sample)
        else:
            # No GLM Joint trial yet. Scale observed T1–T4 output by each peer's
            # Joint to T1–T4 output ratio, then apply the generation cap.
            ratios=[]
            for m in sorted({x['model'] for x in history}):
                peer=[x for x in history if x['model']==m]
                ratios.append(mean(int(x['output']) for x in peer if x['tier']==tier)/
                              mean(int(x['output']) for x in peer if x['tier'] in TIERS))
            output=min(64000,median(ratios)*mean(x['output'] for x in rows if x['tier'] in TIERS))
            per_case=(28*output+8*mean(x['input'] for x in advanced))/1e6
        projections.append(dict(batch=batch,tier=tier,n=n,glm_tier_samples=len(sample),
                                estimate_cny=round(n*per_case,4),
                                cap_scenario_cny=round(n*(64000*28+1000*8)/1e6,4)))
    assert sum(x['n'] for x in projections)==36
    return projections


def main():
    work=plan()
    web={x['case']:x for x in load('glm_on_webppl_72/cases.csv')}
    stops={(x['case'],int(x['attempt'])):x['stop'] for x in load('glm_on_webppl_72/attempts.csv')}
    seen=set()
    rows=[]
    for n,c in enumerate(CASES,1):
        if c['id'] in work:
            source='batch4' if c['difficulty'] in TIERS[:2] else 'batch5'
        elif (PILOT/f"glm-think_{c['id']}_direct.json").exists():
            source='pilot'
        else:
            continue
        rows.append(direct(n,c,source,seen))
    assert len(rows)==36
    pairs=[]
    for d in rows:
        if d['tier'] not in TIERS:
            continue
        w=web[d['case']]
        assert w['setting']=='On' and w['method']=='Original WebPPL' and w['tier']==d['tier']
        assert abs(float(w['target'])-d['target'])<1e-9
        w['stop']=stops[d['case'],1+int(w['repairs'])]
        for key in ('first','correct','input','output','cached','thinking','total','repairs','repair_tokens'):
            w[key]=int(w[key])
        w['cost']=float(w['cost'])
        pairs.extend([d,{k:w[k] for k in d}])
    assert len(pairs)==60
    totals=[summary(tier,[x for x in pairs if x['method']==m and (x['tier']==tier or tier=='T1-T4')])
            for tier in ('T1-T4',*TIERS) for m in ('Direct','Original WebPPL')]
    batches=[summary(b,[x for x in pairs[::2] if x['source']==b]) for b in ('batch4','batch5','pilot')]
    DEST.mkdir(exist_ok=True)
    write('matched.csv',pairs)
    write('comparison.csv',totals)
    write('batches.csv',batches)
    write('remaining_budget.csv',budget(rows))
    print('Direct only, WebPPL only',sum(d['correct']>w['correct'] for d,w in zip(pairs[::2],pairs[1::2])),
          sum(w['correct']>d['correct'] for d,w in zip(pairs[::2],pairs[1::2])))


if __name__=='__main__':
    main()
