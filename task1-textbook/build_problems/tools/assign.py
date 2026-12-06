"""Assign, for every seed, the writer family, the two checker families and (for seeds that are scaled up) the
target tier. Rules only, fixed random seed (build_problems/config.json), never any model result.

usage (inside task1-textbook/):  python3 -I build_problems/tools/assign.py
writes build_problems/assignments.csv

- Writer: seeds are grouped by (track, source); inside a group they are taken in hash order and given the six
  families in one shuffled cycle that runs on across groups, so every family writes 12 or 13 problems and
  every group is spread over the families (CONSTRUCTION_PLAN.md section 6).
- Checkers: two of the five families that did not write the problem. Seeds are taken in hash order and each
  gets the two families with the fewest checks so far (ties broken by hash), so every family checks 25 or 26.
- Target tier (track hard_scaled only, decided 2026-11-22): inside each category, half of the seeds in hash
  order aim at T3 and the rest at T4 (with an odd count, T4 gets one more).
Second instances (77 x 2, Yibo 2026-11-30): every seed gets a second instance <seed>-2, written after the first.
- Writer: the family three places further on in the same cycle, so it is never the first instance's writer and every
  family again writes 12 or 13 second instances.
- Checkers: as above, two of the five families that did not write it, with the fewest checks so far counting both
  instances (ties broken by hash), so every family checks 51 or 52 problems in all.
- Target tier (hard seeds): the other side of the T3/T4 line from the first instance's measured tier
  (answers/<seed>.json); basic seeds have none. The first instances' rows are exactly as before.
Sweep instances (experiment E2, Yibo 2026-12-01): build_problems/sweeps.json lists, per chosen seed, the extra sizes
{"<seed>-3": "T3", ...} with their planned tier. Instance k gets the family 1, 2, 4 or 5 places on in the cycle for
k = 3, 4, 5, 6, so the six instances of a seed have six different writers; checkers as above, counting every row so far.
The "variant" column is "main" for the two main-experiment instances and "sweep" for these.
"""
import csv, json, os, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C


def main():
    rs = C.config()["random_seed"]
    seeds = C.seeds()
    cycle = sorted(C.FAMILIES, key=lambda f: C.hkey(rs, "cycle", f))
    groups = {}
    for sid, s in seeds.items():
        groups.setdefault((s["track"], s["source"]), []).append(sid)
    writer, writer2, index, i = {}, {}, {}, 0
    for g in sorted(groups):
        for sid in sorted(groups[g], key=lambda x: C.hkey(rs, "writer", x)):
            writer[sid] = cycle[i % len(cycle)]
            writer2[sid] = cycle[(i + 3) % len(cycle)]
            index[sid] = i
            i += 1
    checkers, load = {}, Counter({f: 0 for f in C.FAMILIES})
    for sid in sorted(seeds, key=lambda x: C.hkey(rs, "checker-order", x)):
        pick = sorted((f for f in C.FAMILIES if f != writer[sid]),
                      key=lambda f: (load[f], C.hkey(rs, "checker", sid, f)))[:2]
        checkers[sid] = sorted(pick, key=lambda f: C.FAMILIES.index(f))
        load.update(pick)
    target = {}
    by_cat = {}
    for sid, s in seeds.items():
        if s["track"] == "hard_scaled":
            by_cat.setdefault(s["category"], []).append(sid)
    for cat, ids in by_cat.items():
        ids = sorted(ids, key=lambda x: C.hkey(rs, "tier", x))
        for k, sid in enumerate(ids):
            target[sid] = "T3" if k < len(ids) // 2 else "T4"

    checkers2 = {}
    for sid in sorted(seeds, key=lambda x: C.hkey(rs, "checker-order-2", x)):
        pick = sorted((f for f in C.FAMILIES if f != writer2[sid]),
                      key=lambda f: (load[f], C.hkey(rs, "checker-2", sid, f)))[:2]
        checkers2[sid] = sorted(pick, key=lambda f: C.FAMILIES.index(f))
        load.update(pick)
    target2 = {}
    for sid, s in seeds.items():
        if s["track"].startswith("hard"):
            tier = json.load(open(os.path.join(C.ANSWERS, sid + ".json"), encoding="utf-8"))["tier"]
            target2[sid] = {"T3": "T4", "T4": "T3"}[tier]

    sweep_path = os.path.join(C.BUILD, "sweeps.json")
    sweeps = json.load(open(sweep_path, encoding="utf-8")) if os.path.exists(sweep_path) else {}
    sweep_rows = {}
    offset = {3: 1, 4: 2, 5: 4, 6: 5}
    for sid in sorted(k for k in sweeps if not k.startswith("_")):
        for iid in sorted(sweeps[sid], key=C.instance_no):
            if C.base_seed(iid) != sid or C.instance_no(iid) not in offset:
                continue
            w = cycle[(index[sid] + offset[C.instance_no(iid)]) % len(cycle)]
            pick = sorted((f for f in C.FAMILIES if f != w), key=lambda f: (load[f], C.hkey(rs, "checker-sweep", iid, f)))[:2]
            load.update(pick)
            sweep_rows[iid] = (w, sorted(pick, key=lambda f: C.FAMILIES.index(f)), sweeps[sid][iid])

    rows = []
    for sid, s in seeds.items():
        base = {"seed_id": sid, "cand_id": s["cand_id"], "source": s["source"], "category": s["category"],
                "track": s["track"], "batch1": s["batch1"]}
        rows.append(dict({"instance": sid}, **base, variant="main", writer=writer[sid], checker_1=checkers[sid][0],
                         checker_2=checkers[sid][1], target_tier=target.get(sid, "")))
        rows.append(dict({"instance": sid + "-2"}, **base, variant="main", writer=writer2[sid],
                         checker_1=checkers2[sid][0], checker_2=checkers2[sid][1], target_tier=target2.get(sid, "")))
        for iid in sorted((k for k in sweep_rows if C.base_seed(k) == sid), key=C.instance_no):
            w, ch, t = sweep_rows[iid]
            rows.append(dict({"instance": iid}, **base, variant="sweep", writer=w, checker_1=ch[0], checker_2=ch[1],
                             target_tier=t))
    with open(C.ASSIGN, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("writers:", dict(Counter(writer.values())), "second instances:", dict(Counter(writer2.values())))
    print("second-instance target tiers:", dict(Counter(target2.values())))
    print("checker load (both instances):", dict(load))
    print("batch1 writers:", dict(Counter(writer[r["seed_id"]] for r in rows if r["batch1"] == "yes")))
    print("target tiers:", dict(Counter((seeds[s]["category"], t) for s, t in target.items())))
    print("wrote", os.path.relpath(C.ASSIGN, C.ROOT))


if __name__ == "__main__":
    main()
