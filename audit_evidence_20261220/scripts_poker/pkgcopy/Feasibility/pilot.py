"""Exact, explicitly simplified feasibility probes, not an LLM evaluation."""
from pathlib import Path
from collections import Counter
from itertools import combinations
from functools import lru_cache
from fractions import Fraction
import csv, json, time, xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent
DATA=HERE.parent/'Datasets'
OUT=HERE/'results'
RANKS='23456789TJQKA'
DECK=[r+s for r in RANKS for s in 'cdhs']

def splitcards(s): return [s[i:i+2] for i in range(0,len(s),2)]

def straight(rs):
    rs=set(rs)
    if 14 in rs: rs.add(1)
    return next((h for h in range(14,4,-1) if set(range(h-4,h+1))<=rs),0)

def rank5(cs):
    rs=[RANKS.index(c[0])+2 for c in cs]; counts=Counter(rs)
    groups=sorted(((n,r) for r,n in counts.items()),reverse=True)
    flush=len({c[1] for c in cs})==1; st=straight(rs)
    if flush and st: return (8,st)
    if groups[0][0]==4: return (7,groups[0][1],groups[1][1])
    if [n for n,r in groups]==[3,2]: return (6,groups[0][1],groups[1][1])
    if flush: return (5,*sorted(rs,reverse=True))
    if st: return (4,st)
    if groups[0][0]==3: return (3,groups[0][1],*sorted((r for r,n in counts.items() if n==1),reverse=True))
    pairs=sorted((r for r,n in counts.items() if n==2),reverse=True)
    if len(pairs)==2: return (2,*pairs,next(r for r,n in counts.items() if n==1))
    if pairs: return (1,pairs[0],*sorted((r for r,n in counts.items() if n==1),reverse=True))
    return (0,*sorted(rs,reverse=True))

def rank7(cs): return max(rank5(c) for c in combinations(cs,5))

def rank7_direct(cs):
    """Separate evaluator: rank seven cards directly, without five-card subsets."""
    counts=Counter(RANKS.index(c[0])+2 for c in cs)
    suited=[[RANKS.index(c[0])+2 for c in cs if c[1]==s] for s in 'cdhs']
    fl=next((sorted(x,reverse=True) for x in suited if len(x)>=5),[])
    if fl and straight(fl): return (8,straight(fl))
    quads=sorted((r for r,n in counts.items() if n==4),reverse=True)
    if quads: return (7,quads[0],max(r for r in counts if r!=quads[0]))
    trips=sorted((r for r,n in counts.items() if n>=3),reverse=True)
    if trips:
        partners=sorted((r for r,n in counts.items() if n>=2 and r!=trips[0]),reverse=True)
        if partners: return (6,trips[0],partners[0])
    if fl: return (5,*fl[:5])
    if straight(counts): return (4,straight(counts))
    if trips: return (3,trips[0],*sorted((r for r in counts if r!=trips[0]),reverse=True)[:2])
    pairs=sorted((r for r,n in counts.items() if n>=2),reverse=True)
    if len(pairs)>=2: return (2,*pairs[:2],max(r for r in counts if r not in pairs[:2]))
    if pairs: return (1,pairs[0],*sorted((r for r in counts if r!=pairs[0]),reverse=True)[:3])
    return (0,*sorted(counts,reverse=True)[:5])

def fjson(x): return {'fraction':str(x),'value':float(x)}

