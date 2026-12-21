import sys, os
import pandas as pd, numpy as np
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 60); pd.set_option("display.max_rows", 300)
D = pd.read_csv(os.path.join(sys.argv[1], "dice_trials.csv"), keep_default_na=False)
D["correct"] = D["correct"].astype(int)
print("rows", len(D), "cases", D["case"].nunique(), "positions", D["position"].nunique(), "tiers", D.drop_duplicates("case").tier.value_counts().to_dict())
print("source values:", D["source"].value_counts().to_dict())
print("status x correct (WebPPL):"); W = D[D.method != "Direct"]; print(pd.crosstab([W.setting, W.status], W.correct).to_string())
print("status x correct (Direct):"); Dr = D[D.method == "Direct"]; print(pd.crosstab([Dr.setting, Dr.status], Dr.correct).to_string())
print("stop (Direct):"); print(pd.crosstab([Dr.setting, Dr.model], Dr.stop).to_string())
x = W[(W.status == "wrong_distribution") & (W.correct == 1)]
print("wrong_distribution but correct=1:"); print(x[["model", "setting", "case", "target", "prediction", "first", "correct", "first_status", "status"]].to_string(index=False))
x = W[(W.status == "pass") & (W.correct == 0)]
print("pass but correct=0:", len(x))
# tolerance recheck
def tol(p): return max(0.0005, 0.02 * p)
def ok(r):
    if r["prediction"] == "": return 0
    return int(abs(float(r["prediction"]) - float(r["target"])) <= tol(float(r["target"])) + 1e-12)
D["re"] = D.apply(ok, axis=1)
print("own regrade vs stored correct: mismatches =", int((D["re"] != D["correct"]).sum()))
print(D[D["re"] != D["correct"]][["model", "setting", "method", "case", "target", "prediction", "correct", "re", "status"]].to_string(index=False))
# strict 1e-6
D["strict"] = D.apply(lambda r: int(r["prediction"] != "" and abs(float(r["prediction"]) - float(r["target"])) <= 1e-6), axis=1)
print("accuracy under tau vs strict 1e-6:"); print(D.groupby(["model", "setting", "method"])[["correct", "strict"]].sum().unstack("method").to_string())
# GLM thinking-on combined families
SINGLE = ("T1", "T2", "T3", "T4")
g = D[(D.model == "GLM-5.2") & (D.setting == "On") & (~D.tier.isin(SINGLE))]
gd = g[g.method == "Direct"].set_index("case"); gw = g[g.method != "Direct"].set_index("case")
print("GLM on combined: direct correct", gd.correct.sum(), "of", len(gd), "; direct stop:", gd.stop.value_counts().to_dict(), "; status:", gd.status.value_counts().to_dict())
lim = gd[gd.stop.isin(["length", "max_tokens"])].index
print("  direct hit limit on", len(lim), "; output tokens of those min/max:", gd.loc[lim, "output"].astype(float).min(), gd.loc[lim, "output"].astype(float).max(), "; WebPPL correct on those:", int(gw.loc[lim, "correct"].sum()))
print("GLM tokens per question on: direct %.0f web %.0f" % (D[(D.model == "GLM-5.2") & (D.setting == "On") & (D.method == "Direct")].total.astype(float).mean(), D[(D.model == "GLM-5.2") & (D.setting == "On") & (D.method != "Direct")].total.astype(float).mean()))
for m in sorted(D.model.unique()):
    x = D[(D.model == m) & (D.setting == "On") & (~D.tier.isin(SINGLE)) & (D.method == "Direct")]
    print("  ", m, "direct on combined:", int(x.correct.sum()), "/", len(x))
# targets range
t = D.drop_duplicates("case").target.astype(float)
print("target range:", t.min(), t.max(), " n<0.5:", int((t < 0.5).sum()), "n>=0.5:", int((t >= 0.5).sum()))
print("positions per case count distribution:", D.drop_duplicates("case").groupby("position").size().value_counts().sort_index().to_dict())
print("thinking col:", D.thinking.value_counts().to_dict(), "currency:", D.currency.value_counts().to_dict())
print("cost by model/currency:"); print(D.assign(cost=pd.to_numeric(D.cost, errors="coerce")).groupby(["model", "currency"]).cost.sum().round(2).to_string())
