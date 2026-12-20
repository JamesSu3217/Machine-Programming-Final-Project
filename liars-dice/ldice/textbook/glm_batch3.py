"""Only fetch makes API calls. Run offline grading between fetch rounds."""
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from .glm_pilot import OUT as PILOT, ROOT, CONFIG, fetch, load_local_config, response_path, save, tasks, Missing, run_case
from .experiment import prompt_for

OUT = PILOT.parent/'glm-on-webppl-72'
QUEUE = OUT/'pending.json'
CFG = dict(next(c for c in CONFIG['models'] if c['name']=='glm-think'), enhanced=False)


def plan():
    with (ROOT/'results/glm_pilot/remaining_batches.csv').open() as f:
        batch = [(x['case'],x['method']) for x in csv.DictReader(f) if x['batch']=='3' and x['thinking']=='On']
    work = {(c['id'],'Original WebPPL'):(c,mode)
            for b in ('remaining','original') for c,mode in tasks(b) if mode=='repair'}
    pilot={c['id'] for c,m in tasks('pilot')}
    assert set(batch)==set(work) and len(batch)==60
    assert len(pilot)==12 and not any(cid in pilot for cid,_ in work)
    return {f"glm-think_{c['id']}_{m}":(c,m) for c,m in reversed(list(work.values()))}


def grade():
    pending={}
    for tag,(case,mode) in plan().items():
        dest=OUT/(tag+'.json')
        if dest.exists():
            continue
        def cached(c,system,messages):
            body=dict(model=c['model'],max_tokens=c['max_tokens'],
                      messages=[dict(role='system',content=system),*messages],**c['textbook_extra_body'])
            path=response_path(OUT,body)
            if not path.exists():
                pending[tag]=body
                raise Missing
            return json.loads(path.read_text())
        try:
            row=run_case(case,CFG,mode,0,cached)
        except Missing:
            continue
        save(dest,dict(row,settings=CFG))
    save(QUEUE,pending)
    print('Pending',len(pending),'including',sum(len(b['messages'])>2 for b in pending.values()),'repairs')


def send():
    work=plan()
    todo=json.loads(QUEUE.read_text())
    if "--repairs" in sys.argv:
        todo={k:b for k,b in todo.items() if len(b["messages"])>2}
    for tag,b in todo.items():
        c,m=work[tag]
        system,prompt=prompt_for(c,m)
        assert b['model']=='glm-5.2' and b['thinking']=={'type':'enabled'} and b['max_tokens']==64000
        assert b['messages'][:2]==[dict(role='system',content=system),dict(role='user',content=prompt)]
        assert len(b['messages']) in (2,4,6)
    load_local_config()
    with ThreadPoolExecutor(10) as pool:
        list(pool.map(lambda item: fetch(item,OUT),todo.items()))


if __name__=='__main__':
    (OUT/'cache').mkdir(parents=True,exist_ok=True)
    if sys.argv[1:2]==['fetch']:
        send()
    else:
        grade()
