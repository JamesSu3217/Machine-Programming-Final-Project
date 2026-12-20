"""Run grade offline before each fetch. Only fetch sends paid requests."""
import os, json, time, http.client, ssl, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from .deepseek_batch import tasks, save, response_path, Missing
from .experiment import ROOT, CONFIG, run_case
from ..config import load_local_config

OUT = ROOT/'runs/textbook/glm-pilot'
QUEUE = OUT/'pending.json'

def grade():
    pending = {}
    for name in ('glm-think','glm'):
        cfg = next(c.copy() for c in CONFIG['models'] if c['name']==name)
        cfg['enhanced']=False
        for case, mode in tasks('pilot'):
            tag = f"{name}_{case['id']}_{mode}"
            path = OUT/(tag+'.json')
            if path.exists():
                continue
            def cached(c,system,messages):
                body = dict(model=c['model'], max_tokens=c['max_tokens'],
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

def fetch(item, folder=OUT):
    name,body=item
    path=response_path(folder,body)
    if path.exists():
        return
    assert body['model']=='glm-5.2' and body['max_tokens'] in (16000,64000)
    ca=Path('/opt/homebrew/etc/ca-certificates/cert.pem')
    ctx=ssl.create_default_context(cafile=str(ca) if ca.exists() else None)
    conn=http.client.HTTPSConnection('open.bigmodel.cn',context=ctx,timeout=1800)
    start=time.monotonic()
    at=datetime.now().astimezone().isoformat(timespec='seconds')
    try:
        for retry in range(10):
            conn.request('POST','/api/paas/v4/chat/completions',json.dumps(body),
                     {'Content-Type':'application/json','Authorization':'Bearer '+os.environ['GLM_API_KEY'].strip()})
            resp=conn.getresponse()
            if resp.status!=429:
                break
            error=json.loads(resp.read()).get('error',{})
            if str(error.get('code')) not in ('1302','1305'):
                print(name,'HTTP 429',error.get('code'),flush=True)
                return
            time.sleep(min(5+retry*3,25))
        else:
            print(name,'rate limited',flush=True)
            return
        if resp.status!=200:
            print(name,'HTTP',resp.status,flush=True)
            return
        data=json.loads(resp.read())
    finally:
        conn.close()
    ch=data['choices'][0]
    save(path,dict(request=body,reasoning_present=bool(ch['message'].get('reasoning_content')),text=ch['message']['content'] or '',usage=data['usage'],stop_reason=ch['finish_reason'],
                   called_at=at,latency_s=round(time.monotonic()-start,3),model=data['model'],id=data['id']))
    print(name,data['usage']['total_tokens'],ch['finish_reason'],flush=True)

if __name__=='__main__':
    (OUT/'cache').mkdir(parents=True,exist_ok=True)
    if sys.argv[1:2]==['fetch']:
        load_local_config()
        todo=json.loads(QUEUE.read_text())
        if '--off' in sys.argv:
            todo={k:v for k,v in todo.items() if k.startswith('glm_')}
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(fetch,todo.items()))
    else:
        grade()
