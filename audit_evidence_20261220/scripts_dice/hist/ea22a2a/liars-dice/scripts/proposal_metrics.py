"""Recompute the 72-case proposal metrics from local records and probe results."""
import csv
import re
from collections import Counter, defaultdict
from math import isclose
from statistics import mean, median, quantiles

from probe_sonnet55 import OUT, record, execute, CACHE
from report_sonnet55_72 import collect, groups, final24, extension48, LEVELS
from ldice.scoring import score


def diagnose(r, c, src):
    """Test one targeted edit for each reviewed WebPPL failure in this frozen run."""
    if r['policy']=='private_hand':
        hand = re.search(r'var (\w+) = repeat\(',src)[1]
        count = 'var bidCount = filter(function(d){return d === %d;}, %s).length;\n' % (c['face'],hand)
        edited = re.sub(r'var p(?:Bid|Emit) = .*?;',lambda m: count+re.sub(
            r'\b(?:myK|K)\b','bidCount',m[0]),src)
        cause = 'modeling_bidder_hand'
    elif r['number']==21:
        edited = src.replace('repeat(2,','repeat(4,')
        cause = 'modeling_dice_count'
    elif r['number']==25:
        edited = re.sub(r'var distinct = .*?=== 0;', 'var distinct = _.uniq(hidden).length === 4;',src,flags=re.S)
        cause = 'implementation_distinct_test'
    else:
        raise ValueError(r['case'])
    assert edited != src
    check = execute(edited)
    assert abs(check-r['target']) <= 1e-8
    return cause,check


def load_rows():
    probes = defaultdict(dict)
    with (OUT/'probes.csv').open() as f:
        for x in csv.DictReader(f):
            probes[x['case'],x['setting']][int(x['probe'])]=int(x['passed'])
    assert len(probes)==144
    cases = final24.candidates()+extension48.candidates()
    rows = collect()
    common = {r['case'] for r in rows} - {r['case'] for r in rows if r['no_answer']}
    CACHE.mkdir(parents=True,exist_ok=True)
    for r in rows:
        rec = record(r)
        assert rec['n_calls']==1
        web = r['method']!='Direct'
        a = rec['attempts'][0]
        t = a['latency_s']
        runtime = a['grade']['seconds'] if web else None
        assert t>0 and (not web or runtime>0)
        p,q = r['target'],r['prediction']
        metrics = score(q,p) if q is not None else None
        assert metrics==rec['game_metrics']
        if metrics:
            tv = (abs(p-q)+abs((1-p)-(1-q)))/2
            reward = 2*p-1 if q>=.5 else 1-2*p
            assert isclose(tv,metrics['bernoulli_tvd'],abs_tol=1e-12)
            assert isclose(abs(2*p-1)-reward,metrics['regret'],abs_tol=1e-12)
        diagnostic = semantic = passed = execution = None
        cause = 'pass' if r['correct'] else ('missing_'+r['stop_reason'] if q is None else 'direct_numeric_miss')
        if web:
            execution = int(a['grade']['status'] in ('pass','wrong_distribution','format_mismatch'))
            checks = probes[r['case'],r['setting']]
            assert set(checks)=={1,2}
            passed = sum(checks.values())
            semantic = int(passed==2 and q is not None and abs(q-p)<=1e-8)
            if not r['correct']:
                cause,diagnostic = diagnose(r,cases[r['number']-1],a['code'])
        r.update(common=int(r['case'] in common), valid=int(q is not None), execution=execution,
                 tvd=metrics['bernoulli_tvd'] if metrics else None,
                 strict_pass=int(bool(metrics and metrics['numeric_pass'])),
                 decision=metrics['action'] if metrics else None,
                 optimal='accept' if p>=.5 else 'challenge',
                 decision_correct=int(bool(metrics and metrics['decision_correct'])),
                 regret=metrics['regret'] if metrics else None,
                 api_s=t,webppl_s=runtime,combined_s=t+(runtime or 0),
                 probes_passed=passed,semantic_proxy=semantic,classification=cause,
                 diagnostic_only_value=diagnostic)
    return rows


def aggregate(g):
    def values(k):
        return [r[k] for r in g if r[k] is not None]
    def avg(k):
        v=values(k)
        return mean(v) if v else None
    n=len(g)
    t={k:sum(values(k)) for k in ('valid','first','correct','strict_pass','decision_correct',
                                  'input','output','thinking','total','repairs','refusals','truncated')}
    return dict(setting=g[0]['setting'],method=g[0]['method'],n=n,**t,
                execution_rate=avg('execution'),valid_rate=t['valid']/n,first_accuracy=t['first']/n,
                final_accuracy=t['correct']/n,strict_accuracy=t['strict_pass']/n,
                mean_tvd=avg('tvd'),semantic_proxy_rate=avg('semantic_proxy'),
                decision_accuracy=t['decision_correct']/n,mean_regret=avg('regret'),
                mean_tokens=avg('total'),mean_api_s=avg('api_s'),mean_webppl_s=avg('webppl_s'),
                mean_combined_s=avg('combined_s'),median_combined_s=median(values('combined_s')),
                p95_combined_s=quantiles(values('combined_s'),n=100,method='inclusive')[94])


