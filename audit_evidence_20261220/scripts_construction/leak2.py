import json, re
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
P = [p for p in json.load(open(R + r'\build_problems\problem_set\problems.json', encoding='utf-8')) if p['variant']=='main']
for key in ['vegMinusDonut','predictWorkLastMinute','testQueryResponse','beliefState','stayWins','nextSupporters','comparisonClass','eventDuration','wantsToday','tooHigh']:
    for p in P:
        if key in p['return_spec'] and p['instance']==1:
            print(p['id'], p['tier'], '|', p['return_spec'][:330]); print('     Q:', p['question'][:200]); break