def poker_probes():
    rows=list(csv.DictReader((DATA/'PokerBench'/'postflop_10k_test_set_game_scenario_information.csv').open(encoding='utf-8-sig',newline='')))
    cases=[]; seen=set(); checked=0
    for rownum,r in enumerate(rows):
        if r['evaluation_at']!='River': continue
        hero=splitcards(r['holding']); board=splitcards(r['board_flop']+r['board_turn']+r['board_river'])
        if tuple(board) in seen: continue
        hr=rank7(hero+board)
        if hr!=rank7_direct(hero+board): raise AssertionError('Hero evaluator disagreement')
        pools={'win':[],'tie':[],'lose':[]}
        for opp in combinations([c for c in DECK if c not in hero+board],2):
            rank=rank7(list(opp)+board)
            assert rank==rank7_direct(list(opp)+board)
            checked+=1
            outcome='win' if hr>rank else 'lose' if hr<rank else 'tie'
            pools[outcome].append(list(opp))
        if len(pools['win'])<4 or len(pools['lose'])<4: continue
        # Deliberately constructed finite ranges, not estimates of real players.
        hypotheses=[{'cards':c,'outcome':k,'prior':'1/8','bet_likelihood':('4/5' if k=='lose' else '1/20')} for k in ('lose','win') for c in pools[k][:4]]
        baseid=f'poker_{len(seen)+1}'
        for policy,bluff in [('rare_bluff',Fraction(1,20)),('frequent_bluff',Fraction(3,5))]:
            hs=[dict(h,bet_likelihood=str(Fraction(4,5) if h['outcome']=='lose' else bluff)) for h in hypotheses]
            weights=[Fraction(h['prior'])*Fraction(h['bet_likelihood']) for h in hs]
            z=sum(weights); dist={k:sum(w for h,w in zip(hs,weights) if h['outcome']==k)/z for k in ('win','tie','lose')}
            # Independent count of equally likely prior x likelihood microstates.
            likelihood_counts=[int(Fraction(h['bet_likelihood'])*20) for h in hs]
            microstates=[h['outcome'] for h,n in zip(hs,likelihood_counts) for _ in range(n)]
            assert all(dist[k]==Fraction(microstates.count(k),len(microstates)) for k in dist)
            pot=100;bet=[50,40,60][len(seen)]
            ev=dist['win']*(pot+bet)+dist['tie']*Fraction(pot,2)-dist['lose']*bet
            case={'id':baseid+'_'+policy,'family':'poker_river_bayes','source':{'file':'PokerBench/postflop_10k_test_set_game_scenario_information.csv','row_zero_based':rownum},
                'hero_cards':hero,'board':board,'hypotheses':hs,'pot_before_bet':pot,'opponent_bet':bet,
                'assumptions':['Synthetic heads-up river decision using only source cards; source betting history and source label are not reused.','Exactly these eight opponent hands are possible with equal prior probability.','Bet likelihood is stipulated separately for each hand, not learned from logs.',f'Observe opponent betting {bet} into {pot}; choose call or fold; no rake, side pots or further betting.','Showdown outcomes are supplied helper data; this probe measures Bayesian modeling rather than implementing poker rules.'],
                'reference':{'distribution':{k:fjson(v) for k,v in dist.items()},'call_ev':fjson(ev),'fold_ev':fjson(Fraction(0)),'best_action':'call' if ev>0 else 'fold' if ev<0 else 'either'},
                'prompt':f'Heads-up river. Hero {" ".join(hero)}; board {" ".join(board)}. Pot before betting is {pot}. Opponent bets {bet}. Use the accompanying explicit eight-hand prior, bet-likelihood and showdown table. Condition on observing this bet. Return P(win), P(tie), P(lose), incremental EV(call), EV(fold)=0, and the best action. No further betting or rake.'}
            cases.append(case)
        seen.add(tuple(board))
        if len(seen)==3: break
    assert len(cases)==6
    return cases,checked

@lru_cache(None)
def meldable(counts):
    if not any(counts): return True
    i=next(i for i,n in enumerate(counts) if n)
    c=list(counts)
    if c[i]>=3:
        c[i]-=3
        if meldable(tuple(c)): return True
        c[i]+=3
    if i<27 and i%9<=6 and c[i+1] and c[i+2]:
        c[i]-=1;c[i+1]-=1;c[i+2]-=1
        if meldable(tuple(c)): return True
    return False

@lru_cache(None)
def complete_shape(counts):
    if sum(counts)!=14 or max(counts)>4: return False
    if sum(n==2 for n in counts)==7: return True
    orphans={0,8,9,17,18,26,27,28,29,30,31,32,33}
    if all(counts[i]>=1 for i in orphans) and sum(counts[i] for i in orphans)==14: return True
    for i,n in enumerate(counts):
        if n>=2:
            c=list(counts);c[i]-=2
            if meldable(tuple(c)): return True
    return False

