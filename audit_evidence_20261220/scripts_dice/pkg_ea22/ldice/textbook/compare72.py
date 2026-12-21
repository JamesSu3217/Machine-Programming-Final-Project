"""Offline three-model audit. Run python -m ldice.textbook.compare72."""
import csv
import json
import random
from collections import defaultdict
from datetime import datetime, timezone
from itertools import groupby

from .. import final24, extension48
from ..oracle import exact
from .experiment import ROOT, prompt_for
from .protocol import grade_value, RUN_ERRORS
from .openai_smoke import estimate

BASE = ROOT/'runs/textbook'
OUT = ROOT/'results/terra_72'
GPT, CLAUDE, DS = 'GPT-6.1 Terra', 'Claude Sonnet 5.5', 'DeepSeek V4.1 Flash'
MODELS = (GPT, CLAUDE, DS)
METHODS = ('Direct', 'Original WebPPL')
CASES = final24.candidates()+extension48.candidates()


def read(path):
    return json.loads(path.read_text())


def save(name, rows):
    with (OUT/name).open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def location(model, state, c, mode):
    suffix = c['id']+'_'+mode+'.json'
    if model == GPT:
        pilot = c['bank']=='extension48' and c['position_id'] in extension48.SCREEN
        return BASE/('terra-pilot' if pilot else 'terra-72')/(('gpt_' if state=='off' else 'gpt-think_')+suffix)
    folder = ('anthropic-sonnet55-'+('off' if state=='off' else 'thinking') if model==CLAUDE
              else 'deepseek-flash-'+state)
    return BASE/c['bank']/folder/suffix


def usage(model, u, at):
    if model == CLAUDE:
        assert not u['cache_creation_input_tokens']
        i, o, hit = u['input_tokens'], u['output_tokens'], u['cache_read_input_tokens']
        return i+hit, o, hit, u['output_tokens_details']['thinking_tokens'], (2*i+10*o+.10*hit)/1e6
    i, o = u['prompt_tokens'], u['completion_tokens']
    assert i+o == u['total_tokens']
    hit = u['prompt_tokens_details']['cached_tokens']
    if model == GPT:
        cost = estimate(u) + 0.25 * u['prompt_tokens_details'].get('cache_write_tokens', 0) / 1e6
    else:
        assert datetime.fromisoformat(at).astimezone(timezone.utc).weekday()>=5
        assert hit==u['prompt_cache_hit_tokens']
        cost = (.15*(i-hit)+.003*hit+.6*o)/1e6
    return i, o, hit, u.get('completion_tokens_details',{}).get('reasoning_tokens',0), cost


def collect(model):
    rows, seen, caches = [], set(), {}
    for state in ('off','on'):
        for mode, method in zip(('direct','repair'), METHODS):
            for n,c in enumerate(CASES,1):
                path = location(model,state,c,mode)
                r = read(path)
                folder = path.parent
                if folder not in caches:
                    records = [read(f) for f in (folder/'cache').glob('*.json')]
                    caches[folder] = {(x['called_at'],x['text']):x for x in records}
                assert r['prompt']==prompt_for(c,mode,False)[1] and r['problem']==c['id']
                assert r['thinking']==state and r['mode']==mode
                target = exact(c)['posterior']
                a = r['attempts']
                assert 1<=len(a)<=(1 if mode=='direct' else 3)
                assert all(x['grade']['status'] in RUN_ERRORS for x in a[:-1])
                counts = []
                for x in a:
                    if r.get('source')=='smoke' or (model==DS and n==1 and state=='off' and mode=='direct'):
                        data=r
                    else:
                        data=caches[folder][x['called_at'],x['response']]
                    rid = data.get('response_id') or data.get('id') or 'smoke'
                    assert rid not in seen
                    seen.add(rid)
                    if model==GPT:
                        assert data.get('model_id',data.get('model'))=='gpt-6.1-terra'
                        assert data['usage']==x['usage']
                    counts.append(usage(model,data.get('api_usage',data['usage']),x['called_at']))
                i,o,h,t,usd=map(sum,zip(*counts))
                def value(x):
                    return (x['key'] or {}).get('value')
                first,correct=[int(grade_value(target,value(x))['status']=='pass') for x in (a[0],a[-1])]
                assert first==r['first_attempt_correct'] and correct==r['final_correct']
                rows.append(dict(model=model,setting=state.title(),method=method,number=n,case=c['id'],
                    position=c['position_id'],tier=c['difficulty'],target=target,prediction=value(a[-1]),
                    first=first,correct=correct,first_status=a[0]['grade']['status'],status=a[-1]['grade']['status'],
                    stop=a[-1]['stop_reason'],input=i,output=o,cached=h,thinking=t,total=i+o,usd=round(usd,9),
                    first_valid=int(a[0]['grade']['status'] not in RUN_ERRORS) if mode=='repair' else '',
                    repaired=int(len(a)>1),recovered=int(len(a)>1 and correct),repairs=len(a)-1,
                    repair_tokens=sum(x+y for x,y,*_ in counts[1:]),repair_usd=round(sum(z[-1] for z in counts[1:]),9)))
    assert len(rows)==288
    if model!=GPT:
        source = ROOT/'results'/('sonnet55_72' if model==CLAUDE else 'deepseek_72')/'cases.csv'
        with source.open() as f:
            old={(x['case'],x['setting'],x['method']):x for x in csv.DictReader(f)}
        for r in rows:
            prev=old[r['case'],r['setting'],r['method']]
            for k in ('input','output','total','first','correct','repairs'):
                assert int(prev[k])==r[k], (model,r['case'],k)
    return rows


