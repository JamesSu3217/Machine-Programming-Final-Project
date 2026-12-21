import json, sys
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
P = {p['id']: p for p in json.load(open(R + r'\build_problems\problem_set\problems.json', encoding='utf-8'))}
for i in sys.argv[1:]:
    p = P[i]
    print('=====', i, p['tier'], p['category'], '| writer', p['writer'])
    print(p['description']); print('QUESTION:', p['question']); print('RETURN_SPEC:', p['return_spec']); print()
