import sys, os
import numpy as np, pandas as pd
A = pd.read_csv(os.path.join(sys.argv[1], "all_pairs.csv"), keep_default_na=False)
T = A[(A.task == "Textbook") & (A.model.isin(["claude", "gpt", "deepseek", "glm"]))].copy()
for c in ["direct", "first", "final"]: T[c] = T[c].astype(int)
def boot(df, a="direct", b="final", draws=10000, seed=11):
    g = df.assign(d=df[b] - df[a]).groupby("cluster").agg(s=("d", "sum"), n=("d", "size"))
    rng = np.random.default_rng(seed); idx = rng.integers(0, len(g), size=(draws, len(g)))
    st = 100 * g.s.to_numpy()[idx].sum(1) / g.n.to_numpy()[idx].sum(1)
    return np.percentile(st, 2.5), np.percentile(st, 97.5), len(g)
print("category x model, thinking On and Off: delta(final-direct) [95% CI], clusters")
for s in ["On", "Off"]:
    for cat in ["compute", "nested", "process"]:
        out = []
        for m in ["claude", "gpt", "deepseek", "glm"]:
            x = T[(T.setting == s) & (T.category == cat) & (T.model == m)]
            lo, hi, k = boot(x)
            out.append("%s %+.1f [%.1f, %.1f]%s" % (m, 100 * (x.final - x.direct).mean(), lo, hi, "*" if lo > 0 or hi < 0 else ""))
        print(" ", s, cat, "(n=%d, seeds=%d):" % (len(x), k), " | ".join(out))
print("\ntier x model, thinking On: delta final-direct and first-direct")
for tier in ["T1", "T2", "T3", "T4"]:
    out = []
    for m in ["claude", "gpt", "deepseek", "glm"]:
        x = T[(T.setting == "On") & (T.tier == tier) & (T.model == m)]
        lo, hi, k = boot(x); lo1, hi1, _ = boot(x, b="first")
        out.append("%s fin %+.1f [%.1f,%.1f] first %+.1f [%.1f,%.1f]" % (m, 100 * (x.final - x.direct).mean(), lo, hi, 100 * (x["first"] - x.direct).mean(), lo1, hi1))
    print(" ", tier, "(n=%d):" % len(x), " | ".join(out))
# T4 only: restrict to direct-answered
print("\nT4 thinking On: direct status breakdown and conditional comparison")
for m in ["claude", "gpt", "deepseek", "glm"]:
    x = T[(T.setting == "On") & (T.tier == "T4") & (T.model == m)]
    ans = x[x.dstatus.isin(["pass", "wrong_answer"])]
    print("  %-9s n=%d direct %.1f web %.1f | direct no-number %d (%.0f%%) | among direct-answered n=%d: direct %.1f web %.1f" % (
        m, len(x), 100 * x.direct.mean(), 100 * x.final.mean(), len(x) - len(ans), 100 * (len(x) - len(ans)) / len(x), len(ans), 100 * ans.direct.mean(), 100 * ans.final.mean()))
# McNemar-style discordant counts (trial level; not cluster-adjusted)
print("\ndiscordant pairs (web-only correct / direct-only correct), all 16 main cells + first-attempt")
for task in ["Textbook", "Liar's Dice", "Hold'em river", "Hold'em two-street"]:
    for s in ["Off", "On"]:
        out = []
        for m in ["claude", "gpt", "deepseek", "glm"]:
            x = A[(A.task == task) & (A.setting == s) & (A.model == m)]
            d = x.direct.astype(int); f = x.final.astype(int); f1 = x["first"].astype(int)
            out.append("%s %d/%d (first %d/%d)" % (m, int(((f == 1) & (d == 0)).sum()), int(((f == 0) & (d == 1)).sum()), int(((f1 == 1) & (d == 0)).sum()), int(((f1 == 0) & (d == 1)).sum())))
        print("  %-18s %-3s %s" % (task, s, " | ".join(out)))
