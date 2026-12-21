"""Standalone verification and reproduction of the two poker tables. Standard library only."""
import argparse
import csv
import io
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
PANELS = {"holdem-v1": (15, 3), "holdem-styles-v1": (8, 2)}
MODELS = {"claude": "Claude Sonnet 5.5", "gpt": "GPT-6.1 Terra",
          "deepseek": "DeepSeek V4.1 Flash", "glm": "GLM-5.2"}
KEY = ("task", "dataset", "split", "protocol", "prompt_variant", "model", "model_id", "setting")
METHODS = ("Direct", "Original WebPPL")


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(name):
    with (ROOT/name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def content(rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def write(name, rows):
    (ROOT/name).write_text(content(rows), encoding="utf-8", newline="\n")


def identity(r):
    return tuple(r[k] for k in (*KEY, "case", "sample", "method"))


def validate_trial(r, seq):
    web = r["method"] == METHODS[1]
    check(1 <= len(seq) <= (3 if web else 1) and r["sample"] == "0", identity(r))
    for i, a in enumerate(seq):
        check(int(a["attempt"]) == i+1 and int(a["feedback"]) == (i>0)
              and int(a["total"]) == int(a["input"]) + int(a["output"])
              and int(a["correct"]) == (a["status"] == "pass")
              and int(a["valid"]) == (a["status"] in ("pass", "wrong_distribution"))
              and (i == len(seq)-1 or a["valid"] == "0"), identity(r))
    check(seq[0]["correct"] == r["first"] and seq[-1]["correct"] == r["correct"]
          and seq[-1]["valid"] == r["valid"] and seq[0]["status"] == r["first_status"]
          and seq[-1]["status"] == r["final_status"]
          and all(sum(int(a[k]) for a in seq) == int(r[k]) for k in ("total", "input", "output")),
          identity(r))
    if web:
        check(int(r["repairs"]) == len(seq)-1 and int(r["repaired"]) == (len(seq)>1)
              and int(r["recovered"]) == int(r["correct"])-int(r["first"])
              and r["first_valid"] == seq[0]["valid"] and (r["valid"] == "1" or len(seq) == 3)
              and int(r["repair_tokens"]) == sum(int(a["total"]) for a in seq[1:]), identity(r))
    else:
        check(not any(r[k] for k in ("repairs","repaired","recovered","first_valid","repair_tokens")),
              "Direct cannot receive execution feedback")
    check(bool(r["tvd"]) == bool(r["regret"]) == (r["valid"] == "1")
          and (r["correct"] == "1") == (bool(r["tvd"]) and float(r["tvd"]) <= .001)
          and int(r["decision_correct"]) == (r["decision"] in r["optimal"].split("|")), identity(r))
    check(all((r[k] in ("0","1")) if web and r["valid"]=="1" else r[k]==""
              for k in ("reversed","reweighted")), "diagnostic coverage")
    if r["valid"]=="1":
        errors = [abs(float(r["prediction_"+k])-float(r["target_"+k])) for k in ("win","tie","lose")]
        check(abs(sum(errors)/2-float(r["tvd"])) < 1e-12, "distribution mismatch")


def total(rows, field):
    return sum(int(x[field]) for x in rows)


def avg(rows, field):
    return round(mean(float(x[field]) for x in rows), 9) if rows else None


def aggregate(pairs):
    d, w = zip(*pairs)
    n = len(pairs)
    rec = {k:d[0][k] for k in KEY}
    valid = [(a,b) for a,b in pairs if a["valid"] == b["valid"] == "1"]
    rec.update(n=n, questions=len({a["case"] for a in d}), paired_valid=len(valid))
    for i,(name,g) in enumerate((("direct",d),("web",w))):
        good = [x for x in g if x["valid"] == "1"]
        matched = [p[i] for p in valid]
        for attr,key in (("first","first"),("correct","correct"),("decisions","decision_correct"),
                         ("tokens","total"),("valid","valid"),("strict","strict_pass"),
                         ("textbook","textbook_pass")):
            rec[name+"_"+attr] = total(g,key)
        rec[name+"_accuracy_pct"] = round(100*total(g,"correct")/n,4)
        for metric in ("regret","tvd"):
            rec[name+"_"+metric+"_valid"] = avg(good,metric)
            rec[name+"_"+metric+"_paired"] = avg(matched,metric)
        rec[name+"_paired_decisions"] = total(matched,"decision_correct")
    both = sum(a["correct"] == b["correct"] == "1" for a,b in pairs)
    rec.update(both_correct=both, direct_only=rec["direct_correct"]-both,
               web_only=rec["web_correct"]-both, neither=n-rec["direct_correct"]-rec["web_correct"]+both)
    fixed = total(w,"repaired")
    rec.update(first_valid=total(w,"first_valid"), repaired=fixed, recovered=total(w,"recovered"),
               repair_calls=total(w,"repairs"), repair_tokens=total(w,"repair_tokens"),
               first_accuracy_pct=round(100*total(w,"first")/n,4),
               execution_success_pct=round(100*total(w,"first_valid")/n,4),
               repair_recovery_pct=round(100*total(w,"recovered")/fixed,4) if fixed else None,
               web_correct_both_probes=sum(x["correct"] == x["reversed"] == x["reweighted"] == "1" for x in w),
               delta_pp=100*(rec["web_correct"]-rec["direct_correct"])/n)
    check(rec["web_correct"]-rec["web_first"] == rec["recovered"] <= fixed
          and rec["web_first"] <= rec["first_valid"] <= n
          and fixed <= rec["repair_calls"] <= 2*fixed, "repair invariant")
    return rec


def full(pairs, setting=None):
    result = aggregate(pairs)
    if setting:
        result.update(model="all", model_id="", setting=setting)
    boards = defaultdict(list)
    for d,w in pairs:
        boards[d["position"]].append((d,w))
    size, variants = PANELS[result["dataset"]]
    settings = 1 if setting is None else (8 if setting=="All" else 4)
    check(len(boards) == size and all(len(b) == variants*settings for b in boards.values()), "board coverage")
    totals = [sum(int(w["correct"])-int(d["correct"]) for d,w in b) for b in boards.values()]
    rng = random.Random(72)
    draws = sorted(100*sum(rng.choices(totals,k=size))/len(pairs) for _ in range(10000))
    result.update(positions=size, draws=10000, low_pp=draws[250], high_pp=draws[9749])
    if setting:
        # Across multiple model settings, this bootstrap keeps all responses to one board together.
        return result
    for i,key in enumerate(("direct","web")):
        result[key+"_all_variants"] = sum(all(p[i]["correct"] == "1" for p in b) for b in boards.values())
        for label,flag in (("switch","1"),("stable","0")):
            selected = [b for b in boards.values() if b[0][0]["switch"] == flag]
            check(len(selected) == (4 if variants == 2 else 0), "switch coverage")
            result[key+"_"+label+"_decisions"] = (sum(all(p[i]["decision_correct"] == "1" for p in b)
                                                       for b in selected) if selected else None)
    return result


def summarize():
    trials = defaultdict(list)
    for a in read("attempts.csv"):
        trials[identity(a)].append(a)
    groups = defaultdict(lambda: defaultdict(dict))
    for r in read("cases.csv"):
        check(r["dataset"] in PANELS and r["split"] == "evaluation" and
              r["position"] not in ("P01","S00") and r["method"] in METHODS, "invalid scope")
        validate_trial(r, trials.pop(identity(r), []))
        groups[identity(r)[:len(KEY)]][r["case"],r["sample"]][r["method"]] = r
    check(not trials and len(groups) == 16, "unmatched attempts or groups")
    summary, breakdown, panels = [], [], []
    for dataset in PANELS:
        combined = []
        expected = None
        for model in MODELS:
            for mode in ("off","on"):
                code = model + ("-think" if mode == "on" else "")
                group, = [g for k,g in groups.items() if k[1] == dataset and k[5] == code]
                pairs = [(v[METHODS[0]],v[METHODS[1]]) for v in group.values()]
                scope = {(d["case"], d["position"], d["policy"]) for d,w in pairs}
                expected = expected or scope
                check(scope == expected, "inconsistent questions across model settings")
                combined.extend(pairs)
                check(all(d["setting"].lower() == mode and d["problem"] == d["case"] == w["problem"]
                          and all(d[k] == w[k] for k in ("position","policy","range_size","turn_action","switch"))
                          for d,w in pairs), "pair mismatch")
                summary.append(full(pairs))
                fields = ("policy","range_size") if dataset == "holdem-v1" else ("policy","turn_action","switch")
                for field in fields:
                    for val in sorted({d[field] for d,w in pairs}):
                        subset = [(d,w) for d,w in pairs if d[field] == val]
                        breakdown.append(dict(breakdown=field, value=val, **aggregate(subset)))
        for setting in ("All","Off","On"):
            panels.append(full([(d,w) for d,w in combined if setting in ("All",d["setting"])],setting))
    return {"summary.csv":summary, "breakdown.csv":breakdown, "panels.csv":panels}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate aggregate CSVs")
    args = parser.parse_args()
    for name, rows in summarize().items():
        if args.write:
            write(name, rows)
        check((ROOT/name).read_text(encoding="utf-8") == content(rows), name)
        print(name, len(rows), "verified")
