"""Run grade offline before each fetch. Only fetch sends paid requests."""
import os, json, time, http.client, ssl, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from .deepseek_batch import tasks, save, response_path, Missing
from .experiment import ROOT, CONFIG, run_case
from ..config import load_local_config

OUT = ROOT/'runs/textbook/terra-pilot'
FULL = '--full' in sys.argv
if FULL:
    OUT = OUT.parent/'terra-72'
QUEUE = OUT/'pending.json'

def grade():
    pending = {}
    for name in ('gpt-think','gpt'):
        cfg = next(c.copy() for c in CONFIG['models'] if c['name']==name)
        cfg.pop('profile')
        cfg.pop('region')
        cfg.update(provider='openai',enhanced=False)
        batches = ('remaining','original') if FULL else ('pilot',)
        for case, mode in (pair for batch in batches for pair in tasks(batch)):
            tag = f"{name}_{case['id']}_{mode}"
            path = OUT/(tag+'.json')
            if path.exists():
                continue
            if FULL and tag=='gpt_F24_T1_S1_nonadversarial_direct':
                smoke=OUT.parent/'openai-terra-smoke'/(case['id']+'.json')
                if smoke.exists():
                    r=json.loads(smoke.read_text())
                    from .experiment import prompt_for
                    assert r['prompt']==prompt_for(case,mode)[1] and r['model_id']==cfg['model'] and r['thinking']=='off'
                    save(path,dict(r,settings=cfg,source='smoke'))
                    continue
            def cached(c,system,messages):
                body = dict(model=c['model'], max_completion_tokens=c['max_tokens'],
                            messages=[dict(role='system',content=system),*messages],**c['textbook_extra_body'])
                f = response_path(OUT,body)
                if not f.exists():
                    pending[tag]=body
                    raise Missing
                return json.loads(f.read_text())
            try:
                row = run_case(case,cfg,mode,0,cached)
            except Missing:
                continue
            row['settings']=cfg
            save(path,row)
    save(QUEUE,pending)
    print('Pending',len(pending))

def fetch(item):
    name,body=item
    path=response_path(OUT,body)
    if path.exists():
        return
    assert body['model']=='gpt-6.1-terra' and body['max_completion_tokens'] in (16000,64000)
    ca=Path('/opt/homebrew/etc/ca-certificates/cert.pem')
    ctx=ssl.create_default_context(cafile=str(ca) if ca.exists() else None)
    conn=http.client.HTTPSConnection('api.openai.com',context=ctx,timeout=1800)
    start=time.monotonic()
    at=datetime.now().astimezone().isoformat(timespec='seconds')
    try:
        conn.request('POST','/v1/chat/completions',json.dumps(body),
                     {'Content-Type':'application/json','Authorization':'Bearer '+os.environ['OPENAI_API_KEY'].strip()})
        resp=conn.getresponse()
        if resp.status!=200:
            print(name,'HTTP',resp.status,flush=True)
            return
        data=json.loads(resp.read())
    finally:
        conn.close()
    ch=data['choices'][0]
    save(path,dict(text=ch['message']['content'] or '',usage=data['usage'],stop_reason=ch['finish_reason'],
                   called_at=at,latency_s=round(time.monotonic()-start,3),model=data['model'],id=data['id']))
    print(name,data['usage']['total_tokens'],ch['finish_reason'],flush=True)

if __name__=='__main__':
    (OUT/'cache').mkdir(parents=True,exist_ok=True)
    if sys.argv[1:2]==['fetch']:
        load_local_config()
        with ThreadPoolExecutor(12) as pool:
            list(pool.map(fetch,json.loads(QUEUE.read_text()).items()))
    else:
        grade()
