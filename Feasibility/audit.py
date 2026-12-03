"""Read-only audit of local source datasets; Python 3.11+, standard library only."""
from pathlib import Path
from collections import Counter
import csv, json, re, tomllib, hashlib, time
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'Datasets'
OUT = Path(__file__).resolve().parent / 'results'
CARD = re.compile(r'[2-9TJQKA][cdhs]')

def cards(s):
    return CARD.findall(s or '')

def key(row):
    hidden = {'', 'correct_decision'}
    if row.get('evaluation_at')=='Flop': hidden.update(('board_turn','board_river'))
    if row.get('evaluation_at')=='Turn': hidden.add('board_river')
    return tuple((k, v) for k, v in row.items() if k not in hidden)

def run():
    started = time.perf_counter()
    report = {'scope': 'All local PokerBench CSVs and test JSONs; all local PHH files; all 13 Tenhou XML files'}
    pb = {}
    test_keys = {}
    for stage, count in [('preflop','1k'),('postflop','10k')]:
        name = f'{stage}_{count}_test_set_game_scenario_information.csv'
        with (DATA/'PokerBench'/name).open(encoding='utf-8-sig', newline='') as f:
            rows = list(csv.DictReader(f))
        labels = Counter(r['correct_decision'].lower().split()[0] for r in rows)
        bad = []
        for i, r in enumerate(rows):
            visible = cards(r.get('holding', r.get('hero_holding')))
            if stage == 'postflop':
                street = r['evaluation_at']
                visible += cards(r['board_flop'])
                if street in ('Turn','River'): visible += cards(r['board_turn'])
                if street == 'River': visible += cards(r['board_river'])
                expected = {'Flop':5,'Turn':6,'River':7}[street]
            else: expected = 2
            if len(visible) != expected or len(set(visible)) != expected: bad.append(i)
        keys = [key(r) for r in rows]
        test_keys[stage] = set(keys)
        by_key = {}
        for r,k in zip(rows,keys): by_key.setdefault(k,set()).add(r['correct_decision'])
        js = json.loads((DATA/'PokerBench'/f'{stage}_{count}_test_set_prompt_and_label.json').read_text(encoding='utf-8'))
        pb[stage+'_test'] = {
            'rows':len(rows),'json_rows':len(js),'columns':list(rows[0]),
            'action_counts':dict(labels),'street_counts':dict(Counter(r.get('evaluation_at','Preflop') for r in rows)),
            'invalid_visible_card_rows':bad,'duplicate_input_rows':len(keys)-len(set(keys)),
            'input_groups_with_conflicting_labels':sum(len(x)>1 for x in by_key.values()),
            'positional_csv_json_label_differences_not_quality_errors':sum(r['correct_decision'].strip().lower()!=j['output'].strip().lower() for r,j in zip(rows,js)),
            'alignment_warning':'CSV and JSON rows must not be zipped by position. Differences alone do not establish incorrect labels. Preflop raise labels also use different text formats.',
            'first_json_example':js[0],
            'first_example':rows[0],
            'future_board_fields_on_earlier_streets':sum(bool(r.get('board_river')) and r.get('evaluation_at')!='River' for r in rows) if stage=='postflop' else 0}
    for stage,count in [('preflop','60k'),('postflop','500k')]:
        n = overlap = 0
        with (DATA/'PokerBench'/f'{stage}_{count}_train_set_game_scenario_information.csv').open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                n += 1
                overlap += key(r) in test_keys[stage]
        pb[stage+'_train'] = {'rows':n,'rows_matching_test_input_exactly':overlap}
    report['pokerbench'] = pb
    print('PokerBench audit complete',flush=True)
    phh = {'files':0,'variants':Counter(),'groups':Counter(),'parse_errors':[], 'pluribus':Counter()}
    for path in sorted((DATA/'phh-dataset'/'data').rglob('*.phh')):
        phh['files'] += 1
        try: h = tomllib.loads(path.read_text(encoding='utf-8'))
        except Exception as e:
            phh['parse_errors'].append({'file':str(path.relative_to(DATA)),'error':str(e)}); continue
        phh['variants'][h['variant']] += 1
        group = path.relative_to(DATA/'phh-dataset'/'data').parts[0]
        phh['groups'][group] += 1
        if group=='pluribus':
            actions = h['actions']; dealt = [a for a in actions if a.startswith('d dh ')]
            boards = [a.split()[-1] for a in actions if a.startswith('d db ')]
            phh['pluribus']['hands'] += 1
            phh['pluribus']['complete_hole_cards'] += len(dealt)==len(h['starting_stacks']) and all(len(cards(a.split()[-1]))==2 for a in dealt)
            phh['pluribus']['reached_river'] += sum(len(cards(b)) for b in boards)==5
            phh['pluribus']['unknown_card_marker'] += any('?' in a for a in actions)
    report['phh'] = phh
    print('PHH audit complete',flush=True)
    ten = {'files':0,'modes':Counter(),'events':Counter(),'initial_deals_checked':0,'invalid_initial_deals':[],'sha256_mismatches':[]}
    manifest = json.loads((DATA/'Tenhou'/'manifest.json').read_text(encoding='utf-8-sig'))
    for m in manifest:
        p = DATA/'Tenhou'/m['file']; data=p.read_bytes(); root=ET.fromstring(data)
        ten['files'] += 1
        if hashlib.sha256(data).hexdigest().lower()!=m['sha256'].lower(): ten['sha256_mismatches'].append(m['replay_id'])
        mode = int(root.find('GO').attrib['type']); ten['modes'][str(mode)] += 1
        for e in root:
            if e.tag in ('INIT','AGARI','RYUUKYOKU','REACH','N'): ten['events'][e.tag] += 1
            if e.tag=='INIT':
                hands = [int(t) for i in range(3 if mode & 16 else 4) for t in e.attrib['hai'+str(i)].split(',')]
                dora = int(e.attrib['seed'].split(',')[-1]); tiles=hands+[dora]
                ten['initial_deals_checked'] += 1
                if len(set(tiles))!=len(tiles) or any(t<0 or t>=136 for t in tiles): ten['invalid_initial_deals'].append(m['replay_id'])
    report['tenhou'] = ten
    report['audit_seconds']=round(time.perf_counter()-started,3)
    OUT.mkdir(exist_ok=True)
    (OUT/'dataset_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=True,indent=2))

if __name__=='__main__': run()
