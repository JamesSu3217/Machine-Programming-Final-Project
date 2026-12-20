"""GLM Thinking On Direct batches 4 and 5. Only fetch sends requests."""
import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from .glm_batch3 import ROOT, PILOT, CFG, fetch, save, tasks, run_case, response_path, load_local_config, prompt_for
from .compare72 import CASES, read

OUT=PILOT.parent/'glm-on-direct-t14'
TIERS=('T1','T2','T3','T4')


def request(case):
    system,prompt=prompt_for(case,'direct')
    return dict(model='glm-5.2',max_tokens=64000,
                messages=[dict(role='system',content=system),dict(role='user',content=prompt)],
                thinking=dict(type='enabled'))


def plan():
    with (ROOT/'results/glm_pilot/remaining_batches.csv').open() as f:
        selected=[r for r in csv.DictReader(f) if r['batch'] in ('4','5')]
    work={}
    pilot={c['id'] for c,m in tasks('pilot')}
    for r in selected:
        c=CASES[int(r['number'])-1]
        assert c['id']==r['case'] and c['difficulty']==r['tier'] and c['id'] not in pilot
        assert r['thinking']=='On' and r['method']=='Direct'
        assert r['tier'] in (TIERS[:2] if r['batch']=='4' else TIERS[2:])
        work[c['id']]=c
    assert len(work)==24 and set(work)=={c['id'] for c in CASES if c['difficulty'] in TIERS}-pilot
    return work


def main():
    work=plan()
    (OUT/'cache').mkdir(parents=True,exist_ok=True)
    if sys.argv[1:]==['fetch']:
        load_local_config()
        with ThreadPoolExecutor(10) as pool:
            list(pool.map(lambda c:fetch((c['id'],request(c)),OUT),reversed(list(work.values()))))
        return
    for tag,c in work.items():
        body=request(c)
        path=response_path(OUT,body)
        if not path.exists():
            continue
        raw=read(path)
        assert raw['request']==body and raw['model']==CFG['model']
        row=run_case(c,CFG,'direct',0,lambda *_:raw)
        save(OUT/f'glm-think_{tag}_direct.json',dict(row,settings=CFG))
    print(len(work),'planned,',len(list((OUT/'cache').glob('*.json'))),'cached')


if __name__=='__main__':
    main()
