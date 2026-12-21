import json, sys, csv, collections, os, glob, hashlib
csv.field_size_limit(10**9)
R = r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook'
SEL = R + r'\bench\selection'; C = collections.Counter
sha = lambda p: hashlib.sha256(open(p,'rb').read()).hexdigest()
meta = json.load(open(R + r'\bench\logs\selection_meta.json', encoding='utf-8'))
print('pool sha match', sha(SEL + r'\pool.csv') == meta['pool_sha256'], 'review', sha(SEL + r'\review.csv') == meta['review_sha256'], 'elig', sha(SEL + r'\eligibility.csv') == meta['eligibility_sha256'])
pool = list(csv.DictReader(open(SEL + r'\pool.csv', encoding='utf-8')))
print('pool rows', len(pool), 'cols', list(pool[0].keys()))
print('pool by source', C(c['source'] for c in pool))
print('pool cand_id prefix', C(c['cand_id'].split(':')[0] if ':' in c['cand_id'] else c['cand_id'].split('-')[0] for c in pool))
print('auto_exclude nonempty', sum(1 for c in pool if c['auto_exclude']), C(c['source'] for c in pool if c['auto_exclude']))
gs = list(csv.DictReader(open(SEL + r'\gs_exercises.csv', encoding='utf-8')))
print('gs_exercises rows', len(gs))
review = {r['cand_id']: r for r in csv.DictReader(open(SEL + r'\review.csv', encoding='utf-8'))}
elig = {r['cand_id']: r for r in csv.DictReader(open(SEL + r'\eligibility.csv', encoding='utf-8'))}
print('review rows', len(review), 'elig rows', len(elig), C(r['verdict'].strip() for r in elig.values()))
cfg = json.load(open(SEL + r'\quotas.json', encoding='utf-8')); seed, quota = cfg['seed'], cfg['source_quota']
# independent re-implementation of the draw
for c in pool:
    r = review.get(c['cand_id'], {})
    c['group'] = r.get('group') or c['group']; c['category'] = r.get('category') or c['category']
    ex = (r.get('exclude') or '').strip()
    c['exclude'] = '' if ex.lower()=='keep' else (('review: '+ex) if ex else (('auto: '+c['auto_exclude']) if c['auto_exclude'] else ''))
def cell(c):
    q = quota.get(c['source']); return (c['source'], c['category']) if isinstance(q, dict) else (c['source'], None)
def cq(k):
    q = quota.get(k[0]); return q.get(k[1], 0) if isinstance(q, dict) else q
tg = {c['group'] for c in pool if c['source']!='forestdb' and not c['exclude']}
used, per = {}, C(); st = {}
order = sorted(pool, key=lambda c: hashlib.sha256(('%s:%s' % (seed, c['cand_id'])).encode()).hexdigest())
for c in order:
    if c['exclude']: s = 'excluded'
    elif c['source'] not in quota: s = 'skipped'
    elif c['group'] in used: s = 'skipped'
    elif c['source']=='forestdb' and c['group'] in tg: s = 'skipped'
    elif per[cell(c)] >= cq(cell(c)): s = 'reserve'
    else:
        used[c['group']] = c['cand_id']; per[cell(c)] += 1
        s = 'dropped' if elig.get(c['cand_id'], {}).get('verdict','').strip()=='drop' else 'selected'
    st[c['cand_id']] = s
print('my draw counts', C(st.values()), 'meta counts', meta['counts'])
log = list(csv.DictReader(open(R + r'\bench\logs\selection.csv', encoding='utf-8')))
print('selection.csv rows', len(log), C(e['status'] for e in log))
print('status identical to selection.csv:', all(st[e['cand_id']]==e['status'] for e in log))
mine = [c['cand_id'] for c in order if st[c['cand_id']]=='selected']
seeds = list(csv.DictReader(open(R + r'\bench\seeds\seeds.csv', encoding='utf-8')))
print('my selected == seeds.csv order:', mine == [s['cand_id'] for s in seeds])
drawn = [c for c in order if st[c['cand_id']] in ('selected','dropped')]
print('drawn', len(drawn), 'by source drawn/selected:', {s: (sum(1 for c in drawn if c['source']==s), sum(1 for c in drawn if c['source']==s and st[c['cand_id']]=='selected')) for s in sorted(set(c['source'] for c in drawn))})
print('drawn w/o eligibility row', [c['cand_id'] for c in drawn if c['cand_id'] not in elig])
print('non-excluded groups', len({c['group'] for c in pool if not c['exclude']}), 'non-excluded cands', sum(1 for c in pool if not c['exclude']))
# eligible population per cell vs quota: is it a real 'sample' or near-census?
grp_cell = collections.defaultdict(set)
for c in pool:
    if not c['exclude'] and c['source'] in quota and not (c['source']=='forestdb' and c['group'] in tg):
        grp_cell[cell(c)].add(c['group'])
for k in sorted(grp_cell, key=str): print('  cell', k, 'distinct groups available', len(grp_cell[k]), 'quota', cq(k), 'drawn', per[k])
# drop reasons sample
dr = [(c['cand_id'], elig[c['cand_id']]['reason'][:60]) for c in drawn if st[c['cand_id']]=='dropped']
print('dropped n', len(dr)); 
kw = C()
for cid, r in dr:
    kw['重复' if '重复' in r or '同' in r[:12] else 'other'] += 1
print(kw)
print('elig columns', list(next(iter(elig.values())).keys()))
import itertools
for cid, r in itertools.islice(dr, 12): print('   ', cid, '|', r)
# does any eligibility/review reason mention model performance?
import re
pat = re.compile(r'模型(做|答|表现)|准确率|accuracy|pilot 里.*(错|对)|0/6', re.I)
hits = [(k, v['reason'][:100]) for k, v in elig.items() if pat.search(v['reason'])]
print('elig reasons mentioning model performance:', hits)
hits2 = [(k, (v.get('note') or '')[:100]) for k, v in review.items() if pat.search((v.get('note') or '') + (v.get('exclude') or ''))]
print('review notes mentioning model performance:', hits2)
# survey numbers
for src in ['probmods2','problang','agentmodels','forestdb']:
    bl = [json.loads(l) for l in open(R + r'\survey\inventory\%s_blocks.jsonl' % src, encoding='utf-8') if l.strip()]
    fam = list(csv.DictReader(open(R + r'\survey\inventory\%s_families.csv' % src, encoding='utf-8')))
    print(src, 'blocks', len(bl), 'families.csv rows', len(fam), 'block keys', list(bl[0].keys())[:14])
