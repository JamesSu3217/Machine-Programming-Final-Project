"""Local behavioral checks on archived WebPPL programs. No provider calls."""
import csv
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from hashlib import sha256

from report_sonnet55_72 import RUNS, ROOT, collect, final24, extension48, read
from ldice.prompts import reference_model
from ldice.textbook.grader import run_program, extract_code

OUT = ROOT / 'results/sonnet55_72'
CACHE = RUNS / 'combined72/anthropic-sonnet55/semantic-probes'
WEIGHTS = [(1, 2, 3, 4, 5, 7), (7, 4, 1, 5, 2, 3)]


def record(row):
    folder = 'off' if row['setting']=='Off' else 'thinking'
    bank = 'final24' if row['number'] <= 24 else 'extension48'
    mode = 'direct' if row['method']=='Direct' else 'repair'
    return read(RUNS/bank/('anthropic-sonnet55-'+folder)/(row['case']+'_'+mode+'.json'))


def transform(src, weights, face):
    ps = json.dumps([x/sum(weights) for x in weights])
    def draw(start):
        return 'categorical({vs:'+json.dumps(list(range(start, start+6)))+', ps:'+ps+'})'
    if 'randomInteger(6)' in src:
        return src.replace('randomInteger(6)', draw(0))
    if 'uniformDraw([1,2,3,4,5,6])' in src:
        return src.replace('uniformDraw([1,2,3,4,5,6])', draw(1))
    # Two compressed T4 solutions sample only whether each die matches the face.
    assert src.count('flip(1/6)') == 1
    return src.replace('flip(1/6)', f'flip({weights[face-1]}/{sum(weights)})')


def execute(src):
    path = CACHE/(sha256(src.encode()).hexdigest()+'.json')
    if path.exists():
        return read(path)
    result = run_program(src, timeout=180)
    if not result['ok']:
        raise RuntimeError(str(result)[:160])
    dist = result['dist']
    assert dist and set(dist) <= {'true','false'} and abs(sum(dist.values())-1)<1e-8
    value = dist.get('true',0.0)
    path.write_text(json.dumps(value))
    return value


def main():
    cases = final24.candidates()+extension48.candidates()
    CACHE.mkdir(exist_ok=True,parents=True)
    OUT.mkdir(exist_ok=True,parents=True)
    tasks = {}
    for r in collect():
        if r['method']=='Direct':
            continue
        n = r['number']
        c = cases[n-1]
        a = record(r)['attempts'][-1]
        assert a['code'] == extract_code(a['response'])
        for i,w in enumerate(WEIGHTS,1):
            for label,src in [('reference',reference_model(c)),(r['setting'],a['code'])]:
                tasks[n,i,label] = transform(src,w,c['face'])
    outputs = {}
    with ThreadPoolExecutor(4) as pool:
        futures = {pool.submit(execute,src):src for src in dict.fromkeys(tasks.values())}
        for i,f in enumerate(as_completed(futures),1):
            outputs[futures[f]] = f.result()
            if i%50==0:
                print(i, 'of', len(futures), 'unique programs checked',flush=True)
    rows=[]
    for (n,i,label),src in tasks.items():
        if label=='reference':
            continue
        ref = outputs[tasks[n,i,'reference']]
        pred = outputs[src]
        rows.append(dict(number=n,case=cases[n-1]['id'],setting=label,probe=i,
                         reference=ref,prediction=pred,absolute_error=abs(pred-ref),
                         passed=int(abs(pred-ref)<=1e-8),
                         source_hash=sha256(src.encode()).hexdigest()))
    assert len(rows)==288
    with (OUT/'probes.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print('Mismatches',sorted({(x['setting'],x['number']) for x in rows if not x['passed']}))


if __name__=='__main__':
    main()
