import json, csv, collections
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
C = collections.Counter
for src in ['probmods2','problang','agentmodels','forestdb']:
    bl = [json.loads(l) for l in open(R + r'\survey\inventory\%s_blocks.jsonl' % src, encoding='utf-8') if l.strip()]
    if src == 'probmods2':
        print('all keys', sorted(set(k for b in bl for k in b)))
        b = bl[40]; print({k: (str(v)[:100]) for k, v in b.items() if k != 'code'})
    cnt = C()
    for b in bl:
        for k in b:
            if k in ('exact_ok','enum_ok','class','status','category','verdict','exact','forced','asis','result_class','bucket'):
                cnt[(k, str(b[k])[:40])] += 1
    print(src, len(bl), sorted(cnt.items(), key=str)[:40])
