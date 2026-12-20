"""Combine *summaries* from the pinned study snapshots. Never join question IDs across tasks."""
import argparse
import csv
import json
import re
import subprocess
from pathlib import Path

from summarize import METHODS, MODELS, ROOT, check, read, total, write

DICE = "977d174ed4dd57e2c131f2960a0c4456698e71e9"
BOOK = "ad6db0cad20890794772633adef00b3856d765f1"
FIELDS = ("direct_correct", "web_first", "web_correct", "first_valid", "repaired", "recovered",
          "repair_calls", "repair_tokens", "direct_tokens", "web_tokens")


def load(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def snapshot(path, revision):
    def git(*args):
        return subprocess.check_output(["git","-C",str(path),*args],text=True).strip()
    check(git("rev-parse","HEAD") == revision and not git("status","--porcelain","--untracked-files=no"),
          f"Expected unchanged reference at {revision}")


def row(task, dataset, source, metric, policy, code, questions, n, counts):
    base = code.split("-")[0]
    check(len(counts) == len(FIELDS), "schema")
    record = dict(task=task, dataset=dataset, source=source, answer_check=metric, repair_policy=policy,
                  prompt_variant="styles-original-v1" if dataset=="holdem-styles-v1" else "original",
                  model=code, family=MODELS[base], setting="On" if code.endswith("-think") else "Off",
                  questions=questions, n=n, **dict(zip(FIELDS,counts)))
    return {**record, **rates(record)}


def rates(r):
    n = int(r["n"])
    d,a,b,v,p,h,c,t,dt,wt = [int(r[x]) for x in FIELDS]
    check(0 <= a <= b <= n and 0 <= d <= n and 0 <= v <= n and 0 <= b-a == h <= p <= c <= 2*p
          and 0 <= t <= wt and dt > 0, f"invalid counts {r}")
    def pct(x,z=n):
        return round(100*x/z,4) if z else ""
    return dict(direct_accuracy_pct=pct(d), first_accuracy_pct=pct(a), web_accuracy_pct=pct(b),
                execution_success_pct=pct(v), repair_recovery_pct=pct(h,p), delta_pp=pct(b-d))


def poker():
    return [row("texas-holdem",r["dataset"],"poker-v3","distribution-tvd-0.001",
                "webppl-model-v3",r["model"],int(r["questions"]),int(r["n"]),[int(r[x]) for x in FIELDS])
            for r in read("summary.csv")]


def dice(repo):
    snapshot(repo,DICE)
    dirs = dict(claude="sonnet55_72",gpt="terra_72",deepseek="deepseek_72")
    universe = None
    for model,folder in dirs.items():
        raw = load(repo/"liars-dice"/"results"/folder/"cases.csv")
        for setting in ("Off","On"):
            code = model + ("-think" if setting=="On" else "")
            d,w = [[r for r in raw if r["setting"]==setting and r["method"]==m] for m in METHODS]
            universe = universe or {r["case"] for r in d}
            check(len(d)==len(w)==len(universe)==72 and
                  {r["case"] for r in d}=={r["case"] for r in w}==universe, "Dice pairing")
            if model=="claude":
                check(total(w,"repairs")==0,"Sonnet snapshot changed")
                valid, overhead = total(w,"valid"),0
            else:
                valid = sum(r["first_status"] in ("pass","wrong_distribution") for r in w)
                overhead = (total(w,"repair_tokens") if model=="gpt" else total(w,"total")-total(w,"first_tokens"))
            fixed = [r for r in w if int(r["repairs"])]
            yield row("liars-dice","matched-72",DICE,"scalar-2pct-floor-0.0005","dice-original-72",code,72,72,
                      [total(d,"correct"),total(w,"first"),total(w,"correct"),valid,len(fixed),
                       total(fixed,"correct"),total(w,"repairs"),overhead,total(d,"total"),total(w,"total")])


def usage(a):
    u = a["usage"]
    if "total_tokens" in u:
        return u["total_tokens"]
    return u["input_tokens"] + u["output_tokens"] + u.get("cache_read_input_tokens",0) + u.get("cache_creation_input_tokens",0)


def textbook(repo):
    snapshot(repo,BOOK)
    path = repo/"task1-textbook"/"schemeB-pilot"/"results"/"e1"
    data = load(path/"costs.csv")
    table = (path/"summary.md").read_text(encoding="utf-8")
    for model in MODELS:
        for suffix in ("","-think"):
            code = model + suffix
            d,w = [[r for r in data if r["model"]==code and r["mode"]==m] for m in ("direct","repair")]
            def keys(g):
                return {(r["problem"],r["sample"]) for r in g}
            check(len(d)==len(w)==len(keys(w))==362 and keys(w)==keys(d)
                  and len({r["problem"] for r in d})==154, "E1 alignment")
            first = ran = recovered = overhead = fixed = calls = web_tokens = 0
            for x in w:
                item = json.loads((path/"repair"/code/(x["problem"]+"__"+x["sample"]+".json")).read_text(encoding="utf-8"))
                seq = item["attempts"]
                check((item["model"],item["problem"],str(item["sample"]))==(code,x["problem"],x["sample"])
                      and len(seq)==int(x["calls"]) and 1<=len(seq)<=3, "E1 trial")
                check(all(a["grade"]["status"] in ("syntax_error","runtime_error","no_model","timeout","no_code")
                          for a in seq[:-1]), "unexpected historical retry")
                first += (seq[0].get("key") or {}).get("status")=="pass"
                ran += seq[0]["grade"]["status"] in ("pass","wrong_distribution")
                correct = (seq[-1].get("key") or {}).get("status")=="pass"
                check(correct==int(x["key_correct"]), "E1 grade")
                calls += len(seq)-1
                fixed += len(seq)>1
                recovered += len(seq)>1 and correct
                overhead += sum(map(usage,seq[1:]))
                web_tokens += sum(map(usage,seq))
            orig = next(line for line in table.splitlines() if line.startswith("| "+code+" |"))
            values = [total(d,"key_correct"),first,total(w,"key_correct")]
            check(list(map(int,re.findall(r"(\d+)/362",orig)))==values,"E1 summary mismatch")
            check(web_tokens == total(w,"input_tokens")+total(w,"output_tokens"), "E1 token mismatch")
            yield row("textbook","E1",BOOK,"scalar-2pct-floor-0.0005","scheme-b-historical",code,154,362,
                      [*values,ran,fixed,recovered,calls,overhead,total(d,"input_tokens")+total(d,"output_tokens"),web_tokens])


def verify(rows):
    index = {(x["dataset"],x["model"]):x for x in rows}
    check(len(index)==len(rows)==30, "expected 16 poker, 8 textbook and 6 dice rows")
    for x in rows:
        check(all(str(x[k])==str(v) for k,v in rates(x).items()), "rate mismatch")
    for x in poker():
        check({k:str(v) for k,v in x.items()} == index[x["dataset"],x["model"]], "poker export mismatch")
    for code in MODELS:
        for suff in ("","-think"):
            key = code+suff
            check(index["E1",key]["source"]==BOOK, "E1 source")
            if code!="glm":
                check(index["matched-72",key]["source"]==DICE, "Dice source")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild",action="store_true",help="read both pinned worktrees")
    parser.add_argument("--dice",type=Path,default=ROOT.parents[2]/"Final-Project-LiarsDice")
    parser.add_argument("--book",type=Path,default=ROOT.parents[2]/"Final-Project-Textbook")
    args = parser.parse_args()
    if args.rebuild:
        write("team_comparison.csv",poker()+list(dice(args.dice))+list(textbook(args.book)))
    verify(read("team_comparison.csv"))
    print("Verified 30 separate task, dataset and model settings.")
