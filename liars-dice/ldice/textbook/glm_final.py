"""Direct GLM batches 6–9. Only fetch makes network requests."""
import csv
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from . import glm_t14 as early
from .glm_t14 import PILOT, ROOT, CASES, request, load_local_config, response_path, fetch, read, run_case, CFG, save

OUT=PILOT.parent/'glm-direct-6-9'


def plan():
    with (ROOT/'results/glm_pilot/remaining_batches.csv').open() as f:
        selected=[r for r in csv.DictReader(f) if r['batch'] in ('6','7','8','9')]
    assert Counter(r['batch'] for r in selected)=={'6':6,'7':10,'8':10,'9':10}
    work={}
    for r in selected:
        c=CASES[int(r['number'])-1]
        assert c['id']==r['case'] and r['method']=='Direct' and r['thinking']=='On'
        assert c['difficulty']==r['tier']==('joint','nested','sensor','dual')[int(r['batch'])-6]
        work[c['id']]=c
    prior={c['id'] for c in CASES if any(response_path(p,request(c)).exists() for p in (PILOT,early.OUT))}
    assert len(work)==36 and len(prior)==36 and not prior.intersection(work)
    return work


def send(c):
    try:
        fetch((c['id'],request(c)),OUT)
    except Exception as e:
        print(c['id'],type(e).__name__,flush=True)


def main():
    work=plan()
    (OUT/'cache').mkdir(parents=True,exist_ok=True)
    if sys.argv[1:]==['fetch']:
        load_local_config()
        with ThreadPoolExecutor(18) as pool:
            list(pool.map(send,reversed(list(work.values()))))
        return
    for tag,c in work.items():
        path=response_path(OUT,request(c))
        if path.exists():
            raw=read(path)
            assert raw['request']==request(c) and raw['model']==CFG['model']
            row=run_case(c,CFG,'direct',0,lambda *_:raw)
            save(OUT/f'glm-think_{tag}_direct.json',dict(row,settings=CFG))
    print(len(work),'planned,',len(list((OUT/'cache').glob('*.json'))),'cached')


if __name__=='__main__':
    main()
