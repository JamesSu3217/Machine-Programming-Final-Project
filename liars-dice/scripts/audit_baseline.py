"""Offline audit of the original paired pilot. Never execute generated code."""
import json
from collections import Counter
from fractions import Fraction
from itertools import product
from math import isclose
from pathlib import Path
from statistics import mean

from compare import compare_runs, load_run
from ldice.direct import parse_answer
from ldice.executor import extract_source, parse_probability
from ldice.prompts import build_prompt
from ldice.scoring import score

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "runs/full_resume_20261216T130722.303600Z"


def enumerate_gold(case):
    # Count equally probable hands, weighting each by 10 or 3 for bluff bids.
    n = case["hidden_dice"]
    known = case["own_dice"].count(case["face"])
    wins = sum(known + hand.count(case["face"]) >= case["quantity"]
               for hand in product(range(1, 7), repeat=n))
    a, b = (10, 3) if case["condition"] == "adversarial" else (1, 1)
    return Fraction(wins, 6**n), Fraction(a*wins, a*wins + b*(6**n - wins))


def check(ok, label):
    if not ok:
        raise ValueError(f"Baseline mismatch: {label}")


def main():
    summary = compare_runs(RUN / "direct", RUN / "webppl")
    saved = json.loads((RUN / "comparison.json").read_text())
    # Python versions can sum floating-point differences in a different order.
    metric = "mean_tvd_difference_webppl_minus_direct_on_both_scored"
    for name, group in summary["groups"].items():
        check(isclose(group.pop(metric), saved["groups"][name].pop(metric),
                      rel_tol=0, abs_tol=1e-14), name)
    check(summary == saved, "comparison")
    cases = [json.loads(s) for s in (ROOT / "data/cases.jsonl").read_text().splitlines() if s]
    rows = {m: load_run(RUN / m, m) for m in ("direct", "webppl")}
    check(len(cases) == 16 and {c["id"] for c in cases} == rows["direct"].keys()
          and len(rows["direct"]) == 16, "case IDs")
    paired = {}
    for c in cases:
        key = c["id"]
        prior, gold = enumerate_gold(c)
        for method, records in rows.items():
            r = records[key]
            check(r["case"] == c and r["prompt"] == build_prompt(c, method), key + " prompt")
            check(Fraction(r["oracle"]["prior_exact"]) == prior and
                  Fraction(r["oracle"]["posterior_exact"]) == gold and
                  r["oracle"]["posterior"] == float(gold), key + " oracle")
            raw = r["generation"]["text"]
            if method == "direct":
                p = parse_answer(raw)
            else:
                check(r["execution_success"] and extract_source(raw) == r["source"] ==
                      (RUN / method / (key + ".wppl")).read_text().strip(), key + " source")
                p = parse_probability(r["execution"]["stdout"])
            check(p == r["prediction"] and score(p, float(gold)) == r["scores"], key + " score")
        d, w = (rows[m][key]["prediction"] for m in ("direct", "webppl"))
        paired.setdefault(c["pair_id"], {})[c["condition"]] = (float(gold), d, w)
        print(f"{key:22} gold={str(gold):8} direct={d:.4f} webppl={w:.6f} error={abs(d-float(gold)):.6f}")
    for i, name in enumerate(("gold", "direct", "webppl")):
        flips = [k for k, pair in paired.items() if
                 (pair["nonadversarial"][i] >= .5) != (pair["adversarial"][i] >= .5)]
        print(name, "decision flips", flips)
    for condition in ("nonadversarial", "adversarial", "overall"):
        subset = [r for r in rows["direct"].values()
                  if condition == "overall" or r["case"]["condition"] == condition]
        errors = [r["scores"]["absolute_error"] for r in subset]
        print(condition, Counter(r["prediction"] for r in subset), "MAE", mean(errors),
              "passes", {t: sum(e <= t for e in errors) for t in (1e-6, .01, .05, .1)})
    for name, policy in (("accept", lambda p: True), ("challenge", lambda p: False),
                         ("strict > 0.5", lambda p: p > .5)):
        print(name, sum(policy(r["prediction"]) == (r["oracle"]["posterior"] >= .5)
                        for r in rows["direct"].values()), "correct")


if __name__ == "__main__":
    main()
