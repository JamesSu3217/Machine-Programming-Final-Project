"""Independent recomputation of Report/tables/full_results.tex from trial-level CSVs.
Inputs (argv[1]): directory with textbook_trials.csv, dice_trials.csv, poker_trials.csv, team_comparison.csv, gaps.csv
The trial CSVs are byte-identical rebuilds from the branch tips (see audit evidence).
Own bootstrap implementation (numpy), 10,000 cluster resamples, percentile interval.
"""
import sys, os
import numpy as np
import pandas as pd

D = sys.argv[1]
OUT = sys.argv[2]
rng_seed = 20261220

def boot(df, cluster, a, b, draws=10000, seed=rng_seed):
    """cluster bootstrap of 100*mean(b-a); ratio-of-sums estimator like the paper."""
    g = df.groupby(cluster).apply(lambda x: pd.Series({"s": (x[b] - x[a]).sum(), "n": len(x)}))
    s = g["s"].to_numpy(float); n = g["n"].to_numpy(float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(s), size=(draws, len(s)))
    stat = 100.0 * s[idx].sum(1) / n[idx].sum(1)
    return np.percentile(stat, 2.5), np.percentile(stat, 97.5), len(s)

rows = []
# ---------- textbook
tb = pd.read_csv(os.path.join(D, "textbook_trials.csv"), keep_default_na=False)
tb["tokens"] = pd.to_numeric(tb["input_tokens"], errors="coerce").fillna(0) + pd.to_numeric(tb["output_tokens"], errors="coerce").fillna(0)
tb["cost"] = pd.to_numeric(tb["cost_usd"], errors="coerce")
for model in sorted(tb["model"].unique()):
    d = tb[(tb.model == model) & (tb.method == "Direct")].set_index(["problem", "sample"])
    w = tb[(tb.model == model) & (tb.method == "WebPPL")].set_index(["problem", "sample"])
    common = d.index.intersection(w.index)
    j = pd.DataFrame({"seed": d.loc[common, "seed"], "problem": [i[0] for i in common], "tier": d.loc[common, "tier"],
                      "category": d.loc[common, "category"],
                      "direct": d.loc[common, "correct"].astype(int), "first": w.loc[common, "first_correct"].astype(int),
                      "final": w.loc[common, "correct"].astype(int), "first_valid": pd.to_numeric(w.loc[common, "first_valid"]).astype(int),
                      "attempts": w.loc[common, "attempts"].astype(int), "dstatus": d.loc[common, "final_status"],
                      "dtok": d.loc[common, "tokens"], "wtok": w.loc[common, "tokens"],
                      "dcost": d.loc[common, "cost"], "wcost": w.loc[common, "cost"]}).reset_index(drop=True)
    j["task"] = "Textbook"; j["model"] = model.replace("-think", ""); j["setting"] = "On" if model.endswith("-think") else "Off"
    j["cluster"] = j["seed"]
    j["n_direct_files"] = len(d); j["n_web_files"] = len(w)
    rows.append(j)
# ---------- dice
dc = pd.read_csv(os.path.join(D, "dice_trials.csv"), keep_default_na=False)
fam = {"GPT-6.1 Terra": "gpt", "Claude Sonnet 5.5": "claude", "DeepSeek V4.1 Flash": "deepseek", "GLM-5.2": "glm"}
print("dice methods:", dc["method"].value_counts().to_dict())
for (m, s), g in dc.groupby(["model", "setting"]):
    d = g[g.method == "Direct"].set_index("case"); w = g[g.method != "Direct"].set_index("case")
    assert d.index.is_unique and w.index.is_unique, (m, s)
    common = d.index.intersection(w.index)
    j = pd.DataFrame({"problem": common, "tier": d.loc[common, "tier"].values, "cluster": d.loc[common, "position"].values,
                      "direct": d.loc[common, "correct"].astype(int).values, "first": w.loc[common, "first"].astype(int).values,
                      "final": w.loc[common, "correct"].astype(int).values,
                      "first_valid": pd.to_numeric(w.loc[common, "first_valid"]).astype(int).values,
                      "dstatus": d.loc[common, "status"].values, "wstatus": w.loc[common, "status"].values,
                      "dtok": d.loc[common, "total"].astype(float).values, "wtok": w.loc[common, "total"].astype(float).values,
                      "repaired": pd.to_numeric(w.loc[common, "repaired"]).astype(int).values,
                      "recovered": pd.to_numeric(w.loc[common, "recovered"]).astype(int).values})
    j["task"] = "Liar's Dice"; j["model"] = fam[m]; j["setting"] = s
    j["n_direct_files"] = len(d); j["n_web_files"] = len(w)
    rows.append(j)
