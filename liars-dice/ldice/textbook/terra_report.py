"""Offline paired pilot report and cost projections."""
import csv
import json
from .terra_pilot import OUT, ROOT, tasks
from .openai_smoke import estimate
from .protocol import RUN_ERRORS
from ..oracle import exact

DEST = ROOT/'results/terra_pilot'
def write(name, rows):
    with (DEST/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)

def main():
    cases=[]
    totals=[]
    ids=set()
    for name in ('gpt','gpt-think'):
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
                         reasoning=sum(x['completion_tokens_details']['reasoning_tokens'] for x in u),
                         total=sum(x['total_tokens'] for x in u),repair_tokens=sum(x['total_tokens'] for x in u[1:]),
                         usd=round(sum(map(estimate,u)),9))
                group.append(row)
                cases.append(row)
            assert len(group)==12
            d=dict(setting=setting,method=method,n=len(group))
            for k in list(group[0])[8:]:
                d[k]=round(sum(x[k] for x in group),9)
            d['avg_tokens']=round(d['total']/12,2)
            d['first_valid']=sum(x['first_status'] not in RUN_ERRORS for x in group) if mode=='repair' else ''
            totals.append(d)
    assert len(ids)==12
    DEST.mkdir(exist_ok=True)
    write('cases.csv',cases)
    write('totals.csv',totals)
    cost=sum(d['usd'] for d in totals)
    projections=[]
    for model in ('linear','sonnet55','deepseek'):
        full=cost*6
        if model!='linear':
            with (ROOT/'results'/(model+'_72')/'cases.csv').open() as f:
                history=list(csv.DictReader(f))
            full=0
            for d in totals:
                rows=[x for x in history if x['setting']==d['setting'] and x['method']==d['method']]
                pilot=[x for x in rows if x['case'] in ids]
                assert len(rows)==72 and len(pilot)==12
                for key,rate in [('input',1),('output',5)]:
                    ratio=sum(int(x[key]) for x in rows)/sum(int(x[key]) for x in pilot)
                    full+=d[key]*rate*ratio/1e6
            full-=sum(d['cached'] for d in totals)*0.95/1e6
        projections.append(dict(reference=model,pilot_usd=round(cost,8),full_usd=round(full,6),
                                remaining_usd=round(full-cost,6)))
    write('projections.csv',projections)

if __name__=='__main__':
    main()
