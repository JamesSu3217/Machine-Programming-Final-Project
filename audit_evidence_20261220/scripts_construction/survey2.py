import json, csv, collections
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
C = collections.Counter
for src in ['probmods2','problang','agentmodels','forestdb']:
    bl = [json.loads(l) for l in open(R + r'\survey\inventory\%s_blocks.jsonl' % src, encoding='utf-8') if l.strip()]
    print(src, 'blocks', len(bl), 'enum', dict(C(b['enum'] for b in bl)), 'rerun', dict(C(str(b.get('rerun'))[:30] for b in bl)))
