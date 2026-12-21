import json, collections, re
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
P = [p for p in json.load(open(R + r'\build_problems\problem_set\problems.json', encoding='utf-8')) if p['variant']=='main']
C = collections.Counter
norm = lambda s: re.sub(r'\s+', ' ', s.replace('\u2019', "'").replace('\u201c','"').replace('\u201d','"')).strip().lower()
q_in = [p['id'] for p in P if norm(p['question']) in norm(p['description'])]
print('question text contained verbatim in description:', len(q_in), 'of', len(P))
notin = [p for p in P if p['id'] not in q_in]
# for those not verbatim: does the description end with a question mark sentence?
endq = [p['id'] for p in notin if p['description'].rstrip().endswith('?')]
print('not verbatim but description ends with "?":', len(endq), ' neither:', [p['id'] for p in notin if p['id'] not in endq])
for p in notin[:4]:
    print('  ', p['id'], '| DESC END:', p['description'].rstrip()[-220:].replace('\n',' '), '| Q:', p['question'][:200])
stop = set('''object string strings boolean number integer array list value values true false otherwise where which with that this from each their there have will been does into than then them they what when whose according giving gives given keys entry entries field fields returns return returned result results named name names order pair pairs element elements length whether either none null also only same must should exactly between number numbers chosen choose chooses final first second third last next after before every other model outcome outcomes'''.split())
rows = []
for p in P:
    d = norm(p['description']); rs = p['return_spec']
    toks = set(t for t in re.findall(r"[a-z][a-z\-']{3,}", norm(rs))) - stop
    novel = sorted(t for t in toks if t not in d and t.rstrip('s') not in d)
    camel = re.findall(r'\b[a-z]+[A-Z][A-Za-z]*\b|\b\w+_\w+\b', rs)
    camel_novel = sorted(set(c for c in camel if c.lower() not in d))
    rows.append((p['id'], len(rs), novel, camel_novel))
print('return_spec length chars: min/median/max', min(r[1] for r in rows), sorted(r[1] for r in rows)[len(rows)//2], max(r[1] for r in rows))
print('specs with >=1 novel content word (not in description):', sum(1 for r in rows if r[2]), '; with novel identifiers:', sum(1 for r in rows if r[3]))
allnov = C(t for r in rows for t in r[2]); print('most common novel words:', allnov.most_common(60))
ret_type = C()
for p in P:
    rs = p['return_spec'].lower().lstrip()
    ret_type['object' if rs.startswith(('an object','object','{')) else 'boolean' if 'boolean' in rs[:25] or 'true if' in rs[:40] else 'string' if rs.startswith(('a string','the string','one of the strings','the value of','a str')) else 'number' if rs.startswith(('an integer','a number','the number','an int','a non')) else 'array' if rs.startswith(('an array','a list')) else 'other'] += 1
print('return type (rough, by opening words):', ret_type)
