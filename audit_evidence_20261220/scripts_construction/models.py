import json, re
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
M = json.load(open(R + r'\pilot\models.json', encoding='utf-8'))
print(M['_comment'][:1500])
ms = M['models']
print(type(ms), len(ms))
it = ms.items() if isinstance(ms, dict) else [(m.get('name'), m) for m in ms]
for name, m in it:
    print(name, '|', {k: (str(v)[:90]) for k, v in m.items() if k not in ('_comment','note','notes')})
