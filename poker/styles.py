"""Matched turn/river questions with redrawn or persistent hidden styles."""
import csv
import hashlib
from collections import Counter
from fractions import Fraction as F
from itertools import combinations

from Feasibility.pilot import DECK, rank7, rank7_direct, splitcards
from .benchmark import (CATEGORIES, DATA, OUTCOMES, SOURCE, answer, classify, digest,
                        read_rows, validate, write_rows)

DATASET = "holdem-styles-v1"
DIRECTORY = DATA / DATASET
SOURCE_HASH = "234bc185ef20dafd62f1c751c935588f7b0efed2f6d85cb711ac7000d28e035e"
PILOT = 5936
SELECTION = {"check": (5591, 982, 2165, 8614), "bet": (8398, 2058, 1159, 6605)}
POLICIES = ("independent", "persistent")
RULES = {
    "independent": "The opponent draws a fresh style independently before each of the two streets.",
    "persistent": "The opponent draws one style before the turn and keeps it for both streets.",
}
ACTIONS = {"check": "the opponent checked and you checked back",
           "bet": "the opponent bet and you called"}
# Columns are tight and aggressive. Categories from trips upward share one row.
RATES = ((5, 52), (19, 66), (55, 76), (88, 93))
FIELDS = ("cards", "weight", "turnCategory", "category", "outcome")


def chance(category):
    return tuple(F(p, 100) for p in RATES[min(3, CATEGORIES.index(category))])


def oracle(c):
    """Marginalize style for one fixed candidate hand at a time."""
    masses = Counter()
    for h in c["hands"]:
        t, u = chance(h["turnCategory"])
        if c["turn_action"] == "check":
            t, u = 1-t, 1-u
        elif c["turn_action"] != "bet":
            raise ValueError("Unknown turn action")
        r, s = chance(h["category"])
        if c["policy"] == "independent":
            likelihood = (2*t + u) * (2*r + s) / 9
        elif c["policy"] == "persistent":
            likelihood = (2*t*r + u*s) / 3
        else:
            raise ValueError("Unknown style rule")
        masses[h["outcome"]] += h["weight"] * likelihood
    return answer(c, masses)


def pair(position, action):
    prefix = position["position_id"] + "-" + action
    return [dict(position, id=prefix + "-" + policy, policy=policy, turn_action=action)
            for policy in POLICIES]


def stratum(position, action):
    a, b = map(oracle, pair(position, action))
    distance = sum(abs(F(a["posterior"][k]) - F(b["posterior"][k])) for k in OUTCOMES) / 2
    x, y = F(a["call_ev"]), F(b["call_ev"])
    if distance < F(1, 50) or not x or not y:
        return None
    return "switch" if x*y < 0 else "call" if x > 0 else "fold"


def candidate(row, hero, board):
    remaining = sorted(set(DECK) - set(hero + board))
    pairs = sorted(combinations(remaining, 2), key=lambda h: digest(f"probe:{row}:{h}"))
    hands = []
    for j, cards in enumerate(pairs[:12]):
        cards = list(cards)
        outcome, category = classify(hero, board, cards, rank7_direct)
        hands.append(dict(cards=cards, weight=1+(7*j+row) % 11, category=category, outcome=outcome,
                          turnCategory=CATEGORIES[rank7_direct(cards + board[:4])[0]]))
    return dict(position_id="candidate", source_row=row, hero=hero, board=board, pot=100, bet=75,
                hands=hands)


def baseline_boards():
    return {frozenset(p["board"]) for p in read_rows(DATA / "positions.jsonl")}


