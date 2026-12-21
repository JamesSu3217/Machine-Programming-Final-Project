"""Collect the published results of the three task branches into tidy CSVs under paper/data.

Inputs are `git archive` exports of the pinned branch tips:
  textbook  Yibo-task1-textbook          26837bb  (task1-textbook/)
  dice      liars-dice/initial-baseline  ea22a2a  (liars-dice/)
  poker     fengyu/poker-baseline        6b1315c  (poker/)
Run:  python build_data.py <textbook_root> <dice_root> <poker_root>
Each root is the folder that contains task1-textbook/, liars-dice/ or poker/ respectively.
No API calls; only saved grades are read.
"""
import csv
import glob
import json
import os
import random
import re
import shutil
import sys
from collections import defaultdict

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
FAMILY = {"claude": "Claude Sonnet 5.5", "gpt": "GPT-6.1 Terra", "deepseek": "DeepSeek V4.1 Flash",
          "glm": "GLM-5.2", "gemini": "Gemini 4 Hydrogen", "qwen": "Qwen3.8-max"}


# JavaScript array methods with callbacks (xs.filter(...), _.map(...)); WebPPL has its own filter/map/reduce
JS_ARRAY = re.compile(r"\.(filter|map|reduce|some|every|forEach)\s*\(")


def write(name, rows, fields=None):
    os.makedirs(OUT, exist_ok=True)
    fields = fields or list(rows[0])
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print("wrote %-28s %5d rows" % (name, len(rows)))


def bootstrap(pairs, key, draws=10000, seed=72):
    """95% percentile interval of mean(web - direct) in pp, resampling clusters `key` with replacement."""
    groups = defaultdict(list)
    for p in pairs:
        groups[p[key]].append(p["web"] - p["direct"])
    ids = sorted(groups)
    rng = random.Random(seed)
    stats = []
    for _ in range(draws):
        s = n = 0
        for g in (ids[rng.randrange(len(ids))] for _ in ids):
            s += sum(groups[g])
            n += len(groups[g])
        stats.append(100.0 * s / n)
    stats.sort()
    return stats[int(0.025 * draws)], stats[int(0.975 * draws) - 1]


