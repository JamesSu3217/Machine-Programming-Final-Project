# Auditor replica of poker/results/integrate.py dice()/textbook() WITHOUT the git snapshot() check,
# run read-only against wt_dice / wt_yibo (files verified unchanged vs pinned commits by git diff --stat).
import csv, json, re, sys
from pathlib import Path
A = Path(r'C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit')
MODELS = {"claude": "Claude Sonnet 5.5", "gpt": "GPT-6.1 Terra", "deepseek": "DeepSeek V4.1 Flash", "glm": "GLM-5.2"}
METHODS = ("Direct", "Original WebPPL")
FIELDS = ("direct_correct", "web_first", "web_correct", "first_valid", "repaired", "recovered", "repair_calls", "repair_tokens", "direct_tokens", "web_tokens")
def load(p):
    with open(p, encoding='utf-8', newline='') as f: return list(csv.DictReader(f))
def total(rows, k): return sum(int(x[k]) for x in rows)
out = {}
repo = A / 'wt_dice'
for model, folder in dict(claude="sonnet55_72", gpt="terra_72", deepseek="deepseek_72").items():
    raw = load(repo / "liars-dice" / "results" / folder / "cases.csv")
    for setting in ("Off", "On"):
        code = model + ("-think" if setting == "On" else "")
        d, w = [[r for r in raw if r["setting"] == setting and r["method"] == m] for m in METHODS]
        assert len(d) == len(w) == 72 and {r["case"] for r in d} == {r["case"] for r in w}
        if model == "claude":
            assert total(w, "repairs") == 0; valid, overhead = total(w, "valid"), 0
        else:
            valid = sum(r["first_status"] in ("pass", "wrong_distribution") for r in w)
            overhead = total(w, "repair_tokens") if model == "gpt" else total(w, "total") - total(w, "first_tokens")
        fixed = [r for r in w if int(r["repairs"])]
        out[("matched-72", code)] = [72, total(d, "correct"), total(w, "first"), total(w, "correct"), valid, len(fixed), total(fixed, "correct"), total(w, "repairs"), overhead, total(d, "total"), total(w, "total")]
def usage(a):
    u = a["usage"]
    if "total_tokens" in u: return u["total_tokens"]
    return u["input_tokens"] + u["output_tokens"] + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
path = A / 'wt_yibo' / "task1-textbook" / "schemeB-pilot" / "results" / "e1"
data = load(path / "costs.csv")
for model in MODELS:
    for suffix in ("", "-think"):
        code = model + suffix
        d, w = [[r for r in data if r["model"] == code and r["mode"] == m] for m in ("direct", "repair")]
        assert len(d) == len(w) == 362
        first = ran = recovered = overhead = fixed = calls = web_tokens = 0
        for x in w:
            item = json.loads((path / "repair" / code / (x["problem"] + "__" + x["sample"] + ".json")).read_text(encoding="utf-8"))
            seq = item["attempts"]
            first += (seq[0].get("key") or {}).get("status") == "pass"
            ran += seq[0]["grade"]["status"] in ("pass", "wrong_distribution")
            correct = (seq[-1].get("key") or {}).get("status") == "pass"
            assert correct == int(x["key_correct"])
            calls += len(seq) - 1; fixed += len(seq) > 1; recovered += len(seq) > 1 and correct
            overhead += sum(map(usage, seq[1:])); web_tokens += sum(map(usage, seq))
        out[("E1", code)] = [362, total(d, "key_correct"), first, total(w, "key_correct"), ran, fixed, recovered, calls, overhead, total(d, "input_tokens") + total(d, "output_tokens"), web_tokens]
team = load(A / 'wt_poker' / 'poker' / 'results' / 'team_comparison.csv')
bad = 0
for r in team:
    k = (r['dataset'], r['model'])
    if k in out:
        exp = [int(r['n'])] + [int(r[f]) for f in FIELDS]
        ok = exp == out[k]; bad += not ok
        print(k, 'OK' if ok else f'MISMATCH csv={exp} recomputed={out[k]}')
print('rows compared', len(out), 'mismatches', bad, '| team rows by task', {t: sum(r['task'] == t for r in team) for t in {r['task'] for r in team}})
