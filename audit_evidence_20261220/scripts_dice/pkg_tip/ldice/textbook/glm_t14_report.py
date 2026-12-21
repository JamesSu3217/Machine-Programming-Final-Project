"""Audit a GLM Thinking On Direct observation against its cached request."""
from .glm_t14 import OUT, PILOT, read, request, response_path
from .glm_report import estimate
from .protocol import grade_value
from ..oracle import exact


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
