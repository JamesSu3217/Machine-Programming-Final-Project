import json, collections, sys
sys.stdout.reconfigure(encoding='utf-8')
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
P = [p for p in json.load(open(R + r'\build_problems\problem_set\problems.json', encoding='utf-8')) if p['variant']=='main']
print('distinct family values among main:', len(set(p['family'] for p in P)), '| seeds:', len(set(p['seed'] for p in P)))
# description length by tier
import statistics
for t in ['T1','T2','T3','T4']:
    L = [len(p['description']) for p in P if p['tier']==t]; print(t, 'desc chars median', statistics.median(L), 'max', max(L))
# changes per facts (claimed avg 4.8, 2-9)
import glob, os
ch = [len(json.load(open(f, encoding='utf-8')).get('changes', [])) for f in glob.glob(R + r'\build_problems\facts\*.json')]
print('facts files', len(ch), 'changes mean %.2f min %d max %d' % (sum(ch)/len(ch), min(ch), max(ch)))