# ---------- poker
pk = pd.read_csv(os.path.join(D, "poker_trials.csv"), keep_default_na=False)
print("poker methods:", pk["method"].value_counts().to_dict(), "datasets:", pk["dataset"].value_counts().to_dict(), "splits:", pk["split"].value_counts().to_dict())
for (ds, m, s), g in pk.groupby(["dataset", "model", "setting"]):
    d = g[g.method == "Direct"].set_index("case"); w = g[g.method != "Direct"].set_index("case")
    assert d.index.is_unique and w.index.is_unique, (ds, m, s)
    common = d.index.intersection(w.index)
    j = pd.DataFrame({"problem": common, "cluster": d.loc[common, "position"].values,
                      "direct": d.loc[common, "correct"].astype(int).values, "first": w.loc[common, "first"].astype(int).values,
                      "final": w.loc[common, "correct"].astype(int).values,
                      "first_valid": pd.to_numeric(w.loc[common, "first_valid"]).astype(int).values,
                      "dstatus": d.loc[common, "final_status"].values, "wstatus": w.loc[common, "final_status"].values,
                      "dtok": d.loc[common, "total"].astype(float).values, "wtok": w.loc[common, "total"].astype(float).values,
                      "repaired": pd.to_numeric(w.loc[common, "repaired"]).astype(int).values,
                      "recovered": pd.to_numeric(w.loc[common, "recovered"]).astype(int).values,
                      "ddec": pd.to_numeric(d.loc[common, "decision_correct"], errors="coerce").fillna(0).astype(int).values,
                      "wdec": pd.to_numeric(w.loc[common, "decision_correct"], errors="coerce").fillna(0).astype(int).values})
    j["task"] = "Hold'em river" if ds == "holdem-v1" else "Hold'em two-street"; j["model"] = m.replace("-think", ""); j["setting"] = s
    j["n_direct_files"] = len(d); j["n_web_files"] = len(w)
    rows.append(j)

allp = pd.concat(rows, ignore_index=True)
allp.to_csv(os.path.join(OUT, "all_pairs.csv"), index=False)

team = pd.read_csv(os.path.join(D, "team_comparison.csv"), keep_default_na=False)
team["fam"] = team["model"].str.replace("-think", "")
tmap = {("textbook", "E1"): "Textbook", ("liars-dice", "matched-72"): "Liar's Dice", ("texas-holdem", "holdem-v1"): "Hold'em river",
        ("texas-holdem", "holdem-styles-v1"): "Hold'em two-street"}
team["tasklabel"] = [tmap[(a, b)] for a, b in zip(team.task, team.dataset)]
gaps = pd.read_csv(os.path.join(D, "gaps.csv"), keep_default_na=False)

