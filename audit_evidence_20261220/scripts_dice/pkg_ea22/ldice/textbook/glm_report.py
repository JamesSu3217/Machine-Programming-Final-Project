"""Offline paired pilot report and cost projections."""
import csv
import json
from .glm_pilot import OUT, ROOT, tasks
from .glm_pilot import response_path
from .protocol import RUN_ERRORS
from ..oracle import exact

DEST = ROOT/'results/glm_pilot'
def estimate(u):
    hit = (u.get('prompt_tokens_details') or {}).get('cached_tokens',0)
    return (8*u['prompt_tokens']-6*hit+28*u['completion_tokens'])/1e6


def write(name, rows):
    with (DEST/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)

def main():
    archive={}
    for path in (OUT/'cache').glob('*.json'):
        record=json.loads(path.read_text())
        assert response_path(OUT,record['request'])==path and record['model']=='glm-5.2'
        archive[record['called_at'],record['text']]=record
    seen=set()
    cases=[]
    totals=[]
    ids=set()
    for name in ('glm','glm-think'):
        for mode in ('direct','repair'):
            group=[]
            for c,m in tasks('pilot'):
                if m!=mode:
                    continue
                ids.add(c['id'])
                r=json.loads((OUT/f"{name}_{c['id']}_{mode}.json").read_text())
                assert r['problem']==c['id'] and r['mode']==mode and not r['settings']['enhanced']
                a=r['attempts']
                assert len(a)<=(3 if m=='repair' else 1)
                assert all(x['grade']['status'] in RUN_ERRORS for x in a[:-1])
                for j,x in enumerate(a):
                    raw=archive[x['called_at'],x['response']]
                    assert raw['id'] not in seen and raw['usage']==x['usage']
                    seen.add(raw['id'])
                    req=raw['request']
                    assert req['messages'][1]['content']==r['prompt'] and len(req['messages'])==2+2*j
                    assert req['thinking']['type']==('enabled' if name=='glm-think' else 'disabled')
                u=[x['usage'] for x in a]
                assert all(x['prompt_tokens']+x['completion_tokens']==x['total_tokens'] for x in u)
                setting=r['thinking'].title()
                method='Direct' if mode=='direct' else 'Original WebPPL'
                row=dict(case=c['id'],setting=setting,method=method,target=exact(c)['posterior'],
                         prediction=(a[-1]['key'] or {}).get('value'),first_status=a[0]['grade']['status'],
                         final_status=a[-1]['grade']['status'],stop=a[-1]['stop_reason'],
                         first=int(r['first_attempt_correct']),correct=int(r['final_correct']),
                         repairs=len(a)-1,repaired=int(len(a)>1),recovered=int(len(a)>1 and r['final_correct']),
                         input=sum(x['prompt_tokens'] for x in u),output=sum(x['completion_tokens'] for x in u),
                         cached=sum(x['prompt_tokens_details']['cached_tokens'] for x in u),
                         reported_reasoning=sum(x.get('completion_tokens_details',{}).get('reasoning_tokens',0) for x in u),
                         total=sum(x['total_tokens'] for x in u),repair_tokens=sum(x['total_tokens'] for x in u[1:]),
                         cny=round(sum(map(estimate,u)),9))
                group.append(row)
                cases.append(row)
            assert len(group)==12
            d=dict(setting=setting,method=method,n=len(group))
            for k in list(group[0])[8:]:
                d[k]=round(sum(x[k] for x in group),9)
            d['avg_tokens']=round(d['total']/12,2)
            d['first_valid']=sum(x['first_status'] not in RUN_ERRORS for x in group) if mode=='repair' else ''
            totals.append(d)
    assert len(ids)==12 and len(seen)==len(archive)
    smoke=json.loads((OUT.parent/'glm-smoke/response.json').read_text())['data']['usage']
    prior=estimate(smoke)
    DEST.mkdir(exist_ok=True)
    write('cases.csv',cases)
    write('totals.csv',totals)
    cost=sum(d['cny'] for d in totals)
    projections=[]
    for model in ('linear','sonnet55','deepseek','terra'):
        full=cost*6
        if model!='linear':
            with (ROOT/'results'/(model+'_72')/'cases.csv').open() as f:
                history=list(csv.DictReader(f))
            full=0
            for d in totals:
                rows=[x for x in history if x['setting']==d['setting'] and x['method']==d['method']]
                pilot=[x for x in rows if x['case'] in ids]
                assert len(rows)==72 and len(pilot)==12
                for key,rate in [('input',8),('output',28)]:
                    ratio=sum(int(x[key]) for x in rows)/sum(int(x[key]) for x in pilot)
                    full+=d[key]*rate*ratio/1e6
            full-=sum(d['cached'] for d in totals)*6/1e6
        projections.append(dict(reference=model,pilot_cny=round(cost,8),full_cny=round(full,6),
                                smoke_cny=prior,remaining_cny=round(full-cost-prior,6)))
    write('projections.csv',projections)

if __name__=='__main__':
    main()