def summarize(group):
    r=group[0]
    d=dict(model=r['model'],setting=r['setting'],method=r['method'],n=len(group))
    for k in ('first','correct','input','output','cached','thinking','total','usd','repairs',
              'repaired','recovered','repair_tokens','repair_usd'):
        d[k]=round(sum(x[k] for x in group),9)
    d.update(accuracy=d['correct']/len(group),avg_tokens=round(d['total']/len(group),2),
             first_valid=sum(x['first_valid'] for x in group) if r['method']==METHODS[1] else '')
    return d


def paired(direct,web):
    # Resample positions with replacement, retaining all questions in each position.
    clusters=defaultdict(list)
    for d,w in zip(direct,web):
        assert d['case']==w['case']
        clusters[d['position']].append(w['correct']-d['correct'])
    units=[(sum(items),len(items)) for items in clusters.values()]
    rng=random.Random(72)
    diffs=[]
    for _ in range(10000):
        changes,sizes=zip(*rng.choices(units,k=len(units)))
        diffs.append(100*sum(changes)/sum(sizes))
    diffs.sort()
    a,b=map(summarize,(direct,web))
    return dict(model=a['model'],setting=a['setting'],positions=len(units),
                delta_pp=round(100*(b['accuracy']-a['accuracy']),2),
                low_pp=round(diffs[250],2),high_pp=round(diffs[9749],2),
                web_only=sum(v.count(1) for v in clusters.values()),
                direct_only=sum(v.count(-1) for v in clusters.values()),
                token_change_pct=round(100*(b['total']/a['total']-1),2),
                cost_change_pct=round(100*(b['usd']/a['usd']-1),2))


def main():
    assert len({c['id'] for c in CASES})==72
    rows=[r for m in MODELS for r in collect(m)]
    totals,tiers,pairs=[],[],[]
    for _,batch in groupby(rows,lambda r:(r['model'],r['setting'])):
        direct,web=[list(g) for _,g in groupby(batch,lambda r:r['method'])]
        pairs.append(paired(direct,web))
        for group in (direct,web):
            totals.append(summarize(group))
            for tier in dict.fromkeys(x['tier'] for x in group):
                tiers.append(dict(tier=tier,**summarize([x for x in group if x['tier']==tier])))
    OUT.mkdir(exist_ok=True)
    save('cases.csv',[r for r in rows if r['model']==GPT])
    save('totals.csv',totals[:4])
    save('matched.csv',rows)
    save('comparison.csv',totals)
    save('paired.csv',pairs)
    save('tiers.csv',tiers)
    report(totals,pairs)


def report(totals,pairs):
    lines=['# Liar’s Dice · 72 matched questions',
           '', 'Each model answered the same 72 questions under each of four conditions. '
           'Each row includes any repairs. Token counts use each provider’s tokenizer. '
           'Reasoning tokens are already included in output. Costs exclude local execution, taxes and credits.',
           '', '| Model | Thinking | Method | First | Final | Accuracy | Input | Output | Mean tokens | USD |',
           '|---|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for x in totals:
        lines.append('| {model} | {setting} | {method} | {first} | {correct} | {accuracy:.1%} | {input:,} | {output:,} | {avg_tokens:,.0f} | {usd:.4f} |'.format(**x))
    lines.extend(['','## Paired changes from Direct to Original WebPPL','',
        'The 95% percentile intervals use 10,000 bootstrap draws over 34 positions. '
        'All questions sharing a position stay together. Changes use final answers. '
        'These intervals describe variation across positions, not repeated model calls.','',
        '| Model | Thinking | Accuracy change (pp) | 95% interval | WebPPL only correct | Direct only correct | Token change | Cost change |',
        '|---|---|---:|---:|---:|---:|---:|---:|'])
    for x in pairs:
        lines.append('| {model} | {setting} | {delta_pp:+.1f} | [{low_pp:+.1f}, {high_pp:+.1f}] | {web_only} | {direct_only} | {token_change_pct:+.1f}% | {cost_change_pct:+.1f}% |'.format(**x))
    lines.extend(['','## Protocol and pricing','',
        'The probability tolerance is max(0.0005, 0.02 × reference probability). '
        'Only WebPPL execution or format errors qualify for up to two repairs. '
        'A valid but incorrect probability ends the attempt. No enhanced prompt is included. '
        'Thinking follows each provider’s existing benchmark configuration. '
        'Terra uses none for Off and the model default for On. Its 48 pilot results and one matching smoke result are included once.',
        '', 'Estimated USD per million tokens, in uncached input / cached input / output order.',
        '', '- [OpenAI](https://developers.openai.com/api/docs/pricing) $1 / $0.05 / $5. Default cache writes cost $1.25 per million tokens.',
        '- [Anthropic](https://platform.claude.com/docs/en/about-claude/pricing) $2 / $0.10 / $10.',
        '- [DeepSeek](https://api-docs.deepseek.com/quick_start/pricing) $0.15 / $0.003 / $0.60. '
        'The API reported deepseek-flash. All recorded calls were on the weekend in UTC.',
        '', 'Rebuild offline from the liars-dice directory with ` .venv/bin/python -m ldice.textbook.compare72`. '
        'This requires the local response archives. The matched CSV contains all 864 scored observations.'])
    (OUT/'README.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':
    main()
