"""Robustness analyses on the rebuilt trial tables (auditor's own; not in the paper)."""
import sys, os
import numpy as np, pandas as pd
D = sys.argv[1]
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 60); pd.set_option("display.max_rows", 300)
tb = pd.read_csv(os.path.join(D, "textbook_trials.csv"), keep_default_na=False)
tb["correct"] = tb["correct"].astype(int); tb["first_correct"] = tb["first_correct"].astype(int)
main = ["claude", "gpt", "deepseek", "glm"]
tb["fam"] = tb["model"].str.replace("-think", "")
t4 = tb[tb.fam.isin(main)]

print("=== A. file/row counts per model x method (textbook)")
print(tb.groupby(["model", "method"]).size().unstack().to_string())
print("\nproblems:", tb.problem.nunique(), "seeds:", tb.seed.nunique())
pr = tb.drop_duplicates("problem")
print("tier counts:", pr.tier.value_counts().sort_index().to_dict(), "category:", pr.category.value_counts().to_dict())
print("samples per problem by tier:", tb[(tb.model == "claude") & (tb.method == "Direct")].groupby("tier")["sample"].nunique().to_dict(),
      "trials by tier:", tb[(tb.model == "claude") & (tb.method == "Direct")].groupby("tier").size().to_dict())

print("\n=== B. accuracy by tier (trial-weighted), 4 families")
g = t4.groupby(["setting", "fam", "method", "tier"])["correct"].mean().mul(100).round(1).unstack("tier")
print(g.to_string())
g2 = g.reset_index()
on = g2[g2.setting == "On"]
on = on.assign(drop34=(on["T3"] - on["T4"]).round(1))
print("\nthinking-on T3->T4 drop (pp):"); print(on[["fam", "method", "T3", "T4", "drop34"]].to_string(index=False))

print("\n=== C. by category, thinking on: direct vs WebPPL final")
c = t4[t4.setting == "On"].groupby(["fam", "category", "method"])["correct"].mean().mul(100).round(1).unstack("method")
c["gap"] = (c["WebPPL"] - c["Direct"]).round(1); print(c.to_string())

print("\n=== D. problem-equal-weighted vs trial-weighted accuracy (textbook, 4 families)")
rows = []
for (m, meth), x in t4.groupby(["model", "method"]):
    per = x.groupby("problem")["correct"].mean()
    rows.append(dict(model=m, method=meth, trial_weighted=round(100 * x.correct.mean(), 1), problem_weighted=round(100 * per.mean(), 1), n_trials=len(x), n_problems=len(per)))
r = pd.DataFrame(rows).pivot(index="model", columns="method", values=["trial_weighted", "problem_weighted"]);
r[("gap", "trial")] = r[("trial_weighted", "WebPPL")] - r[("trial_weighted", "Direct")]
r[("gap", "problem")] = r[("problem_weighted", "WebPPL")] - r[("problem_weighted", "Direct")]
print(r.round(1).to_string())

print("\n=== E. run-to-run variability: T3/T4 problems with 3 samples; share of problems with non-unanimous outcomes")
rows = []
for (m, meth), x in t4[t4.tier.isin(["T3", "T4"])].groupby(["model", "method"]):
    per = x.groupby("problem")["correct"].agg(["sum", "count"])
    per = per[per["count"] == 3]
    rows.append(dict(model=m, method=meth, problems=len(per), unanimous_right=int((per["sum"] == 3).sum()), unanimous_wrong=int((per["sum"] == 0).sum()),
                     mixed=int(((per["sum"] > 0) & (per["sum"] < 3)).sum()), mixed_pct=round(100 * ((per["sum"] > 0) & (per["sum"] < 3)).mean(), 1)))
print(pd.DataFrame(rows).to_string(index=False))

print("\n=== F. direct failures by status; conditional accuracy when a number is given")
d = t4[t4.method == "Direct"]
print(d.groupby(["setting", "fam", "final_status"]).size().unstack(fill_value=0).to_string())
print(d.groupby(["setting", "fam", "stop"]).size().unstack(fill_value=0).to_string())
ans = d[d.final_status.isin(["pass", "wrong_answer"])]
print("accuracy given a number (%):"); print(ans.groupby(["setting", "fam"])["correct"].mean().mul(100).round(1).unstack("setting").to_string())

