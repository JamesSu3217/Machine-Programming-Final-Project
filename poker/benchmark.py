"""Construct matched river cases and compute exact reference answers."""
import csv
import hashlib
import json
from collections import Counter
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path

from Feasibility.pilot import DECK, rank7, rank7_direct, splitcards

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
SOURCE = ROOT.parent / "Datasets/PokerBench/postflop_10k_test_set_game_scenario_information.csv"
POLICIES = ("random", "omniscient", "private")
OUTCOMES = ("win", "tie", "lose")
CATEGORIES = ("high card", "pair", "two pair", "trips", "straight", "flush",
              "full house", "quads", "straight flush")
RULES = {
    "random": "The opponent bets with probability 1/2 regardless of either hand.",
    "omniscient": "In this stylized policy the opponent can see both hands. "
                  "They bet with probability 4/5 if they would win, 2/5 on a tie, "
                  "and 1/10 if they would lose.",
    "private": "The opponent uses only their own best five-card category on this board. "
               "They bet with probability 1/10 with high card, 3/10 with one pair, "
               "3/5 with two pair, and 9/10 with trips or better.",
}


def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n"
                            for r in rows), encoding="utf-8", newline="\n")


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def classify(hero, board, opponent, evaluator):
    ours = evaluator(hero + board)
    theirs = evaluator(opponent + board)
    return ("win" if ours > theirs else "lose" if ours < theirs else "tie",
            CATEGORIES[theirs[0]])


def build_positions(source=SOURCE):
    """Hash order avoids grouping adjacent rows from PokerBench's sorted file."""
    with source.open(encoding="utf-8-sig", newline="") as stream:
        rivers = [(i, r) for i, r in enumerate(csv.DictReader(stream))
                  if r["evaluation_at"] == "River"]
    seen = set()
    positions = []
    for row, r in sorted(rivers, key=lambda item: digest(f"holdem-v1:{item[0]}")):
        hero = splitcards(r["holding"])
        board = splitcards(r["board_flop"] + r["board_turn"] + r["board_river"])
        if frozenset(board) in seen:
            continue
        number = len(positions)
        size = (6, 8, 10, 12)[number % 4]
        remaining = sorted(set(DECK) - set(hero + board))
        ordered = sorted(combinations(remaining, 2),
                         key=lambda pair: digest(f"{row}:{pair}"))
        pools = {k: [] for k in OUTCOMES}
        for pair in ordered:
            outcome, category = classify(hero, board, list(pair), rank7_direct)
            pools[outcome].append(dict(cards=list(pair), category=category, outcome=outcome))
        ties = int(number % 3 == 0)
        wins = 1 + ((number * 3 + 1) % (size - ties - 1))
        counts = dict(win=wins, tie=ties, lose=size - wins - ties)
        if any(len(pools[k]) < count for k, count in counts.items()):
            continue
        hands = [h for k in OUTCOMES for h in pools[k][:counts[k]]]
        hands.sort(key=lambda h: digest(str(h["cards"])))
        for i, h in enumerate(hands):
            h["weight"] = 1 if number % 2 == 0 else 1 + (i + number) % 4
        seen.add(frozenset(board))
        positions.append(dict(position_id=f"P{number+1:02}", hero=hero, board=board,
                              pot=100, bet=(25, 50, 75, 100, 40)[number % 5],
                              hands=hands, source_row=row))
        if len(positions) == 16:
            return positions
    raise ValueError("Insufficient eligible river boards")


def validate(p):
    known = p["hero"] + p["board"]
    if (len(p["hero"]) != 2 or len(p["board"]) != 5 or len(set(known)) != 7
            or not set(known) <= set(DECK)):
        raise ValueError("Invalid hero or board")
    if any(type(p[k]) is not int or p[k] <= 0 for k in ("bet", "pot")):
        raise ValueError("Invalid pot or bet")
    seen = set()
    for h in p["hands"]:
        cards = frozenset(h["cards"])
        if (len(cards) != 2 or len(h["cards"]) != 2 or cards in seen
                or not cards <= set(DECK) - set(known)):
            raise ValueError("Duplicate, blocked or invalid hand")
        seen.add(cards)
        if type(h["weight"]) is not int or h["weight"] <= 0:
            raise ValueError("Invalid prior weight")
        for evaluator in (rank7, rank7_direct):
            if classify(p["hero"], p["board"], h["cards"], evaluator) != (
                    h["outcome"], h["category"]):
                raise ValueError("Incorrect showdown helper")
    if not seen:
        raise ValueError("Empty range")


