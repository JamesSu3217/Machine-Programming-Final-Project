import json, collections, os, glob, re
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
BP = R + r'\build_problems'; C = collections.Counter
P = {p['id']: p for p in json.load(open(BP + r'\problem_set\problems.json', encoding='utf-8'))}
V = {os.path.basename(f)[:-3]: open(f, encoding='utf-8').read() for f in glob.glob(BP + r'\verify\*.py')}
pat = re.compile(r'\bfloat\(|math\.exp|math\.log|math\.pow|math\.sqrt|\*\*\s*0\.\d|getcontext|Decimal|limit_denominator|erf|norm')
kinds = C(); per = {}
for k, v in sorted(V.items()):
    ms = set(pat.findall(v))
    if ms: per[k] = ms
    for m in ms: kinds[m] += 1
print('kinds', kinds)
mainids = [i for i,p in P.items() if p['variant']=='main']
fl_main = [k for k in per if k in mainids]
print('main problems whose verify uses float-ish ops:', len(fl_main), 'of 154; all165:', len(per))
print('no Fraction at all:', sorted(k for k, v in V.items() if 'Fraction' not in v))
for k in ['S01','S17','S43','S67','S57-2','S26']:
    lines = [l.strip() for l in V[k].splitlines() if pat.search(l)]
    print('---', k, '| docstring:', V[k].split('"""')[1][:300].replace('\n',' '))
    for l in lines[:6]: print('     ', l[:170])
