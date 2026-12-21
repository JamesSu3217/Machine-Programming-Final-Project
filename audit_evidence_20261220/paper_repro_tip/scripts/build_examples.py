"""Export the worked examples drawn in Figures 1 and 2 to paper/data/examples.json.

Run: python build_examples.py <textbook_root> <poker_root>   (same exports as build_data.py; no API calls)
"""
import json
import math
import os
import sys
from collections import Counter
from functools import lru_cache

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "examples.json")
LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]
START = (1, 1, 0, 0, -1, -1, 0, 0, 0)  # problem S24-2: O at top-left/top-middle, X at centre/middle-right, O to move


def won(b, p):
    return any(all(b[i] == p for i in line) for line in LINES)


def moves(b):
    return [i for i in range(9) if b[i] == 0]


def play(b, i, p):
    return b[:i] + (p,) + b[i + 1:]


@lru_cache(None)
def value(b, p):
    """Expected final utility for O when both players choose by softmax over their own expected utility."""
    if won(b, 1) or won(b, -1) or not moves(b):
        return 1.0 if won(b, 1) else -1.0 if won(b, -1) else 0.0
    vs = [value(play(b, i, p), -p) for i in moves(b)]
    ws = [math.exp(p * v) for v in vs]
    return sum(v * w for v, w in zip(vs, ws)) / sum(ws)


def tree(b, p, reach=1.0, sq=None):
    node = dict(sq=sq, reach=reach, kids=[])
    if won(b, 1) or won(b, -1) or not moves(b):
        node["end"] = "O" if won(b, 1) else "X" if won(b, -1) else "draw"
        return node
    ws = [math.exp(p * value(play(b, i, p), -p)) for i in moves(b)]
    node["kids"] = [tree(play(b, i, p), -p, reach * w / sum(ws), i) for i, w in zip(moves(b), ws)]
    return node


def main(tb_root, poker_root):
    tb = os.path.join(tb_root, "task1-textbook")
    e1 = os.path.join(tb, "schemeB-pilot/results/e1")
    load = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8"))
    runs = []
    for on in (False, True):
        for fam in ("claude", "gpt", "deepseek", "glm"):
            for s in range(3):
                m = fam + ("-think" if on else "")
                for mode, method in (("direct", "Direct"), ("repair", "WebPPL")):
                    d = load(e1, mode, m, "S24-2__%d.json" % s)
                    g = d["grade"] if mode == "direct" else d["key"]
                    runs.append(dict(model=fam, on=on, sample=s, method=method, status=g["status"], value=g.get("value"),
                                     attempts=d.get("n_attempts", 1)))
    eu = {i: value(play(START, i, 1), -1) for i in moves(START)}
    z = sum(math.exp(v) for v in eu.values())
    prob = {i: math.exp(v) / z for i, v in eu.items()}
    key = next(r["value"] for r in runs if r["method"] == "WebPPL" and r["status"] == "pass")
    assert abs(prob[2] - key) < 1e-9, "own solution and saved program answer disagree"
    probs = load(tb, "build_problems/problem_set/problems.json")
    used = {os.path.basename(f).split("__")[0] for f in os.listdir(os.path.join(e1, "direct", "gpt"))}  # the 154 problems that were run
    cross = Counter((p["category"].split(":")[0], p["tier"]) for p in probs if p["id"] in used)
    cases = [json.loads(l) for l in open(os.path.join(poker_root, "poker/data/cases.jsonl"), encoding="utf-8")]
    ans = [json.loads(l) for l in open(os.path.join(poker_root, "poker/data/answers.jsonl"), encoding="utf-8")]
    json.dump(dict(ttt=dict(runs=runs, eu=eu, prob=prob, tree=tree(START, 1)), cross=[[c, t, n] for (c, t), n in sorted(cross.items())],
                   holdem=next(c for c in cases if c["id"] == "P05-private"),
                   holdem_answers={a["id"]: a for a in ans if a["id"].startswith("P05-")}), open(OUT, "w"), indent=1)
    print("wrote", OUT)
    print(cross)


if __name__ == "__main__":
    main(*sys.argv[1:3])