def export(name,rows):
    with (OUT/(name+'.csv')).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def main():
    rows=load_rows()
    export('cases',rows)
    export('failures',[r for r in rows if not r['correct']])
    totals=[aggregate(g) for g in groups(rows)]
    export('totals',totals)
    common=[aggregate(g) for g in groups([r for r in rows if r['common']])]
    export('matched',common)
    breakdown=[]
    for key,labels in [('tier',LEVELS),('cohort',['Final 24','Pilot 12','Remaining 36']),
                       ('policy',sorted({r['policy'] for r in rows}))]:
        for label in labels:
            for g in groups([r for r in rows if r[key]==label]):
                breakdown.append(dict(group=key,label=label,**aggregate(g)))
    export('breakdown',breakdown)
    write_report(totals,common,breakdown,rows)
    for t,c,g in zip(totals,common,groups(rows)):
        print(t)
        print('common',c['n'],c['mean_tvd'],c['mean_regret'],c['decision_accuracy'])
        print(Counter(r['classification'] for r in g))
    print('Probe failures on accurate cases',[(r['setting'],r['number']) for r in rows
          if r['correct'] and r['semantic_proxy']==0])


def write_report(totals,common,breakdown,rows):
    def percent(v):
        return '—' if v is None else f'{v:.1%}'

    lines=['# Claude Sonnet 5.5 · Proposal metrics',
           '', 'Liar’s Dice · 72 questions · 34 positions · 288 archived Anthropic API calls',
           '', '[Definitions and interpretation](README.md) · [Case data](cases.csv) · [All group metrics](totals.csv) · [Failures](failures.csv)',
           '', '## All 72 questions',
           '', 'Accuracy uses all questions. TVD and regret use valid predictions. Lower TVD and regret are better.',
           '', '| Thinking | Method | Valid | First | Final | Accuracy | Mean TVD | Decision | Decision accuracy | Mean regret |',
           '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for t in totals:
        lines.append('| {setting} | {method} | {valid}/72 | {first}/72 | {correct}/72 | {final_accuracy:.1%} | {mean_tvd:.5f} | {decision_correct}/72 | {decision_accuracy:.1%} | {mean_regret:.5f} |'.format(**t))
    lines+=['','## Common questions','','These 70 questions have valid predictions in all four conditions. Q64 and Q65 are excluded from all four groups here. [Matched data](matched.csv)','','| Thinking | Method | Mean TVD | Decision accuracy | Mean regret |','|---|---|---:|---:|---:|']
    for t in common:
        lines.append('| {setting} | {method} | {mean_tvd:.5f} | {decision_accuracy:.1%} | {mean_regret:.5f} |'.format(**t))
    lines+=['','## WebPPL execution and semantic checks','','Each program must agree with the reference on the original question and both hidden-dice perturbations within 1e-8. This is an offline behavioral proxy. Direct has no program to test. [Probe data](probes.csv)','','| Thinking | Execution success | Both perturbations pass | All three checks pass | Proxy rate | Repairs |','|---|---:|---:|---:|---:|---:|']
    for g in groups(rows)[1::2]:
        t=aggregate(g)
        lines.append(f"| {t['setting']} | {sum(r['execution'] for r in g)}/72 | {sum(r['probes_passed']==2 for r in g)}/72 | {sum(r['semantic_proxy'] for r in g)}/72 | {percent(t['semantic_proxy_rate'])} | {t['repairs']} |")
    lines+=['','## Tokens and time','','Time is in seconds per question. Combined time adds API client latency and local program execution. Thinking tokens are included in output.','','| Thinking | Method | Input | Output | Thinking tokens | Total | Mean API | Mean WebPPL | Combined mean | Median | P95 |','|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for t in totals:
        local='—' if t['mean_webppl_s'] is None else f"{t['mean_webppl_s']:.2f}"
        lines.append('| {setting} | {method} | {input:,} | {output:,} | {thinking:,} | {total:,} | {mean_api_s:.2f} | {local} | {mean_combined_s:.2f} | {median_combined_s:.2f} | {p95_combined_s:.2f} |'.format(**t,local=local))
    lines+=['','## Error counts','','[Case classifications](failures.csv)','','| Error | Off Direct | Off WebPPL | On Direct | On WebPPL |','|---|---:|---:|---:|---:|']
    for label in sorted({r['classification'] for r in rows if not r['correct']}):
        lines.append('| '+label+' | '+' | '.join(str(sum(r['classification']==label for r in g)) for g in groups(rows))+' |')
    lines+=['','## By family','','Each cell gives mean TVD / decision accuracy / mean regret. [Breakdown by family, cohort and policy](breakdown.csv)','','| Family | Off Direct | Off WebPPL | On Direct | On WebPPL |','|---|---:|---:|---:|---:|']
    for tier in LEVELS:
        lines.append('| '+tier+' | '+' | '.join('{mean_tvd:.4f} / {decision_accuracy:.1%} / {mean_regret:.4f}'.format(**t) for t in breakdown if t['group']=='tier' and t['label']==tier)+' |')
    (OUT/'metrics.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':
    main()
