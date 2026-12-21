"""Offline four-model comparison and GLM usage audit. Requires local raw archives."""
import csv
from xml.etree import ElementTree as ET
from . import compare72, glm_off_report, glm_batch3_report
from .glm_final import ROOT, OUT, CASES, plan
from .glm_t14_report import direct
from .glm_off_report import GLM
from .protocol import grade_value

DEST=ROOT/'results/four_models_72'
MODELS=(*compare72.MODELS,GLM)
METHODS=compare72.METHODS


def write(name,rows):
    with (DEST/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def glm_rows():
    rows,off_calls=glm_off_report.collect()
    web,on_calls=glm_batch3_report.collect()
    for group,calls in [(rows,off_calls),(web,on_calls)]:
        stops={(x['case'],x.get('method',METHODS[1])):x['stop'] for x in calls}
        for r in group:
            r['stop']=stops[r['case'],r['method']]
            r.setdefault('thinking',0)
    selected=plan()
    with (ROOT/'results/glm_pilot/remaining_batches.csv').open() as f:
        batches={x['case']:'batch'+x['batch'] for x in csv.DictReader(f)
                 if x['thinking']=='On' and x['method']=='Direct'}
    seen=set()
    for n,c in enumerate(CASES,1):
        source=batches.get(c['id'],'pilot')
        r=direct(n,c,source,seen,OUT if c['id'] in selected else None)
        r.update(model=GLM,setting='On',position=c['position_id'],first_status=r['status'],
                 first_valid='',repaired=0,recovered=0,repair_cost=0,currency='CNY')
        rows.append(r)
    assert len(seen)==72
    return rows+web


def aggregate(group):
    r=group[0]
    d=dict(model=r['model'],setting=r['setting'],method=r['method'],n=len(group),currency=r['currency'])
    for k in ('first','correct','input','output','cached','thinking','total','cost','repairs',
              'repaired','recovered','repair_tokens','repair_cost'):
        d[k]=round(sum(x[k] for x in group),9)
    assert d['correct']==d['first']+d['recovered']
    d.update(accuracy=d['correct']/len(group),avg_tokens=round(d['total']/len(group),2),
             first_valid=sum(x['first_valid'] for x in group) if r['method']==METHODS[1] else '',
             truncated=sum(x['stop'] in ('length','max_tokens') for x in group),
             no_answer=sum(x['prediction'] is None for x in group))
    return d


def all_rows():
    rows=glm_rows()
    for model in compare72.MODELS:
        for x in compare72.collect(model):
            x.update(source='archive',currency='USD',cost=x.pop('usd'),repair_cost=x.pop('repair_usd'))
            rows.append(x)
    assert len(rows)==len({(x['model'],x['setting'],x['method'],x['case']) for x in rows})==1152
    for x in rows:
        c=CASES[x['number']-1]
        assert x['case']==c['id'] and x['position']==c['position_id'] and x['tier']==c['difficulty']
        assert x['total']==x['input']+x['output'] and 0<=x['thinking']<=x['output']
        assert (grade_value(x['target'],x['prediction'])['status']=='pass')==x['correct']
    return rows


def main():
    rows=all_rows()
    totals,tiers,pairs=[],[],[]
    for setting in ('Off','On'):
        for model in MODELS:
            both=[]
            for method in METHODS:
                group=[x for x in rows if (x['model'],x['setting'],x['method'])==(model,setting,method)]
                assert len(group)==72
                totals.append(aggregate(group))
                for tier in dict.fromkeys(x['tier'] for x in group):
                    tiers.append(dict(tier=tier,**aggregate([x for x in group if x['tier']==tier])))
                # Paired cost deltas are dimensionless. Both methods use the same currency.
                both.append([dict(x,usd=x['cost'],repair_usd=x['repair_cost']) for x in group])
            pairs.append(compare72.paired(*both))
    d=[r for r in rows if r['model']==GLM and r['setting']=='On' and r['method']=='Direct']
    batches=[dict(batch=b,**aggregate([r for r in d if r['source']==b]))
             for b in ('pilot','batch4','batch5','batch6','batch7','batch8','batch9')]
    DEST.mkdir(exist_ok=True)
    write('comparison.csv',totals)
    write('tiers.csv',tiers)
    write('paired.csv',pairs)
    write('glm_direct_batches.csv',batches)
    write('glm_direct_on.csv',d)
    write('matched.csv',rows)
    report(totals,pairs,batches)


def report(totals,pairs,batches):
    lines=['# Liar’s Dice · Four models on 72 matched questions','',
           'Each model answered each question once under each of four conditions. The 1,152 scored trials include all failed programs and missing answers. Extra repair calls count toward usage, not the question count.',
           '', '![Thinking On results](thinking_on.svg)','']
    for state in ('On','Off'):
        lines+=['## Thinking '+state,'',
                '| Model | Method | First | Final | Accuracy | Mean tokens | Total tokens | Estimated cost |',
                '|---|---|---:|---:|---:|---:|---:|---:|']
        for r in totals:
            if r['setting']==state:
                lines.append('| {model} | {method} | {first}/72 | {correct}/72 | {accuracy:.1%} | {avg_tokens:,.0f} | {total:,} | {currency} {cost:.4f} |'.format(**r))
        lines+=['','| WebPPL minus Direct | Accuracy change (pp) | 95% interval | Token change | Cost change |',
                '|---|---:|---:|---:|---:|']
        for r in pairs:
            if r['setting']==state:
                lines.append('| {model} | {delta_pp:+.1f} | [{low_pp:+.1f}, {high_pp:+.1f}] | {token_change_pct:+.1f}% | {cost_change_pct:+.1f}% |'.format(**r))
        lines+=['']
    lines+=['## GLM-5.2 · Thinking On Direct','',
            '| Source | Questions | Correct | Truncated | Tokens | CNY |','|---|---:|---:|---:|---:|---:|']
    for r in batches:
        lines.append('| {batch} | {n} | {correct} | {truncated} | {total:,} | {cost:.4f} |'.format(**r))
    lines+=['','## Reading the results','',
            'The answer tolerance is max(0.0005, 2% of the reference probability). Direct gets one generation. Original WebPPL allows up to two repairs after execution or format errors. The final score includes repairs. See the [shared definitions](../../REPAIR_METRICS.md).',
            '', 'Paired intervals use 10,000 bootstrap draws over 34 positions, retaining all related questions. They describe variation across game positions, not repeated calls. Tokenizers and thinking implementations vary by provider. Reasoning tokens are included in output.',
            '', 'Estimated charges use recorded tokens and cache hits. [BigModel](https://docs.bigmodel.cn/cn/guide/start/pricing) charges CNY 8, 2 and 28 per million uncached input, cached input and output tokens respectively. Other models use the [archived USD rates](../terra_72/README.md). No currency conversion, taxes, credits or local execution costs are included.',
            '', '[All trials](matched.csv) · [Summary](comparison.csv) · [Paired differences](paired.csv) · [Tier breakdown](tiers.csv) · [GLM Direct cases](glm_direct_on.csv) · [GLM Direct batches](glm_direct_batches.csv)']
    (DEST/'README.md').write_text('\n'.join(lines)+'\n')
    plot(totals)


def plot(totals):
    rows=[r for r in totals if r['setting']=='On']
    svg=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',width='1120',height='526',
                   viewBox='0 0 1120 526',style='font-family:Arial,Helvetica,sans-serif')
    def rect(x,y,w,h,color):
        ET.SubElement(svg,'rect',x=str(x),y=str(y),width=str(w),height=str(h),fill=color,rx='2')
    def label(x,y,text,size=15,bold=400,color='#183450'):
        ET.SubElement(svg,'text',x=str(x),y=str(y),fill=color,
                      style=f'font-size:{size}px;font-weight:{bold}').text=text
    rect(0,0,1120,526,'white')
    label(30,43,'Liar’s Dice   /   Thinking On',26,700)
    colors=['#4356b6','#007968']
    for j,m in enumerate(METHODS):
        label(802+100*j,42,'■  '+m,16,700,colors[j])
    for x,title in [(30,'MODEL'),(235,'FINAL ACCURACY'),(580,'MEAN TOKENS PER QUESTION'),(947,'COST FOR 72')]:
        label(x,94,title,14,700,'#486274')
    peak=max(r['avg_tokens'] for r in rows)
    for i,r in enumerate(rows):
        j=i%2
        top=110+85*(i//2)
        y=top+28+j*31
        if not j:
            if i%4==0:
                rect(16,top,1088,85,'#f1f6fa')
            label(30,top+48,r['model'],16,600)
        for x,w,v in [(235,r['accuracy']*255,f"{r['accuracy']:.1%}"),
                      (580,r['avg_tokens']/peak*275,f"{r['avg_tokens']:,.0f}")]:
            rect(x,y-8,w,15,colors[j])
            label(x+w+7,y+5,v,15,600,colors[j])
        label(947,y+5,f"{r['currency']} {r['cost']:.3f}",15,600,colors[j])
    label(30,482,'All 72 questions per method. Both bar scales start at zero. WebPPL includes eligible repairs.',15)
    label(30,505,'Token counts use each provider’s tokenizer. Estimated API costs use the original billing currency.',15)
    ET.ElementTree(svg).write(DEST/'thinking_on.svg',encoding='utf-8')


if __name__=='__main__':
    main()
