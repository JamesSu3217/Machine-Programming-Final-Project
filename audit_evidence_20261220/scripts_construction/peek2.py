import json, sys, csv, collections, os, glob
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
BP = R + r'\build_problems'
calls = [json.loads(l) for l in open(BP + r'\logs\calls.jsonl', encoding='utf-8') if l.strip()]
print('calls', len(calls)); print(json.dumps(calls[0], ensure_ascii=False)[:800]); print(json.dumps(calls[-1], ensure_ascii=False)[:800])
print('keys', collections.Counter(k for c in calls for k in c))
ck = list(csv.DictReader(open(BP + r'\logs\check.csv', encoding='utf-8')))
print('check.csv rows', len(ck)); print(ck[0]); print(ck[-1])
d = R + r'\schemeB-pilot\results\e1'
print(open(d + r'\problem_set.txt').read())
f = sorted(glob.glob(d + r'\direct\claude\*.json'))[0]
j = json.load(open(f, encoding='utf-8'))
def show(o, ind=0, maxlen=200):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, (dict, list)) and len(json.dumps(v)) > maxlen:
                print(' '*ind + str(k) + ':'); show(v, ind+2)
            else: print(' '*ind + str(k) + ': ' + json.dumps(v, ensure_ascii=False)[:maxlen])
    elif isinstance(o, list):
        print(' '*ind + '[list len %d]' % len(o))
        if o: show(o[0], ind+2)
print(f); show(j)
f = sorted(glob.glob(d + r'\repair\claude\S71__*.json'))[0]
print(f); show(json.load(open(f, encoding='utf-8')))