print("\n=== G. paired delta restricted to trials where the direct answer contains a number (thinking on)")
by = t4.pivot_table(index=["model", "problem", "sample"], columns="method", values="correct", aggfunc="first").reset_index()
st = d.set_index(["model", "problem", "sample"])["final_status"]
by["dstatus"] = [st[(a, b, c)] for a, b, c in zip(by.model, by.problem, by["sample"])]
for m in sorted(by.model.unique()):
    x = by[by.model == m]; y = x[x.dstatus.isin(["pass", "wrong_answer"])]
    print("  %-15s all n=%d delta=%+.1f | direct-answered n=%d direct=%.1f web=%.1f delta=%+.1f | direct no-number n=%d, web correct on those=%d" % (
        m, len(x), 100 * (x.WebPPL - x.Direct).mean(), len(y), 100 * y.Direct.mean(), 100 * y.WebPPL.mean(), 100 * (y.WebPPL - y.Direct).mean(),
        len(x) - len(y), int(x[~x.dstatus.isin(["pass", "wrong_answer"])].WebPPL.sum())))

print("\n=== H. WebPPL chain statuses (textbook, 4 families)")
w = t4[t4.method == "WebPPL"]
print(w.groupby(["setting"])["first_status"].value_counts().unstack(fill_value=0).to_string())
print(w.groupby(["setting"])["final_status"].value_counts().unstack(fill_value=0).to_string())
print("attempts distribution:"); print(w.groupby(["setting", "attempts"]).size().unstack(fill_value=0).to_string())
w = w.assign(last=w["chain"].str.split(">").str[-1], firstc=w["chain"].str.split(">").str[0])
print("last-attempt grade status vs key correct:"); print(pd.crosstab([w.setting, w["last"]], w.correct).to_string())
print("first chain status vs first_valid:"); print(pd.crosstab(w.firstc, w.first_valid).to_string())
print("format_mismatch anywhere in chain:", int(w["chain"].str.contains("format_mismatch").sum()), "of", len(w))
print("trials with first_valid==1 but attempts>1:", int(((w.first_valid.astype(str) == "1") & (w.attempts.astype(int) > 1)).sum()),
      "; first_valid==0 but attempts==1:", int(((w.first_valid.astype(str) == "0") & (w.attempts.astype(int) == 1)).sum()))
print(w[(w.first_valid.astype(str) == "0") & (w.attempts.astype(int) == 1)][["model", "problem", "sample", "chain", "first_status", "final_status", "stop"]].to_string(index=False))
print(w[(w.first_valid.astype(str) == "1") & (w.attempts.astype(int) > 1)][["model", "problem", "sample", "chain", "first_status", "final_status", "stop"]].head(20).to_string(index=False))

print("\n=== I. cost per trial and per correct answer (USD, from costs.csv merged), 4 families")
t4c = t4.assign(cost=pd.to_numeric(t4.cost_usd, errors="coerce"), tok=pd.to_numeric(t4.input_tokens, errors="coerce") + pd.to_numeric(t4.output_tokens, errors="coerce"),
                sec=pd.to_numeric(t4.seconds, errors="coerce"))
cc = t4c.groupby(["model", "method"]).agg(n=("correct", "size"), correct=("correct", "sum"), cost=("cost", "sum"), tok=("tok", "sum"), missing_cost=("cost", lambda s: int(s.isna().sum())), sec=("sec", "median"))
cc["usd_per_trial"] = (cc.cost / cc.n).round(4); cc["usd_per_correct"] = (cc.cost / cc.correct).round(4); cc["tok_per_trial"] = (cc.tok / cc.n).round(0)
print(cc.to_string())
print("total cost 4 families: %.2f USD ; all models incl. gemini/qwen: %.2f" % (cc.cost.sum(), pd.to_numeric(tb.cost_usd, errors="coerce").sum()))

print("\n=== J. JS array-callback regex on final program by last chain status (4 families)")
print(pd.crosstab(w["last"].map(lambda s: "pass" if s == "pass" else ("wrong_distribution" if s == "wrong_distribution" else "no valid result")), w.js_array).to_string())

print("\n=== K. extra families tier T4 gaps")
for m in ["gemini", "qwen"]:
    x = tb[(tb.model == m) & (tb.tier == "T4")].pivot_table(index=["problem", "sample"], columns="method", values="correct", aggfunc="first")
    print(m, "T4 n=%d direct %.1f web %.1f gap %+.1f" % (len(x), 100 * x.Direct.mean(), 100 * x.WebPPL.mean(), 100 * (x.WebPPL - x.Direct).mean()))