def cases(positions):
    if len({p["position_id"] for p in positions}) != len(positions):
        raise ValueError("Duplicate position")
    for p in positions:
        validate(p)
        for policy in POLICIES:
            yield {**p, "policy": policy, "id": p["position_id"] + "-" + policy}


def likelihood(policy, hand):
    if policy == "random":
        return F(1, 2)
    if policy == "omniscient":
        return F({"win": 1, "tie": 4, "lose": 8}[hand["outcome"]], 10)
    if policy == "private":
        index = CATEGORIES.index(hand["category"])
        return F((1, 3, 6, 9)[min(index, 3)], 10)
    raise ValueError(policy)


def ev(c, probabilities):
    return ((c["pot"] + c["bet"]) * probabilities["win"]
            + F(c["pot"], 2) * probabilities["tie"] - c["bet"] * probabilities["lose"])


def oracle(c):
    weights = Counter()
    for h in c["hands"]:
        weights[h["outcome"]] += h["weight"] * likelihood(c["policy"], h)
    return answer(c, weights)


def answer(c, weights):
    """Normalize exact outcome masses and derive the optimal river action."""
    total = sum(weights.values())
    dist = {k: weights[k] / total for k in OUTCOMES}
    value = ev(c, dist)
    return dict(id=c["id"], posterior={k: str(v) for k, v in dist.items()},
                call_ev=str(value), fold_ev="0",
                optimal=["call"] if value > 0 else ["fold"] if value < 0 else ["call", "fold"])


def problem(c):
    table = "\n".join(" ".join(h["cards"]) + f" | {h['weight']} | {h['category']} | {h['outcome']}"
                      for h in c["hands"])
    common = f"""Heads-up Texas Hold'em on the river. Your cards are {' '.join(c['hero'])}.
Board: {' '.join(c['board'])}. The pot was {c['pot']} before the opponent bet {c['bet']}.
The following range is exhaustive. Prior probabilities are proportional to the weights.
These are alternative hands. The category is the opponent's. The outcome is YOURS at showdown.
Opponent cards | prior weight | opponent category | your outcome
{table}
{RULES[c['policy']]}
The specified bet was observed. Infer your showdown probabilities conditional on that bet.
A call costs {c['bet']} and ends the betting. Split the pot equally on ties. There is no rake.
"""
    return common


def prompt(c, method):
    """Frozen v1/v2 user message."""
    common = problem(c) + "Use keys win, tie, lose with numeric probabilities in [0,1] summing to one."
    suffix = {
        "direct": "Return only one JSON object. Give no code or explanation.",
        "webppl": "Return only executable WebPPL source. Model the hidden hand explicitly with "
                  "Infer({method:'enumerate', model: ...}) and condition on the observed bet. "
                  "Print one line with console.log('RESULT_JSON:' + JSON.stringify(result)). "
                  "Use no external packages, imports or file operations. Do not hardcode the answer.",
        "python": "Return only Python 3 source. Enumerate the hypotheses, condition on the bet "
                  "and print one line starting with RESULT_JSON: followed by the JSON object. "
                  "Use only standard library math, fractions and json. Do not hardcode the answer.",
    }
    return common + "\n" + suffix[method]


def build():
    positions = build_positions()
    write_rows(DATA / "positions.jsonl", positions)
    records = list(cases(positions))
    write_rows(DATA / "cases.jsonl", records)
    write_rows(DATA / "answers.jsonl", map(oracle, records))
    print(f"{len(positions)} positions, {len(records)} cases")
    print("Source SHA-256:", hashlib.sha256(SOURCE.read_bytes()).hexdigest())
