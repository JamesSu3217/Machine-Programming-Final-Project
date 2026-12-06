"""S05 bags sharing a discrete prototype, solved from the fact list in exact fractions (independent of the WebPPL
program). Given the strength and the typical color, the bags are independent, so each bag's main color is summed out on its own."""
import json
from fractions import Fraction as F
from itertools import product

COLORS = ["black", "blue", "green", "orange", "red"]
DATA = {"bag1": ["blue", "blue", "black", "blue", "blue", "blue"],
        "bag2": ["blue", "green", "blue", "blue", "blue", "red"],
        "bag3": ["blue", "orange"], "bagN": []}


def around(main, p):
    return {c: (p if c == main else (1 - p) / 4) for c in COLORS}


def solve(params):
    w = F(str(params["w"]))
    out = {}
    for strength in (params["q1"], params["q2"]):
      q = F(str(strength))
      for typical in COLORS:
          # per bag: joint weight of (its data, its next draw = c), summed over the bag's main color
          per_bag = {}
          for bag, draws in DATA.items():
              per_bag[bag] = {}
              for c in COLORS:
                  tot = F(0)
                  for main, pm in around(typical, q).items():
                      like = pm
                      for d in draws:
                          like *= around(main, w)[d]
                      tot += like * around(main, w)[c]
                  per_bag[bag][c] = tot
          for combo in product(COLORS, repeat=4):
              weight = F(1, 10)                                      # 2 strengths x 5 typical colors
              for bag, c in zip(DATA, combo):
                  weight *= per_bag[bag][c]
              key = json.dumps(dict(list(zip(DATA, combo)) + [("strength", strength)]), sort_keys=True)
              out[key] = out.get(key, 0) + weight
    return out
