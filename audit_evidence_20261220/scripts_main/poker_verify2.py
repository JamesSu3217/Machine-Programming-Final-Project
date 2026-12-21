import sys, os
import pandas as pd
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 80)
r = os.path.join(sys.argv[1], "poker", "results")
C = pd.read_csv(os.path.join(r, "cases.csv"), keep_default_na=False)
A = pd.read_csv(os.path.join(r, "attempts.csv"), keep_default_na=False)
x = C[(C.dataset == "holdem-v1") & (C.model == "deepseek") & (C.method != "Direct")]
print("DeepSeek off river WebPPL final_status:", x.final_status.value_counts().to_dict(), "correct:", int(x.correct.astype(int).sum()))
x = C[(C.dataset == "holdem-styles-v1") & (C.model == "deepseek") & (C.method != "Direct")]
print("DeepSeek off two-street WebPPL final_status:", x.final_status.value_counts().to_dict())
print("attempts columns:", list(A.columns))
rc = [c for c in A.columns if "reason" in c.lower()]
print("reasoning cols:", rc)
if rc:
    a = A[A.model == "claude-think"].copy(); a["r"] = pd.to_numeric(a[rc[0]], errors="coerce")
    print(a.groupby(["dataset", "method"]).agg(n=("r", "size"), zero=("r", lambda s: int((s == 0).sum())), blank=("r", lambda s: int(s.isna().sum())), med=("r", "median")).to_string())
    for m in ["gpt-think", "deepseek-think", "glm-think", "deepseek", "glm", "claude", "gpt"]:
        a = A[A.model == m].copy(); a["r"] = pd.to_numeric(a[rc[0]], errors="coerce")
        print(m, "n", len(a), "zero", int((a.r == 0).sum()), "blank", int(a.r.isna().sum()), "median", a.r.median())
print("stop values:", A[[c for c in A.columns if c.startswith("stop")][0]].value_counts().to_dict() if [c for c in A.columns if c.startswith("stop")] else "n/a")
print("positions in cases:", sorted(C.position.unique()))
