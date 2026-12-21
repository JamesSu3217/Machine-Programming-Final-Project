import sys, os
import pandas as pd, numpy as np
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 80); pd.set_option("display.max_rows", 300)
P = pd.read_csv(os.path.join(sys.argv[1], "poker_trials.csv"), keep_default_na=False)
num = lambda c: pd.to_numeric(P[c], errors="coerce")
P["tvd_re"] = 0.5 * ((num("prediction_win") - num("target_win")).abs() + (num("prediction_tie") - num("target_tie")).abs() + (num("prediction_lose") - num("target_lose")).abs())
P["sum_pred"] = num("prediction_win") + num("prediction_tie") + num("prediction_lose")
P["re"] = ((P.tvd_re <= 0.001 + 1e-12) & ((P.sum_pred - 1).abs() <= 1e-6)).astype(int)
P["correct"] = P["correct"].astype(int)
print("rows", len(P), "| own TVD regrade vs stored correct mismatches:", int((P.re != P.correct).sum()))
print(P[P.re != P.correct][["dataset", "model", "setting", "case", "method", "final_status", "valid", "correct", "tvd", "tvd_re", "sum_pred", "prediction_win", "prediction_tie", "prediction_lose"]].to_string(index=False))
print("final_status x correct:"); print(pd.crosstab([P.dataset, P.method, P.final_status], P.correct).to_string())
print("\nmodel_id:", P.groupby(["model", "model_id"]).size().to_dict())
print("positions:", P.groupby("dataset").position.nunique().to_dict(), "cases:", P.groupby("dataset")["case"].nunique().to_dict(), "policies:", P.groupby("dataset").policy.unique().to_dict())
print("range_size:", sorted(P.range_size.unique()))
for ds in ["holdem-v1", "holdem-styles-v1"]:
    x = P[P.dataset == ds]
    for meth in ["Direct", "Original WebPPL"]:
        y = x[x.method == meth]
        print(ds, meth, "correct %d/%d" % (y.correct.sum(), len(y)), "| by setting:", y.groupby("setting").correct.sum().to_dict(),
              "| strict_pass %d" % pd.to_numeric(y.strict_pass, errors="coerce").fillna(0).sum(), "| textbook_pass %d" % pd.to_numeric(y.textbook_pass, errors="coerce").fillna(0).sum(),
              "| decisions %d" % pd.to_numeric(y.decision_correct, errors="coerce").fillna(0).sum())
x = P[(P.dataset == "holdem-styles-v1")]
print("\ntwo-street by model/setting/method correct:"); print(x.pivot_table(index=["model"], columns=["method"], values="correct", aggfunc="sum").to_string())
# pooled two-street thinking-off delta with board-cluster bootstrap
def boot(df, draws=10000, seed=7):
    piv = df.pivot_table(index=["model", "case", "position"], columns="method", values="correct", aggfunc="first").reset_index()
    piv["d"] = piv["Original WebPPL"] - piv["Direct"]
    g = piv.groupby("position").agg(s=("d", "sum"), n=("d", "size"))
    rng = np.random.default_rng(seed); idx = rng.integers(0, len(g), size=(draws, len(g)))
    st = 100 * g.s.to_numpy()[idx].sum(1) / g.n.to_numpy()[idx].sum(1)
    return 100 * piv.d.mean(), np.percentile(st, 2.5), np.percentile(st, 97.5), len(piv), len(g)
for ds in ["holdem-v1", "holdem-styles-v1"]:
    for s in ["Off", "On"]:
        print(ds, s, "pooled delta %.1f [%.1f, %.1f] n=%d clusters=%d" % boot(P[(P.dataset == ds) & (P.setting == s)]))
# replay probes
W = P[(P.method != "Direct") & (P.correct == 1)]
for ds in ["holdem-v1", "holdem-styles-v1"]:
    y = W[W.dataset == ds]
    print(ds, "correct programs", len(y), "reversed pass", int(pd.to_numeric(y.reversed, errors="coerce").fillna(0).sum()), "reweighted pass", int(pd.to_numeric(y.reweighted, errors="coerce").fillna(0).sum()),
          "both", int(((pd.to_numeric(y.reversed, errors="coerce") == 1) & (pd.to_numeric(y.reweighted, errors="coerce") == 1)).sum()), "blank probes", int((y.reversed == "").sum()))
print("\ndirect failures river:"); d = P[(P.dataset == "holdem-v1") & (P.method == "Direct") & (P.correct == 0)]
print(d[["model", "setting", "case", "final_status", "tvd", "prediction_win", "target_win", "decision_correct", "output"]].to_string(index=False))
