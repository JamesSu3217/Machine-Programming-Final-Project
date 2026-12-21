"""Print the summary numbers quoted in the paper text (no plotting). Run: python paper_numbers.py"""
import csv
import os
from collections import Counter, defaultdict

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def rows(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


gaps = [g for g in rows("gaps.csv") if g["model"] in ("claude", "gpt", "deepseek", "glm")]
print("== paired gaps (4 families): sign of 95% CI by thinking")
for s in ("Off", "On"):
    c = Counter()
    for g in gaps:
        if g["setting"] != s:
            continue
        lo, hi = float(g["low_pp"]), float(g["high_pp"])
        c["web>direct" if lo > 0 else "direct>web" if hi < 0 else "overlaps 0"] += 1
    print(s, dict(c), "mean gap %.1f" % (sum(float(g["delta_pp"]) for g in gaps if g["setting"] == s) / sum(1 for g in gaps if g["setting"] == s)))
for task in ("Textbook", "Liar's Dice", "Hold'em river", "Hold'em two-street"):
    for s in ("Off", "On"):
        v = [float(g["delta_pp"]) for g in gaps if g["task"] == task and g["setting"] == s]
        print("  %-20s %s mean %+.1f range [%+.1f, %+.1f]" % (task, s, sum(v) / len(v), min(v), max(v)))

team = rows("team_comparison.csv")
print("\n== pooled over team table: tokens and accuracy, by thinking")
for s in ("Off", "On"):
    sel = [r for r in team if r["setting"] == s]
    dt = sum(int(r["direct_tokens"]) for r in sel)
    wt = sum(int(r["web_tokens"]) for r in sel)
    n = sum(int(r["n"]) for r in sel)
    print(s, "trials", n, "direct acc %.1f" % (100 * sum(int(r["direct_correct"]) for r in sel) / n),
          "web first %.1f" % (100 * sum(int(r["web_first"]) for r in sel) / n),
          "web final %.1f" % (100 * sum(int(r["web_correct"]) for r in sel) / n),
          "tokens web/direct %.2f" % (wt / dt))
print("\n== per row token ratio web/direct (thinking on)")
for r in team:
    if r["setting"] == "On":
        print("  %-13s %-16s %-14s %.2f" % (r["task"], r["dataset"], r["model"], int(r["web_tokens"]) / int(r["direct_tokens"])))

print("\n== WebPPL outcome anatomy, pooled per task (final): ran-but-wrong share of failures")
tb = [r for r in rows("textbook_trials.csv") if r["method"] == "WebPPL" and r["model"].split("-")[0] in ("claude", "gpt", "deepseek", "glm")]
def tb_cat(r):
    last = r["chain"].split(">")[-1]
    ran = last in ("pass", "wrong_distribution", "format_mismatch")
    return "correct" if r["correct"] == "1" else ("silent" if ran else "never")
for s in ("Off", "On"):
    c = Counter(tb_cat(r) for r in tb if r["setting"] == s)
    fp = sum(1 for r in tb if r["setting"] == s and r["first_valid"] == "0")
    rec = sum(1 for r in tb if r["setting"] == s and r["correct"] == "1" and r["first_correct"] == "0")
    print("  textbook", s, dict(c), "first program failed to run:", fp, "recovered by repair:", rec)
dice = [r for r in rows("dice_trials.csv") if r["method"] != "Direct"]
for s in ("Off", "On"):
    sel = [r for r in dice if r["setting"] == s]
    c = Counter("correct" if r["correct"] == "1" else ("silent" if r["status"] in ("pass", "wrong_distribution") else "never") for r in sel)
    print("  dice", s, dict(c))
pk = [r for r in rows("poker_trials.csv") if r["method"] != "Direct" and r["dataset"] == "holdem-v1"]
for s in ("Off", "On"):
    sel = [r for r in pk if r["setting"] == s]
    c = Counter("correct" if r["correct"] == "1" else ("silent" if r["valid"] == "1" else "never") for r in sel)
    print("  holdem", s, dict(c))

print("\n== Direct failure kinds (textbook), by thinking")
d = [r for r in rows("textbook_trials.csv") if r["method"] == "Direct" and r["model"].split("-")[0] in ("claude", "gpt", "deepseek", "glm")]
for s in ("Off", "On"):
    print("  ", s, dict(Counter(r["final_status"] for r in d if r["setting"] == s)))

print("\n== Dice: degenerate WebPPL predictions (exactly 0 or 1 while target strictly between)")
for r in rows("dice_trials.csv"):
    pass
c = Counter()
for r in rows("dice_trials.csv"):
    if r["method"] != "Direct" and r["prediction"] not in ("",):
        p, t = float(r["prediction"]), float(r["target"])
        if p in (0.0, 1.0) and 0.001 < t < 0.999:
            c[(r["model"], r["setting"])] += 1
print(dict(c))

print("\n== Textbook agreement check: both methods give the same answer (within tolerance proxy: both pass or same status?)")
by = defaultdict(dict)
for r in rows("textbook_trials.csv"):
    by[(r["model"], r["problem"], r["sample"])][r["method"]] = r
for m in ("claude", "gpt", "deepseek", "glm", "claude-think", "gpt-think", "deepseek-think", "glm-think"):
    pairs = [v for (mm, _, _), v in by.items() if mm == m and len(v) == 2]
    both = sum(1 for v in pairs if v["Direct"]["correct"] == "1" and v["WebPPL"]["correct"] == "1")
    either = sum(1 for v in pairs if v["Direct"]["correct"] == "1" or v["WebPPL"]["correct"] == "1")
    print("  %-15s n=%d both correct %d  at least one %d (%.1f%%)" % (m, len(pairs), both, either, 100 * either / len(pairs)))

print("\n== Dice by question block (pooled over models)")
D = rows("dice_trials.csv")
SINGLE = ("T1", "T2", "T3", "T4")
for s in ("Off", "On"):
    for name, test in (("T1-T4", lambda t: t in SINGLE), ("joint/nested/sensor/dual", lambda t: t not in SINGLE)):
        for m in ("Direct", "Original WebPPL"):
            q = [r for r in D if r["setting"] == s and r["method"] == m and test(r["tier"])]
            per = {f: "%d/%d" % (sum(int(r["correct"]) for r in q if r["model"] == f), sum(r["model"] == f for r in q)) for f in sorted({r["model"] for r in q})}
            print("  %-3s %-25s %-15s %d/%d tokens %d %s" % (s, name, m, sum(int(r["correct"]) for r in q), len(q), sum(int(r["total"]) for r in q), per))
bad = [r for r in D if r["method"] != "Direct" and r["status"] == "wrong_distribution"]
deg = [r for r in bad if min(float(r["prediction"]), 1 - float(r["prediction"])) < 1e-9]
print("  ran but wrong", len(bad), "returned exactly 0 or 1:", len(deg), dict(Counter((r["model"], r["setting"]) for r in deg)))
print("  pairs per thinking setting:", sum(int(r["n"]) for r in team if r["setting"] == "Off"))
print("  dice direct failures", dict(Counter((r["setting"], r["status"]) for r in D if r["method"] == "Direct" and r["correct"] == "0")))

print("\n== Textbook: final programs that call JavaScript array methods with callbacks")
c = defaultdict(Counter)
for r in tb:
    last = r["chain"].split(">")[-1]
    c["correct distribution" if last == "pass" else "ran, wrong distribution" if last == "wrong_distribution" else "no valid result"][r["js_array"]] += 1
print("  ", {k: "%d of %d" % (v["1"], sum(v.values())) for k, v in c.items()})

print("\n== Claude dice programs that ignore the bid, and its direct answer to the same question")
by = {(r["model"], r["setting"], r["method"], r["case"]): r for r in D}
no_bid = {r["case"].replace("nonadversarial", "private_hand"): float(r["target"]) for r in D if r["case"].endswith("_nonadversarial")}
for s in ("Off", "On"):
    hit = [r for r in bad if r["model"].startswith("Claude") and r["setting"] == s and r["case"].endswith("private_hand")
           and abs(float(r["prediction"]) - no_bid[r["case"]]) < 1e-6]
    print("  ", s, len(hit), "direct answer correct:", sum(int(by[(r["model"], s, "Direct", r["case"])]["correct"]) for r in hit))

print("\n== Decisions (missing answers count as wrong)")
for s in ("Off", "On"):
    for m in ("Direct", "Original WebPPL"):
        q = [r for r in D if r["setting"] == s and r["method"] == m]
        ok = sum(r["prediction"] != "" and (float(r["prediction"]) >= .5) == (float(r["target"]) >= .5) for r in q)
        pq = [r for r in rows("poker_trials.csv") if r["setting"] == s and r["method"] == m]
        print("  ", s, m, "dice %d/%d" % (ok, len(q)), {ds: "%d/%d" % (sum(r["decision_correct"] == "1" for r in pq if r["dataset"] == ds), sum(r["dataset"] == ds for r in pq)) for ds in ("holdem-v1", "holdem-styles-v1")})
