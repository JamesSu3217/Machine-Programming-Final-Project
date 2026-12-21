"""Time-bounded DeepSeek requests. Grade cached answers separately offline."""
import argparse
import hashlib
import http.client
import json
import os
import ssl
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from .. import final24, extension48
from ..config import load_local_config
from .experiment import CONFIG, MODES, ROOT, run_case


def save(path, obj):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj, indent=2, allow_nan=False))
    tmp.replace(path)


def tasks(batch):
    for i,c in enumerate(final24.candidates()+extension48.candidates(),1):
        group = 'original' if i <= 24 else 'pilot' if c['position_id'] in extension48.SCREEN else 'remaining'
        if batch == group:
            for mode in MODES:
                yield c,mode


def response_path(folder, body):
    digest=hashlib.sha256(json.dumps(body,sort_keys=True).encode()).hexdigest()
    return folder/'cache'/(digest+'.json')


def fetch(body, deadline):
    key=os.environ['DEEPSEEK_API_KEY'].strip()
    ca=Path('/opt/homebrew/etc/ca-certificates/cert.pem')
    ctx=ssl.create_default_context(cafile=str(ca) if ca.exists() else None)
    left=deadline-time.time()
    if left<25:
        return None
    conn=http.client.HTTPSConnection('api.deepseek.com',context=ctx,timeout=min(left-5,600))
    start=time.monotonic()
    at=datetime.now().astimezone().isoformat(timespec='seconds')
    try:
        conn.request('POST','/chat/completions',body=json.dumps(body),
                     headers={'Content-Type':'application/json','Authorization':'Bearer '+key})
        resp=conn.getresponse()
        if resp.status!=200:
            print('HTTP',resp.status,flush=True)
            return None
        data=json.loads(resp.read())
    finally:
        conn.close()
    choice=data['choices'][0]
    msg=choice['message']
    u=data['usage']
    usage=dict(inputTokens=u['prompt_tokens'],outputTokens=u['completion_tokens'],totalTokens=u['total_tokens'])
    return dict(text=msg['content'],called_at=at,latency_s=round(time.monotonic()-start,3),
                usage=usage,stop_reason=choice['finish_reason'],api_usage=u,response_id=data['id'],
                response_model=data['model'],reasoning_block=bool(msg.get('reasoning_content')))


class Missing(Exception):
    pass


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['fetch','grade'])
    parser.add_argument('--batch',choices=['pilot','original','remaining'],default='pilot')
    parser.add_argument('--thinking',choices=['on','off'],default='off')
    parser.add_argument('--until',type=int)
    parser.add_argument('--jobs',type=int,choices=range(1,7),default=3)
    args=parser.parse_args()
    cfg=next(x for x in CONFIG['models'] if x['name'].startswith('deepseek') and x['thinking']==args.thinking)
    bank='final24' if args.batch=='original' else 'extension48'
    folder=ROOT/'runs/textbook'/bank/('deepseek-flash-'+args.thinking)
    (folder/'cache').mkdir(parents=True,exist_ok=True)
    queue=folder/(args.batch+'-pending.json')
    work=dict((c['id']+'_'+m,(c,m)) for c,m in tasks(args.batch))
    if args.action=='fetch':
        if not args.until:
            parser.error('Supply --until with a Unix deadline')
        load_local_config()
        todo=json.loads(queue.read_text())
        def send(item):
            name,body=item
            if name not in work or body['model']!='deepseek-flash' or body['thinking']!=cfg['textbook_extra_body']['thinking']:
                raise ValueError('Unexpected request')
            path=response_path(folder,body)
            if path.exists():
                return
            try:
                r=fetch(body,args.until)
            except Exception as exc:
                print(name,type(exc).__name__,flush=True)
                return
            if r:
                save(path,r)
                print(name,r['stop_reason'],r['usage']['totalTokens'],flush=True)
        with ThreadPoolExecutor(args.jobs) as pool:
            list(pool.map(send,todo.items()))
        return
    pending={}
    for name,(case,mode) in work.items():
        path=folder/(name+'.json')
        if path.exists():
            continue
        def cached(config,system,messages):
            body=dict(model=config['model'],max_tokens=config['max_tokens'],
                      messages=[dict(role='system',content=system)]+messages,**config['textbook_extra_body'])
            f=response_path(folder,body)
            if not f.exists():
                pending[name]=body
                raise Missing
            return json.loads(f.read_text())
        try:
            row=run_case(case,cfg,mode,0,cached)
        except Missing:
            continue
        row['settings']=cfg
        save(path,row)
        print(name,row['final_correct'],row['n_calls'],flush=True)
    save(queue,pending)
    print('Pending',len(pending))


if __name__=='__main__':
    main()