def counts34(ids): return tuple(Counter(i//4 for i in ids)[k] for k in range(34))
def tile(k): return str(k%9+1)+'mps'[k//9] if k<27 else ['East','South','West','North','White','Green','Red'][k-27]

def mahjong_probes():
    cases=[]; examined=0
    for p in sorted((DATA/'Tenhou'/'replays').glob('*.xml')):
        root=ET.parse(p).getroot()
        if int(root.find('GO').attrib['type']) & 16: continue
        hands=None; public=set(); allowed=False; roundnum=-1; riichi=set()
        for eventnum,e in enumerate(root):
            if e.tag=='INIT':
                roundnum+=1; hands=[set(map(int,e.attrib['hai'+str(s)].split(','))) for s in range(4)]
                public={int(e.attrib['seed'].split(',')[-1])};allowed=True;riichi=set();continue
            if e.tag=='N': allowed=False
            if not allowed or hands is None: continue
            if e.tag=='REACH': riichi.add(int(e.attrib['who']))
            if e.tag=='DORA': public.add(int(e.attrib['hai']));continue
            if len(e.tag)>1 and e.tag[0] in 'TUVW' and e.tag[1:].isdigit():
                seat='TUVW'.index(e.tag[0]); hands[seat].add(int(e.tag[1:]));h=hands[seat]
                if seat in riichi or len(h)!=14 or complete_shape(counts34(h)): continue
                examined+=1; known=public|h; unseen=set(range(136))-known; n=len(unseen)
                options=[]
                for discard in sorted({x//4 for x in h}):
                    post=list(counts34(h));post[discard]-=1
                    waits=[]
                    for k in range(34):
                        c=post.copy();c[k]+=1
                        if complete_shape(tuple(c)): waits.append(k)
                    outs=sum(t//4 in waits for t in unseen)
                    # Independently count remaining copies per tile type.
                    outs_formula=sum(4-sum(t//4==k for t in known) for k in waits)
                    assert outs==outs_formula
                    options.append({'discard':tile(discard),'waits':[tile(k) for k in waits],'outs':outs,'probability':fjson(Fraction(outs,n))})
                best=max(o['outs'] for o in options)
                if not best or len({o['outs'] for o in options})<2: continue
                case={'id':f'mahjong_{len(cases)+1}','family':'mahjong_shape_completion','source':{'file':'Tenhou/replays/'+p.name,'round_zero_based':roundnum,'xml_event_zero_based':eventnum,'seat_zero_based':seat},
                    'hand':[tile(x//4) for x in sorted(h)],'public_visible_tiles':[tile(x//4) for x in sorted(public)],'unseen_tiles':n,
                    'unseen_type_counts':{tile(k):sum(t//4==k for t in unseen) for k in range(34)},
                    'assumptions':['Four-player game, closed hand, before any meld in this round.','All unseen physical tiles are exchangeable; next personal draw is uniform over them.','No calls, kans, wins or intervening observations condition the next draw.','Choose one tile to discard, then maximize probability that the next draw completes a 14-tile shape.','Includes four melds plus pair, seven distinct pairs, and thirteen orphans; ignores yaku, furiten, scoring, opponents and legal-win requirements.','This is a structural probability/decision sanity check, not a full strategic Mahjong task.'],
                    'reference':{'options':options,'best_discards':[o['discard'] for o in options if o['outs']==best],'best_probability':fjson(Fraction(best,n))},
                    'prompt':'Given the supplied closed hand and publicly visible tiles, choose a discard maximizing the probability that the next personal draw completes a standard, seven-pairs, or thirteen-orphans shape. Use a uniform distribution over unseen physical tiles and the supplied simplifying assumptions. Report all optimal discards and the probability; this is shape completion, not legal winning probability.'}
                # Public counts do not contain opponents' hands or future tiles.
                assert len(h)==14 and len(known)==136-n
                cases.append(case);break
            if len(e.tag)>1 and e.tag[0] in 'DEFG' and e.tag[1:].isdigit():
                seat='DEFG'.index(e.tag[0]);t=int(e.tag[1:]);hands[seat].remove(t);public.add(t)
            if e.tag in ('AGARI','RYUUKYOKU'): allowed=False
        if len(cases)==3: break
    return cases,examined

def write_webppl(cases):
    target=HERE/'webppl';target.mkdir(exist_ok=True)
    for c in cases:
        if c['family']=='mahjong_shape_completion':
            draws=[k for k,n in c['unseen_type_counts'].items() for _ in range(n)]
            options=[{'discard':o['discard'],'waits':o['waits']} for o in c['reference']['options']]
            code='// Structural wait sets are supplied helper data, shared across methods.\n'
            code+='var draws = '+json.dumps(draws)+';\nvar options = '+json.dumps(options)+';\n'
            code+="var probabilities = map(function(o) {\n  var d = Infer({method: 'enumerate', model: function() {\n    var t = uniformDraw(draws);\n    return o.waits.indexOf(t) >= 0;\n  }});\n  return {discard: o.discard, probability: Math.exp(d.score(true))};\n}, options);\nconsole.log(JSON.stringify(probabilities));\n"
            (target/(c['id']+'.wppl')).write_text(code,encoding='utf-8')
            continue
        hs=[{'outcome':h['outcome'],'betLikelihood':float(Fraction(h['bet_likelihood']))} for h in c['hypotheses']]
        code='// Finite reference model. Showdown outcomes supplied as common helper data.\n'
        code+='var hypotheses = '+json.dumps(hs)+';\n'
        code+="var posterior = Infer({method: 'enumerate', model: function() {\n  var h = uniformDraw(hypotheses);\n  factor(Math.log(h.betLikelihood));\n  return h.outcome;\n}});\n"
        pot=c['pot_before_bet'];bet=c['opponent_bet']
        code+=f"var win = Math.exp(posterior.score('win'));\nvar tie = Math.exp(posterior.score('tie'));\nvar lose = Math.exp(posterior.score('lose'));\nvar ev = win * {pot+bet} + tie * {pot/2} - lose * {bet};\n"
        code+="console.log(JSON.stringify({win: win, tie: tie, lose: lose, call_ev: ev, best_action: ev > 0 ? 'call' : (ev < 0 ? 'fold' : 'either')}));\n"
        (target/(c['id']+'.wppl')).write_text(code,encoding='utf-8')

def checks():
    assert rank7(splitcards('AsKsQsJsTs2c3d'))==(8,14)
    assert rank7(splitcards('As2d3h4c5s9dTd'))==(4,5)
    assert rank7(splitcards('AsAdAhKsKdKh2s'))==(6,14,13)
    def shape(types):
        c=Counter(types);return complete_shape(tuple(c[i] for i in range(34)))
    assert shape([0,1,2,3,4,5,9,10,11,27,27,27,31,31])
    assert shape([0,0,3,3,8,8,9,9,18,18,27,27,33,33])
    assert shape([0,8,9,17,18,26,27,28,29,30,31,32,33,33])
    assert not shape([0,0,0,0,1,1,2,2,3,3,4,4,5,6])

def write_inputs(cases):
    """Keep gold answers separate; helper tables are shared by all conditions."""
    inputs=[]
    for c in cases:
        item={'id':c['id'],'question':c['prompt'],'assumptions':c['assumptions']}
        if c['family']=='poker_river_bayes':
            for k in ('hero_cards','board','hypotheses','pot_before_bet','opponent_bet'): item[k]=c[k]
        else:
            for k in ('hand','public_visible_tiles','unseen_tiles'): item[k]=c[k]
            item['helper_wait_sets']=[{'discard':o['discard'],'waits':o['waits']} for o in c['reference']['options']]
            item['tile_notation']='m=characters, p=dots, s=bamboo; each tile type has four physical copies; red fives count as ordinary fives for shapes.'
            item['helper_note']='Wait sets are supplied to every condition to isolate probability modeling from implementing Mahjong shape recognition.'
        assert 'reference' not in item
        inputs.append(item)
    (OUT/'model_inputs.jsonl').write_text('\n'.join(json.dumps(x,ensure_ascii=False) for x in inputs)+'\n',encoding='utf-8')

def run():
    checks();start=time.perf_counter();p,n=poker_probes();psec=time.perf_counter()-start
    start=time.perf_counter();m,examined=mahjong_probes();msec=time.perf_counter()-start
    assert len(m)==3, 'Not enough qualifying Mahjong states found'
    OUT.mkdir(exist_ok=True)
    (OUT/'pilot_tasks.json').write_text(json.dumps(p+m,ensure_ascii=False,indent=2),encoding='utf-8')
    result={'poker_tasks':len(p),'mahjong_tasks':len(m),'poker_seven_card_cross_checks':n,'poker_seconds':round(psec,3),'mahjong_draw_states_examined':examined,'mahjong_seconds':round(msec,3),'webppl_execution':'Not yet run','llm_evaluation':'Not run', 'answers':[{'id':c['id'],'answer':c['reference']} for c in p+m]}
    (OUT/'pilot_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    write_webppl(p+m)
    write_inputs(p+m)
    print(json.dumps({k:v for k,v in result.items() if k!='answers'},indent=2))
    for c in p: print(c['id'],c['reference']['best_action'],c['reference']['call_ev'])
    for c in m: print(c['id'],c['reference']['best_discards'],c['reference']['best_probability'])

if __name__=='__main__': run()
