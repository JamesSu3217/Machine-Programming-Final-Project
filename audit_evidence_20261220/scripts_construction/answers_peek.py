import json, csv, collections, os, glob
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
BP = R + r'\build_problems'; C = collections.Counter
A = {}
for f in sorted(glob.glob(BP + r'\answers\*.json')):
    A[os.path.basename(f)[:-5]] = json.load(open(f, encoding='utf-8'))
print('answers files', len(A))
a = A['S23']
def show(o, ind=0, maxlen=160):
    for k, v in o.items():
        if isinstance(v, dict) and len(json.dumps(v)) > maxlen and ind < 4:
            print(' '*ind + str(k) + ':'); show(v, ind+2)
        else: print(' '*ind + str(k) + ': ' + json.dumps(v, ensure_ascii=False)[:maxlen])
show(a)
print('top keys', C(k for a in A.values() for k in a))