def build_positions(source=SOURCE):
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_HASH:
        raise ValueError("Unexpected PokerBench source checksum")
    with source.open(encoding="utf-8-sig", newline="") as stream:
        rivers = [(i, r) for i, r in enumerate(csv.DictReader(stream)) if r["evaluation_at"] == "River"]
    seen = baseline_boards()
    fresh, pool = 0, {}
    for row, r in sorted(rivers, key=lambda item: digest(f"probe-hard:{item[0]}")):
        board = splitcards(r["board_flop"] + r["board_turn"] + r["board_river"])
        if frozenset(board) in seen:
            continue
        seen.add(frozenset(board))
        fresh += 1
        p = candidate(row, splitcards(r["holding"]), board)
        counts = Counter(h["outcome"] for h in p["hands"])
        if min(counts["win"], counts["lose"]) >= 2:
            pool[row] = p
    if (fresh, len(pool)) != (72, 47):
        raise ValueError("Unexpected style candidate pool")
    selected = [PILOT]
    for action, expected in SELECTION.items():
        groups = {row: stratum(p, action) for row, p in pool.items()}
        for label, n in (("switch", 2), ("fold", 1), ("call", 1)):
            selected.extend([row for row, group in groups.items()
                             if group == label and row not in selected][:n])
        if tuple(selected[-4:]) != expected:
            raise ValueError(f"Style selection changed for {action}")
    return [dict(pool[row], position_id=f"S{i:02}") for i, row in enumerate(selected)]


def cases(positions):
    expected = [PILOT, *SELECTION["check"], *SELECTION["bet"]]
    if [p["source_row"] for p in positions] != expected:
        raise ValueError("Unexpected board order or source rows")
    seen = baseline_boards()
    for i, p in enumerate(positions):
        validate(p)  # Includes two independent river rankers and card legality.
        board = frozenset(p["board"])
        regenerated = candidate(p["source_row"], p["hero"], p["board"])
        regenerated["position_id"] = f"S{i:02}"
        if board in seen or p != regenerated:
            raise ValueError("Invalid or overlapping style position")
        seen.add(board)
        for h in p["hands"]:
            if h["turnCategory"] != CATEGORIES[rank7(h["cards"] + p["board"][:4])[0]]:
                raise ValueError("Turn category disagrees with five-card subset ranking")
        for action, rows in SELECTION.items():
            if i and p["source_row"] not in rows:
                continue
            group = "switch" if not i else ("switch", "switch", "fold", "call")[rows.index(p["source_row"])]
            if stratum(p, action) != group:
                raise ValueError("Incorrect decision stratum")
            yield from pair(p, action)


def build():
    positions = build_positions()
    items = list(cases(positions))
    write_rows(DIRECTORY / "positions.jsonl", positions)
    write_rows(DIRECTORY / "cases.jsonl", items)
    write_rows(DIRECTORY / "answers.jsonl", map(oracle, items))
    print(f"Built {len(positions)} boards and {len(items)} matched style questions")


def verify(source=False):
    positions = read_rows(DIRECTORY / "positions.jsonl")
    if source and positions != build_positions():
        raise ValueError("Style positions disagree with the source CSV")
    items = list(cases(positions))
    if (items != read_rows(DIRECTORY / "cases.jsonl") or
            list(map(oracle, items)) != read_rows(DIRECTORY / "answers.jsonl")):
        raise ValueError("Stale style cases or answers")
    return items


def problem(c):
    table = "\n".join(f"{' '.join(h['cards'])} | {h['weight']} | {h['turnCategory']} | "
                      f"{h['category']} | {h['outcome']}" for h in c["hands"])
    rates = "\n".join(f"{name} | {tight}% | {aggressive}%"
                      for name, (tight, aggressive) in zip(("high card", "pair", "two pair", "trips or better"),
                                                          RATES, strict=True))
    return f"""Heads-up Texas Hold'em. Your cards are {' '.join(c['hero'])}.
Board through the turn: {' '.join(c['board'][:4])}. River card: {c['board'][4]}.
The opponent has one fixed hand throughout. This exhaustive range accounts for all shown cards.
Prior probabilities before observing either action are proportional to the weights.
Categories are the opponent's best five-card categories on each street. The outcome is YOURS at showdown.
Opponent cards | prior weight | turn category | river category | your outcome
{table}

Each hidden style draw is independent of the cards, with probability 2/3 tight and 1/3 aggressive.
{RULES[c['policy']]}
Given the hand and the styles, the two actions are independent. On each street the opponent acts first
and bets with the following probability for that street's category and style, otherwise checking.
Category | tight | aggressive
{rates}

On the turn {ACTIONS[c['turn_action']]}. Your response was fixed and gives no evidence.
On the river the opponent bet {c['bet']} into {c['pot']}. Bet sizes give no additional evidence.
Infer your showdown probabilities conditional on both observed opponent actions.
A call costs {c['bet']} and ends betting. Split the pot equally on ties. There is no rake.
"""