out = []
order = ["Textbook", "Liar's Dice", "Hold'em river", "Hold'em two-street"]
for task in order:
    for model in ["claude", "gpt", "deepseek", "glm", "gemini", "qwen"]:
        for s in ["Off", "On"]:
            j = allp[(allp.task == task) & (allp.model == model) & (allp.setting == s)]
            if not len(j):
                continue
            n = len(j)
            lo, hi, k = boot(j, "cluster", "direct", "final")
            lo1, hi1, _ = boot(j, "cluster", "direct", "first")
            fed = int((j["first_valid"] == 0).sum())
            if "repaired" in j and j["repaired"].notna().any():
                fed_rep = int(j["repaired"].fillna(0).sum()); rec = int(j["recovered"].fillna(0).sum())
            else:
                fed_rep = int((j["attempts"] > 1).sum()); rec = int(((j["final"] == 1) & (j["attempts"] > 1)).sum())
            r = dict(task=task, model=model, setting=s, n=n, clusters=k, direct=int(j.direct.sum()), first=int(j["first"].sum()),
                     final=int(j.final.sum()), first_valid=int(j.first_valid.sum()), fed_back=fed_rep, recovered=rec,
                     direct_pct=round(100 * j.direct.mean(), 1), first_pct=round(100 * j["first"].mean(), 1), final_pct=round(100 * j.final.mean(), 1),
                     runs_pct=round(100 * j.first_valid.mean(), 1),
                     delta_final=round(100 * (j.final - j.direct).mean(), 1), ci_lo=round(lo, 1), ci_hi=round(hi, 1),
                     delta_first=round(100 * (j["first"] - j.direct).mean(), 1), ci1_lo=round(lo1, 1), ci1_hi=round(hi1, 1),
                     tok_ratio=round(j.wtok.sum() / j.dtok.sum(), 2), dtok=int(j.dtok.sum()), wtok=int(j.wtok.sum()),
                     n_direct_files=int(j.n_direct_files.iloc[0]), n_web_files=int(j.n_web_files.iloc[0]))
            t = team[(team.tasklabel == task) & (team.fam == model) & (team.setting == s)]
            if len(t) == 1:
                t = t.iloc[0]
                r.update(team_direct=int(t.direct_correct), team_first=int(t.web_first), team_final=int(t.web_correct), team_first_valid=int(t.first_valid),
                         team_repaired=int(t.repaired), team_recovered=int(t.recovered), team_dtok=int(t.direct_tokens), team_wtok=int(t.web_tokens))
                r["team_match"] = (r["direct"], r["first"], r["final"], r["first_valid"], r["fed_back"], r["recovered"], r["dtok"], r["wtok"]) == \
                                  (r["team_direct"], r["team_first"], r["team_final"], r["team_first_valid"], r["team_repaired"], r["team_recovered"], r["team_dtok"], r["team_wtok"])
            gg = gaps[(gaps.task == task) & (gaps.model == model) & (gaps.setting == s)]
            if len(gg) == 1:
                gg = gg.iloc[0]
                r.update(paper_delta=round(float(gg.delta_pp), 1), paper_lo=round(float(gg.low_pp), 1), paper_hi=round(float(gg.high_pp), 1))
            out.append(r)
res = pd.DataFrame(out)
res.to_csv(os.path.join(OUT, "recomputed_cells.csv"), index=False)
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 60); pd.set_option("display.max_rows", 200)
print(res[["task", "model", "setting", "n", "clusters", "direct_pct", "first_pct", "final_pct", "runs_pct", "fed_back", "recovered", "delta_final", "ci_lo", "ci_hi",
           "paper_delta", "paper_lo", "paper_hi", "tok_ratio", "team_match"]].to_string(index=False))
print()
print("FIRST-ATTEMPT (one generation each) paired difference, own bootstrap:")
print(res[["task", "model", "setting", "n", "direct", "first", "final", "delta_first", "ci1_lo", "ci1_hi", "delta_final", "ci_lo", "ci_hi"]].to_string(index=False))
main4 = res[res.model.isin(["claude", "gpt", "deepseek", "glm"])]
for s in ["Off", "On"]:
    m = main4[main4.setting == s]
    n = m.n.sum()
    print(s, "pairs", n, "pooled direct %.1f first %.1f final %.1f tok ratio %.2f" % (100 * m.direct.sum() / n, 100 * m["first"].sum() / n, 100 * m.final.sum() / n, m.wtok.sum() / m.dtok.sum()),
          "| mean cell delta final %.1f first %.1f" % (m.delta_final.mean(), m.delta_first.mean()),
          "| sign(final): web>dir %d, dir>web %d, overlap %d" % ((m.ci_lo > 0).sum(), (m.ci_hi < 0).sum(), ((m.ci_lo <= 0) & (m.ci_hi >= 0)).sum()),
          "| sign(first): web>dir %d, dir>web %d, overlap %d" % ((m.ci1_lo > 0).sum(), (m.ci1_hi < 0).sum(), ((m.ci1_lo <= 0) & (m.ci1_hi >= 0)).sum()))
    # equal weight per task (macro over the 4 evaluation sets)
    mm = m.groupby("task").agg(direct=("direct", "sum"), first=("first", "sum"), final=("final", "sum"), n=("n", "sum"))
    print("   per-task pooled:", {t: "D %.1f / F1 %.1f / Fin %.1f (n=%d)" % (100 * r.direct / r.n, 100 * r["first"] / r.n, 100 * r.final / r.n, r.n) for t, r in mm.iterrows()})
    print("   macro over 4 sets: direct %.1f first %.1f final %.1f" % (100 * (mm.direct / mm.n).mean(), 100 * (mm["first"] / mm.n).mean(), 100 * (mm.final / mm.n).mean()))
print("total pairs (4 families):", main4.n.sum())
