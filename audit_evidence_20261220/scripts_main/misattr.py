import sys, os, pandas as pd
D = pd.read_csv(os.path.join(sys.argv[1], "dice_trials.csv"), keep_default_na=False)
t = {r["case"]: float(r["target"]) for _, r in D.drop_duplicates("case").iterrows()}
C = D[(D.model.str.startswith("Claude")) & (D.method != "Direct") & (D.correct.astype(int) == 0)]
for _, r in C.iterrows():
    twin = r["case"].replace("private_hand", "nonadversarial")
    eq = (twin in t and r["case"].endswith("private_hand") and abs(float(r["prediction"]) - t[twin]) < 1e-6)
    print(r["setting"], r["number"], r["case"], r["tier"], "pred=%.6f target=%.6f" % (float(r["prediction"]), float(r["target"])), "equals-random-twin" if eq else "")
print("private_hand cases:", sorted(c for c in t if c.endswith("private_hand")))
