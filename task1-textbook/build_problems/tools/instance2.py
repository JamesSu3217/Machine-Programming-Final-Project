"""Start a seed's second instance <seed>-2 from its first instance (77 x 2, Yibo 2026-11-30; CONSTRUCTION_PLAN.md
section 5, "second instances").

usage (inside task1-textbook/):
  python3 -I build_problems/tools/instance2.py copy S03 [S04 ...] --redraw   # same size, every number drawn again
  python3 -I build_problems/tools/instance2.py copy S23 [...]                # starting copy for a change of size

Both copy facts/<seed>.json, reference/<seed>.wppl and verify/<seed>.py to <seed>-2 and set the fact list's
"instance" and "target_tier" (from assignments.csv); nothing else of the first instance changes.
--redraw (basic seeds, and hard seeds whose size cannot cross the T3/T4 line): every number that is not fixed is
  emptied and number_rules.differ_from_first is set, so draw_numbers.py draws all of them again: not the same set as
  the first instance's, and with a key answer at least 20% away from the first instance's.
without --redraw (hard seeds whose size changes): the numbers are kept; Claude then changes the size, removes the
  params the smaller size drops and adds the new ones with "value": null, which draw_numbers.py then draws.
bnlearn hard seeds do not use this; bif.py make <seed>-2 writes their second instance (see bif.py).
--as <instance> (sweep instances of experiment E2, 2026-12-01): copy to that instance id instead of <seed>-2, e.g.
  instance2.py copy S69 --as S69-3; the numbers are kept and the size is then changed by hand as for a second instance.
"""
import os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C


def copy(seed_id, redraw, iid=None):
    iid = iid or seed_id + "-2"
    a = C.assignments()
    if iid not in a:
        sys.exit("%s is not in assignments.csv" % iid)
    targets = [C.fact_path(iid), os.path.join(C.REFERENCE, iid + ".wppl"), os.path.join(C.VERIFY, iid + ".py")]
    for t in targets:
        if os.path.exists(t):
            sys.exit("%s exists already" % os.path.relpath(t, C.ROOT))
    f = C.load_facts(seed_id)
    out = {"seed": seed_id, "instance": iid}
    for k, v in f.items():
        if k in ("seed", "numbers_log"):
            continue
        out[k] = v
    out["target_tier"] = a[iid]["target_tier"]
    if redraw:
        for p in out["params"].values():
            if p["kind"] != "fixed":
                p.pop("value", None)
        out.setdefault("number_rules", {})["differ_from_first"] = True
    C.save_facts(iid, out)
    shutil.copyfile(os.path.join(C.REFERENCE, seed_id + ".wppl"), targets[1])
    shutil.copyfile(os.path.join(C.VERIFY, seed_id + ".py"), targets[2])
    print("%s  copied from %s (%s)" % (iid, seed_id, "every number to draw again" if redraw else "numbers kept"))


def main():
    args = sys.argv[1:]
    if len(args) < 2 or args[0] != "copy":
        sys.exit(__doc__)
    target = args[args.index("--as") + 1] if "--as" in args else None
    ids = [x for i, x in enumerate(args[1:], 1) if not x.startswith("--") and args[i - 1] != "--as"]
    if target and (len(ids) != 1 or C.base_seed(target) != ids[0]):
        sys.exit("--as needs exactly one seed and an instance id of that seed")
    for sid in ids:
        copy(sid, "--redraw" in args, target)


if __name__ == "__main__":
    main()
