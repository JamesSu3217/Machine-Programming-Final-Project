"""Reproduce the paired analyses from the audited CSV snapshot. Python 3.11, numpy, matplotlib."""
import csv
from pathlib import Path
from collections import defaultdict
import numpy as np
out=Path(__file__).resolve().parent
data=out.parent/'audit_evidence_20261220/paper_repro_tip/data'
models=['Claude','GPT','DeepSeek','GLM']
settings=['Off','On']
def read(name):
    with (data/(name+'.csv')).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))
def write(name,rows):
    with (out/(name+'.csv')).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
pairs=defaultdict(dict)
tiers=defaultdict(set)
for task in ['textbook','dice','poker']:
    for r in read(task+'_trials'):
        model=next((m for m in models if r['model'].lower().startswith(m.lower())),None)
        if not model:continue
        if task=='textbook':
            suite='Textbook'
            cluster=r['seed']
            tiers[cluster].add(r['tier'])
        else:
            suite='Dice' if task=='dice' else ('River' if r['dataset']=='holdem-v1' else 'Two-street')
            cluster=r['position']
        key=suite,model,r['setting'],cluster,r.get('case',r['problem'] if task=='textbook' else ''),r.get('sample','0')
        method='D' if r['method']=='Direct' else 'W'
        assert method not in pairs[key]
        pairs[key][method]=r
assert len(pairs)==3960 and all(len(x)==2 for x in pairs.values())
assert sum(v=={'T3','T4'} for v in tiers.values())==36
groups=defaultdict(list)
for (s,m,z,c,q,i),v in pairs.items():
    d,w=v['D'],v['W']
    def valid(r):
        if s=='Textbook':return int(r['final_status'] in ['pass','wrong_answer'])
        if s=='Dice':return int(r['prediction']!='')
        return int(r['valid'])
    a,b,f=int(d['correct']),int(w['correct']),int(w.get('first',w.get('first_correct')))
    u,h=valid(d),valid(w)
    assert a<=u and f<=b<=h
    row=(c,a,f,b,u,h)
    keys=[s]
    changed='S05 S20 S20-2 S28-2 S34-2 S36 S36-2 S45-2 S57 S57-2 S68 S71 S71-2 S73 S73-2 S75-2'.split()
    if s=='Textbook' and q not in changed:keys.append('Textbook no16')
    if s=='Textbook' and tiers[c]=={'T3','T4'}:keys.append('Matched '+d['tier'])
    if s=='Dice':
        keys.append('Dice T1-T4' if d['tier'].startswith('T') else 'Dice composite')
        if int(d['number'])>=37:keys.append('Dice paired')
    for k in keys:
        for model in (m,'All'):groups[k,model,z].append(row)
    if s in ('River','Two-street'):
        for model in (m,'All'):
            groups[s+' decision',model,z].append((c,int(d['decision_correct'] or 0),-1,int(w['decision_correct'] or 0),u,h))
rng=np.random.default_rng(727)
def interval(by):
    sums=np.array([[sum(v),len(v)] for v in by.values()])
    boot=rng.multinomial(len(by),np.full(len(by),1/len(by)),size=10000)@sums
    return np.round(100*np.quantile(boot[:,0]/boot[:,1],[.025,.975]),2)
results=[]
for (s,m,z),rows in sorted(groups.items()):
    c,a,f,b,u,h=zip(*rows)
    a,f,b,u,h=map(np.array,(a,f,b,u,h))
    n=len(rows)
    by=defaultdict(list)
    for key,val in zip(c,b-a):by[key].append(val)
    lo,hi=interval(by)
    nums=dict(suite=s,model=m,thinking=z,n=n,clusters=len(by),direct=a.sum(),first=f.sum() if f.min()>=0 else '',final=b.sum(),
              web_only=((b==1)&(a==0)).sum(),direct_only=((a==1)&(b==0)).sum(),both=(a*b).sum(),neither=((1-a)*(1-b)).sum(),
              web_only_direct_missing=((1-u)*b).sum(),direct_only_web_missing=((1-h)*a).sum(),
              both_valid_n=(u*h).sum(),net_both_valid=((b-a)*u*h).sum(),delta_pp=round(100*(b-a).mean(),2),low=lo,high=hi)
    assert nums['final']-nums['direct']==nums['net_both_valid']+nums['web_only_direct_missing']-nums['direct_only_web_missing']
    results.append(nums)
