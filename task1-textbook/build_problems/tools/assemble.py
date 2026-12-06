"""Collect the finished problems into the problem set and check them (CONSTRUCTION_PLAN.md section 5, step 10).

usage (inside task1-textbook/):  python3 -I build_problems/tools/assemble.py

A seed's problem goes in only when every step is done for the current version of its fact list: the fact list is
well formed, its numbers are chosen, it passed the writer's check against the source, the story passed the two
checkers, and the WebPPL and Python answers agree. Everything else is listed with what is missing.

Writes build_problems/problem_set/ in the format of the pilot sets, so that pilot/grader.py and
schemeB-pilot/run_b.py can use it: problems.json (pilot fields plus seed, instance (1 or 2), family, variant, track, target_tier,
tier, writer, checkers, check_result, metrics, status), reference/<id>.wppl with the numbers written in, and
truth.json. "level" is the tier number (1-4).

E4 versions (tools/e4.py) are added for every E4 seed whose e4 check is current and passed: <seed>-e4o (textbook
text) and <seed>-e4n (textbook text, first instance's numbers), variant e4_original / e4_numbers, modes ["direct"]
(they are run only in the direct-answer mode, Yibo 2026-12-03), no reference program; level and tier are the first
instance's.
"""
import json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import facts as FACTS
import story as STORY
import e4 as E4

OUT = os.path.join(C.BUILD, "problem_set")


def gather(sid, seed, a):
    """(problem entry, truth entry) or (None, list of what is missing)."""
    missing = []
    if not os.path.exists(C.fact_path(sid)):
        return None, ["fact list"]
    pr = FACTS.problems(sid)
    if pr:
        missing.append("fact list problems: " + "; ".join(pr))
    f = C.load_facts(sid)
    if not STORY.numbers_ready(f):
        missing.append("numbers")
    if not STORY.factcheck_passed(sid, f):
        missing.append("check against the source (for the current fact list)")
    story_path = os.path.join(C.STORIES, sid + ".json")
    if STORY.story_state(sid, f) != "passed" or not os.path.exists(story_path):
        missing.append("story that passed the checkers (for the current fact list)")
    ans_path = os.path.join(C.ANSWERS, sid + ".json")
    ans = json.load(open(ans_path, encoding="utf-8")) if os.path.exists(ans_path) else None
    if not ans or ans.get("status") != "ok":
        missing.append("agreeing WebPPL and Python answers")
    elif ans["values"] != C.param_values(f):
        missing.append("answers are older than the fact list's numbers (run answers.py again)")
    if missing:
        return None, missing
    values = C.param_values(f)
    result = json.load(open(os.path.join(C.CHECK, sid, "story_result.json"), encoding="utf-8"))
    st = json.load(open(story_path, encoding="utf-8"))
    tier = ans.get("tier")
    entry = {
        "id": sid, "level": int(tier[1]) if tier else 0, "title": f["title"],
        "source": "%s (%s)" % (seed["cand_id"], seed["file"] or "pilot problem"),
        "category": "%s: %s" % (f["category"], f["title"]),
        "description": st["problem"],
        "return_spec": st["return_format"],
        "question": st["question"],
        "query": C.query_of(f, values),
        "reference": C.reference_code(sid, values),
        "seed": C.base_seed(sid), "instance": C.instance_no(sid), "family": seed["group"], "variant": a.get("variant") or "main",
        "track": f["track"],
        "target_tier": f.get("target_tier") or None, "tier": tier,
        "writer": a["writer"], "checkers": [a["checker_1"], a["checker_2"]],
        "check_result": {"factcheck_rounds": len(STORY.factcheck_rounds(sid)), "story_rounds": result["rounds"],
                         "status": result["status"]},
        "metrics": {"hand_computation": ans["hand_computation"], "knobs": ans["knobs"],
                    "enumeration_work": ans["enumeration_work"], "features": ans["features"]},
        "status": "ready",
    }
    truth = {"dist": ans["dist"], "answer": ans["answer"], "seconds": ans["seconds"]}
    return entry, truth


def main():
    seeds, assign = C.seeds(), C.assignments()
    problems, truth, waiting = [], {}, {}
    for sid in assign:
        if not os.path.exists(C.fact_path(sid)):
            continue
        entry, t = gather(sid, seeds[C.base_seed(sid)], assign[sid])
        if entry:
            problems.append(entry)
            truth[sid] = t
        else:
            waiting[sid] = t
    main_by_id = {p["id"]: p for p in problems}
    e4_waiting = []
    for seed in E4.e4_seeds():
        got = E4.ready(seed)
        if not got:
            e4_waiting.append(seed)
            continue
        entries, t = got
        base = main_by_id.get(seed) or {}
        for x in entries:
            problems.append({
                "id": x["id"], "level": base.get("level", 0), "title": base.get("title", seed), "source": x["e4_source"],
                "category": base.get("category"), "description": x["description"], "return_spec": None,
                "question": x["question"], "query": None, "reference": None, "seed": seed, "instance": None,
                "family": seeds[seed]["group"], "variant": x["variant"], "track": "basic", "target_tier": None,
                "tier": base.get("tier"), "writer": None, "checkers": [], "check_result": None, "metrics": None,
                "modes": ["direct"], "status": "ready"})
        truth.update(t)
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "reference"))
    for p in problems:
        if p["reference"] is not None:
            open(os.path.join(OUT, "reference", p["id"] + ".wppl"), "w", encoding="utf-8").write(p["reference"])
    json.dump(problems, open(os.path.join(OUT, "problems.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(truth, open(os.path.join(OUT, "truth.json"), "w", encoding="utf-8"), indent=1, sort_keys=True)
    started = sum(1 for s in assign if os.path.exists(C.fact_path(s)))
    n_e4 = sum(1 for p in problems if p["variant"].startswith("e4_"))
    print("problem set: %d ready (%d instances + %d E4 versions), %d started and not finished, %d instances not started" % (
        len(problems), len(problems) - n_e4, n_e4, len(waiting), len(assign) - started))
    if e4_waiting:
        print("  E4 seeds without a current, passed e4 check: " + ", ".join(e4_waiting))
    for sid, miss in waiting.items():
        print("  %s waiting for: %s" % (sid, "; ".join(miss)))
    from collections import Counter
    for k in (1, 2):
        ps = [p for p in problems if p["instance"] == k and p["variant"] == "main"]
        print("instance %d ready by track:" % k, dict(Counter(p["track"] for p in ps)),
              "by tier:", dict(Counter(p["tier"] or "pending" for p in ps)))
    print("wrote", os.path.relpath(OUT, C.ROOT))


if __name__ == "__main__":
    main()