def textbook(root):
    tb = os.path.join(root, "task1-textbook")
    probs = {p["id"]: p for p in json.load(open(os.path.join(tb, "build_problems/problem_set/problems.json"), encoding="utf-8"))}
    costs = {}
    with open(os.path.join(tb, "schemeB-pilot/results/e1/costs.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            costs[(r["mode"], r["model"], r["problem"], r["sample"])] = r
    rows = []
    for mode in ("direct", "repair"):
        for path in sorted(glob.glob(os.path.join(tb, "schemeB-pilot/results/e1", mode, "*", "*.json"))):
            d = json.load(open(path, encoding="utf-8"))
            p = probs[d["problem"]]
            model = d["model"]
            fam = model.replace("-think", "")
            if mode == "direct":
                final = d["grade"]["status"]
                first = final
                attempts, chain, first_valid, js = 1, final, "", ""
                stop = d.get("stop_reason") or ""
            else:
                atts = d.get("attempts") or []
                final = (d.get("key") or {}).get("status", "missing")
                first = ((atts[0].get("key") or {}).get("status") if atts and atts[0].get("key") else None) or "fail"
                attempts = len(atts)
                chain = ">".join(a["grade"]["status"] for a in atts)
                first_valid = int(bool(atts) and atts[0]["grade"]["status"] in ("pass", "wrong_distribution", "format_mismatch"))
                stop = atts[-1].get("stop_reason") if atts else ""
                js = int(bool(atts) and bool(JS_ARRAY.search(atts[-1].get("code") or "")))
            c = costs.get((mode, model, d["problem"], str(d["sample"])), {})
            rows.append(dict(task="textbook", model=model, family=FAMILY.get(fam, fam), setting="On" if model.endswith("-think") else "Off",
                             method="Direct" if mode == "direct" else "WebPPL", problem=d["problem"], seed=p["seed"],
                             tier=p.get("tier"), category=(p.get("category") or "").split(":")[0], sample=d["sample"],
                             first_status=first, final_status=final, correct=int(final == "pass"), first_correct=int(first == "pass"),
                             first_valid=first_valid, attempts=attempts, chain=chain, stop=stop or "", js_array=js,
                             input_tokens=c.get("input_tokens", ""), output_tokens=c.get("output_tokens", ""),
                             cost_usd=c.get("cost_usd", ""), seconds=c.get("seconds", "")))
    write("textbook_trials.csv", rows)
    return rows


def textbook_gaps(rows):
    out = []
    by = defaultdict(dict)
    for r in rows:
        by[(r["model"], r["problem"], r["sample"])][r["method"]] = r
    for model in sorted({r["model"] for r in rows}):
        pairs = [dict(seed=v["Direct"]["seed"], direct=v["Direct"]["correct"], web=v["WebPPL"]["correct"])
                 for (m, _, _), v in by.items() if m == model and len(v) == 2]
        if not pairs:
            continue
        lo, hi = bootstrap(pairs, "seed")
        n = len(pairs)
        fam = model.replace("-think", "")
        out.append(dict(task="Textbook", model=fam, family=FAMILY[fam], setting="On" if model.endswith("-think") else "Off",
                        n=n, direct=sum(p["direct"] for p in pairs), web=sum(p["web"] for p in pairs),
                        delta_pp=100.0 * sum(p["web"] - p["direct"] for p in pairs) / n, low_pp=lo, high_pp=hi, clusters="seeds"))
    return out


def dice(root):
    ld = os.path.join(root, "liars-dice")
    shutil.copy(os.path.join(ld, "results/four_models_72/matched.csv"), os.path.join(OUT, "dice_trials.csv"))
    print("copied dice_trials.csv (four_models_72/matched.csv)")
    out = []
    with open(os.path.join(ld, "results/four_models_72/paired.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            fam = {"GPT-6.1 Terra": "gpt", "Claude Sonnet 5.5": "claude", "DeepSeek V4.1 Flash": "deepseek", "GLM-5.2": "glm"}[r["model"]]
            out.append(dict(task="Liar's Dice", model=fam, family=r["model"], setting=r["setting"], n=72, direct="", web="",
                            delta_pp=float(r["delta_pp"]), low_pp=float(r["low_pp"]), high_pp=float(r["high_pp"]), clusters="positions"))
    return out


def poker(root):
    pr = os.path.join(root, "poker/results")
    for src, dst in (("cases.csv", "poker_trials.csv"), ("team_comparison.csv", "team_comparison.csv"),
                     ("summary.csv", "poker_summary.csv"), ("breakdown.csv", "poker_breakdown.csv")):
        shutil.copy(os.path.join(pr, src), os.path.join(OUT, dst))
        print("copied", dst)
    out = []
    with open(os.path.join(pr, "summary.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            fam = r["model"].replace("-think", "")
            out.append(dict(task="Hold'em river" if r["dataset"] == "holdem-v1" else "Hold'em two-street", model=fam, family=FAMILY[fam],
                            setting=r["setting"], n=int(r["n"]), direct=int(r["direct_correct"]), web=int(r["web_correct"]),
                            delta_pp=float(r["delta_pp"]), low_pp=float(r["low_pp"]), high_pp=float(r["high_pp"]), clusters="boards"))
    return out


def add_dice_glm(root):
    """The poker branch's team table predates the full GLM-5.2 dice runs; append them from the dice branch."""
    path = os.path.join(OUT, "team_comparison.csv")
    with open(path, encoding="utf-8") as f:
        team = list(csv.DictReader(f))
    if any(r["task"] == "liars-dice" and r["family"] == "GLM-5.2" for r in team):
        return
    with open(os.path.join(root, "liars-dice/results/four_models_72/comparison.csv"), encoding="utf-8") as f:
        comp = {(r["model"], r["setting"], r["method"]): r for r in csv.DictReader(f)}
    like = next(r for r in team if r["task"] == "liars-dice")
    for s in ("Off", "On"):
        d, w = comp[("GLM-5.2", s, "Direct")], comp[("GLM-5.2", s, "Original WebPPL")]
        row = {k: "" for k in like}
        row.update({k: like[k] for k in ("task", "dataset", "answer_check", "repair_policy", "prompt_variant", "questions", "n")})
        row.update(source="liars-dice@ea22a2a", model="glm-think" if s == "On" else "glm", family="GLM-5.2", setting=s,
                   direct_correct=d["correct"], web_first=w["first"], web_correct=w["correct"], first_valid=w["first_valid"],
                   repaired=w["repaired"], recovered=w["recovered"], repair_calls=w["repairs"], repair_tokens=w["repair_tokens"],
                   direct_tokens=d["total"], web_tokens=w["total"])
        team.append(row)
    write("team_comparison.csv", team)


if __name__ == "__main__":
    tb_root, dice_root, poker_root = sys.argv[1:4]
    os.makedirs(OUT, exist_ok=True)
    rows = textbook(tb_root)
    gaps = textbook_gaps(rows) + dice(dice_root) + poker(poker_root)
    write("gaps.csv", gaps)
    add_dice_glm(dice_root)