write('paired',results)
contrasts=[]
for z in settings:
    for m in ['All']+models:
        for j,stage in enumerate(['Direct','First','Final','First minus Direct','Final minus Direct']):
            by=defaultdict(list)
            def ordered(tier):
                return sorted(groups['Matched '+tier,m,z],key=lambda r:r[0])
            for x,y in zip(ordered('T3'),ordered('T4')):
                assert x[0]==y[0]
                def score(r):return (r[1],r[2],r[3],r[2]-r[1],r[3]-r[1])[j]
                by[x[0]].append(score(y)-score(x))
            lo,hi=interval(by)
            contrasts.append(dict(model=m,thinking=z,metric=stage,T4_minus_T3_pp=round(100*np.mean(list(by.values())),2),low=lo,high=hi))
write('matched_scale',contrasts)
cons=[]
for s in ['Dice paired','Two-street','River']:
    for z in settings:
        for m in ['All']+models:
            g=defaultdict(list)
            for mm in models if m=='All' else [m]:
                for c,*r in groups[s,mm,z]:g[mm,c].append(r[:3])
            assert all(len(v)==(3 if s=='River' else 2) for v in g.values())
            a,f,b=np.min(list(g.values()),axis=1).sum(axis=0)
            cons.append(dict(suite=s,model=m,thinking=z,sets=len(g),direct=a,first=f,final=b))
write('complete_sets',cons)

main=[r for r in results if r['suite'] in ['Textbook','Dice','River','Two-street'] and r['model']!='All']
assert len(main)==32
for ref in read('gaps'):
    if ref['model'] in ['gemini','qwen']:continue
    r,=[a for a in main if a['model'].lower()==ref['model'] and a['thinking']==ref['setting'] and a['suite'].lower() in ref['task'].lower()]
    assert abs(float(r['delta_pp'])-float(ref['delta_pp']))<.011
# Visualize paired differences, keeping models separate.
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
plt.rcParams.update({'pdf.fonttype':42,'font.size':9,'text.color':'#172e43','axes.labelcolor':'#172e43'})
fig,axes=plt.subplots(1,2,figsize=(11,7.6))
fig.subplots_adjust(left=.196,right=.98,top=.84,bottom=.135,wspace=.15)
index={(r['suite'],r['model'],r['thinking']):r for r in results}
names=['Textbook','Dice','River','Two-street']
display=['Textbook','Liar’s Dice','Poker · River','Poker · Two-street']
for ax,z in zip(axes,settings):
    ax.set(xlim=(-105,105),ylim=(19.65,-.6),xticks=[-100,-50,0,50,100],yticks=[])
    ax.set_xticklabels(['−100','−50','0','+50','+100'])
    ax.set_title('Thinking '+z.lower(),fontsize=12,fontweight='bold',pad=10)
    for spine in ax.spines.values(): spine.set_visible(False)
    ax.tick_params(length=0,labelcolor='#40596d')
    for x in [-100,-50,0,50,100]:ax.axvline(x,color='#8195a4' if x==0 else '#d8e1e6',lw=1 if x==0 else .6,zorder=1)
    for j,s in enumerate(names):
        if j%2==1:ax.axhspan(j*5-.4,j*5+4.55,color='#f3f7fa',zorder=0)
        if z=='Off':
            ax.text(-203,j*5+.12,display[j],fontweight='bold',va='center',fontsize=10)
        for i,m in enumerate(models):
            r=index[s,m,z]
            y=5*j+1+i
            x0=100*(r['first']-r['direct'])/r['n']
            x1=r['delta_pp']
            if z=='Off':ax.text(-112,y,m,ha='right',va='center')
            ax.plot([x0,x1],[y,y],color='#708495',lw=1.6)
            ax.scatter(x0,y,s=55,facecolor='white',edgecolor='#374f65',linewidth=1.2,zorder=4)
            ax.scatter(x1,y,s=20,c='#007466',zorder=5)
            ax.text(x1+5,y,('0' if x1==0 else f'{x1:+.1f}'),ha='left',va='center',fontsize=8,color='#005e53',fontweight='bold')
fig.text(.026,.948,'How the WebPPL accuracy gap changes after execution feedback',fontsize=16,weight='bold')
fig.text(.026,.906,'Percentage points relative to one Direct response. Positive values favor WebPPL.',fontsize=10)
fig.legend(handles=[Line2D([],[],marker='o',color='#374f65',mfc='white',ls='',label='First attempt'),Line2D([],[],marker='o',color='#007466',ls='',label='Final score')],loc='upper right',bbox_to_anchor=(.984,.942),frameon=False,ncol=2)
fig.text(.026,.062,'Observations per model and setting: Textbook 362 (154 problems), Dice 72 (34 positions), River 45 (15 boards), Two-street 16 (8 boards).',fontsize=9)
fig.text(.026,.032,'Final scores include up to two repairs. Overlapping markers indicate equal scores. Two-street is exploratory. Scoring rules vary by task.',fontsize=9)
for ext in ['pdf','png']: fig.savefig(out/('workflow_gaps.'+ext),dpi=156)

