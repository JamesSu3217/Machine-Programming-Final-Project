"""Offline replay of the 288 single-attempt Sonnet 5.5 baseline records."""
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ldice import final24, extension48
from ldice.textbook import protocol
from ldice.textbook.experiment import ROOT, run_case, prompt_for, MAX_TRIES
from ldice.oracle import exact

BASE = ROOT / 'runs/textbook'
REPORT = BASE / 'combined72/anthropic-sonnet55'
OUT = REPORT / 'repair-audit'


class NeedsRepair(Exception):
    pass


def prepare(cases):
    ids = set()
    with (REPORT/'cases.csv').open() as f:
        previous = list(csv.DictReader(f))
    assert len(previous) == 288
    for entry in previous:
        c = cases[int(entry['number'])-1]
        mode = 'repair' if entry['method']=='Original WebPPL' else 'direct'
        setting = entry['setting'].lower()
        folder = 'thinking' if setting == 'on' else 'off'
        p = BASE/c['bank']/('anthropic-sonnet55-'+folder)
        r = json.loads((p/(c['id']+'_'+mode+'.json')).read_text())
        cfg = r['settings']
        assert c['id'] == entry['case'] == r['problem']
        assert cfg['thinking'] == setting and not cfg.get('enhanced')
        assert r['n_calls'] == len(r['attempts']) == 1
        system, prompt = prompt_for(c, mode)
        body = dict(model=cfg['model'], system=system, messages=[dict(role='user', content=prompt)],
                    max_tokens=cfg['max_tokens'], **cfg['textbook_extra_body'])
        digest = sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
        raw = json.loads((p/'cache'/(digest+'.json')).read_text())
        assert raw['response_model'] == 'claude-sonnet-5-5' and raw['response_id'] not in ids
        ids.add(raw['response_id'])
        assert raw['text'] == r['attempts'][0]['response'] and prompt == r['prompt']
        assert raw['usage']['totalTokens'] == int(entry['total'])
        assert exact(c)['posterior'] == float(entry['target'])
        assert int(entry['first']) == r['first_attempt_correct']
        assert int(entry['correct']) == r['final_correct']
        yield c, mode, entry, r, raw


def replay(job):
    case, mode, prev, old, raw = job
    def cached(cfg, system, messages):
        if len(messages)>1:
            raise NeedsRepair
        return raw.copy()

    result = dict(number=int(prev['number']), case=case['id'], setting=prev['setting'],
                  method=prev['method'], stop_reason=raw['stop_reason'],
                  old_grade=old['grade']['status'], old_first=int(prev['first']),
                  old_final=int(prev['correct']), old_value=prev['prediction'],
                  original_tokens=int(prev['total']))
    try:
        new = run_case(case, old['settings'], mode, 0, cached)
    except NeedsRepair:
        # Capture the first diagnostic without sending any feedback to a provider.
        from ldice.textbook.experiment import evaluate
        _, grade, _ = evaluate(raw['text'], mode, exact(case)['posterior'])
        if grade['status'] not in protocol.RUN_ERRORS:
            raise RuntimeError('Inconsistent local replay. Check timeout conditions.')
        return dict(result, new_grade=grade['status'], new_first=0, new_final=None,
                    new_value=None, value_changed=None, score_changed=None, needs_repair=1)
    key = new.get('key', new['grade'])
    prior = float(prev['prediction']) if prev['prediction'] else None
    value = key['value']
    changed = (value!=prior if None in (value,prior) else abs(prior-value)>1e-9)
    return dict(result, new_grade=new['grade']['status'], new_first=int(new['first_attempt_correct']),
                new_final=int(new['final_correct']), new_value=value, value_changed=int(changed),
                score_changed=int(new['first_attempt_correct']!=result['old_first'] or
                                  new['final_correct']!=result['old_final']), needs_repair=0)


def main():
    assert MAX_TRIES == 3 and 'format_mismatch' in protocol.TRY_AGAIN
    jobs = list(prepare(final24.candidates()+extension48.candidates()))
    assert len(set((c['id'],m,e['setting']) for c,m,e,_,_ in jobs)) == 288
    jobs.sort(key=lambda j: j[3]['grade'].get('seconds',0),reverse=True)
    print('Verified all cache keys, prompts, targets and historical scores.',flush=True)
    rows = []
    with ThreadPoolExecutor(4) as pool:
        futures = [pool.submit(replay,j) for j in jobs]
        for future in as_completed(futures):
            row = future.result()
            rows.append(row)
            if len(rows)%24==0 or row['needs_repair']:
                print(len(rows), 'replayed,',sum(x['needs_repair'] for x in rows),'pending',flush=True)
    rows.sort(key=lambda x:(x['number'],x['setting'],x['method']))
    OUT.mkdir(exist_ok=True)
    pending = [r for r in rows if r['needs_repair']]
    with (OUT/'cases.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    (OUT/'pending.json').write_text(json.dumps(pending,indent=2)+'\n')
    lines=['# Sonnet 5.5 · Offline repair audit · 72 questions','',
           'Replayed the first cached response for each condition through the current grading and feedback logic. The audit reran the original WebPPL programs with a 60-second limit and rescored Direct responses. Enhanced prompts are outside this comparison. No model calls were made.','',
           '| Setting | Method | N | Original correct | Replayed first | Replayed final | Format errors | Pending repairs |',
           '|---|---|---:|---:|---:|---:|---:|---:|']
    for s in ('Off','On'):
        for m in ('Direct','Original WebPPL'):
            g=[r for r in rows if r['setting']==s and r['method']==m]
            assert len(g)==72
            n=sum(r['needs_repair'] for r in g)
            final=sum(r['new_final'] for r in g) if not n else 'Pending'
            lines.append(f"| {s} | {m} | {len(g)} | {sum(r['old_final'] for r in g)} | {sum(r['new_first'] for r in g)} | {final} | {sum(r['new_grade']=='format_mismatch' for r in g)} | {n} |")
    lines+=['',f"Pending repairs: {len(pending)}. Completed rows with changed scores: {sum(r['score_changed'] or 0 for r in rows)}. Changed probability values above 1e-9: {sum(r['value_changed'] or 0 for r in rows)}.",
            '', 'The first attempt and at most two repairs share one budget. Only execution and format failures trigger feedback. A wrong probability from a Boolean program is a scored answer. Direct responses remain outside the repair policy.', '',
            'Direct responses without an answer: '+', '.join(f"Q{r['number']} ({r['setting']}, {r['stop_reason']})" for r in rows if r['method']=='Direct' and r['new_value'] is None)+'.',
            '', '[Case audit](cases.csv) · [Pending cases](pending.json)']
    (OUT/'audit.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__=='__main__':
    main()
