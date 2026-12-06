"""The two comparisons and the story (CONSTRUCTION_PLAN.md section 5, steps 4b, 5, 8, 9). No model solves the
problem or writes code in any of these calls.

usage (inside task1-textbook/):
  python3 -I build_problems/tools/story.py factcheck S07   # step 4b: the writer compares the fact list with the source
  python3 -I build_problems/tools/story.py write S07       # steps 5, 8, 9: story, two checkers, revisions
  python3 -I build_problems/tools/story.py status [S07 ...]

factcheck: one round per run, with the writer family's thinking-on config. "problems" means Claude fixes the
  fact list and runs factcheck again; after 3 rounds with problems the seed goes to Yibo.
write: needs a passed factcheck and chosen numbers. The writer (thinking off) sees only the fact list and the
  return format, never the source, and replies with the story, its final question and the return format rewritten
  with the story's names (stories/<seed>.json). Each round, a script first checks that every number of the fact list appears in the text; if one is
  missing the round ends there; otherwise the two checker families (thinking on) compare the text with the fact
  list. Each checker must go fact by fact: for every fact shown, for Q and for the return format it quotes the
  sentences of the text that state it and says "same", "differs" or "missing" (Yibo, 2026-11-28: before this,
  Claude and GPT often answered "ok" in a second without reasoning); a reply without an entry for every fact is a
  format error, and a fact marked "differs" or "missing" counts as an issue even if the checker listed none for it.
  With no issues the story passes; otherwise the writer revises it and the next round starts. After 3
  rounds with issues the seed goes to Yibo. At most 1 + 2 revisions + 6 checks = 9 calls, plus 3 fact checks.
Every exchange is kept in build_problems/check/<seed>/, every call in logs/calls.jsonl, every verdict in logs/check.csv.
A passed check counts only for the fact list it saw (its text with the numbers filled in, and the return format)
and for the prompts it used (a fingerprint of the prompt files). If either changes afterwards (new numbers, or an
improved prompt), the next run moves that check's files into check/<seed>/superseded_<time>/ and checks again from
round 1; the story check starts over the same way. So every finished problem went through the same prompts.
The story step keeps two fingerprints: the writer's prompts and the checkers' prompts. When only the checkers'
prompts changed, the finished story is kept (it becomes round 1, "story_v1_from" names where it came from) and only
the checks run again; a revision, if the new checks find issues, goes back to the writer as usual.
"""
import csv, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

ISSUE_TYPES = {"missing", "wrong", "extra", "ambiguous", "question", "return_format"}
FACT_STATUSES = {"same", "differs", "missing"}
FACTCHECK_PROMPTS = ["factcheck_system", "factcheck_user"]
WRITE_PROMPTS = ["story_system", "story_user", "revise_user", "tables_writer"]     # what the writer sees
CHECK_PROMPTS = ["check_system", "check_user", "tables_checker"]                    # what the checkers see
STORY_PROMPTS = ["story_system", "story_user", "revise_user", "check_system", "check_user", "tables_writer",
                 "tables_checker"]                                                  # all of them (kept in results)


def cdir(seed_id):
    d = os.path.join(C.CHECK, seed_id)
    os.makedirs(d, exist_ok=True)
    return d


def log_check(row):
    path = os.path.join(C.LOGS, "check.csv")
    os.makedirs(C.LOGS, exist_ok=True)
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["time", "seed", "step", "round", "family", "verdict", "n_issues", "note"])
        if new:
            w.writeheader()
        w.writerow(dict(row, time=C.now()))


def numbers_ready(f):
    return all(p["kind"] == "fixed" or p.get("value") is not None for p in f["params"].values())


def factcheck_rounds(seed_id):
    d = cdir(seed_id)
    return sorted(n for n in os.listdir(d) if n.startswith("factcheck_round") and n.endswith("_result.json"))


def archive(seed_id, names, why, extra=()):
    """Move superseded files into check/<seed>/superseded_<time>/ (with a note saying why), so nothing is lost."""
    d = cdir(seed_id)
    sub = os.path.join(d, "superseded_" + time.strftime("%Y%m%d-%H%M%S"))
    os.makedirs(sub, exist_ok=True)
    for n in names:
        shutil.move(os.path.join(d, n), os.path.join(sub, n))
    for path in extra:
        if os.path.exists(path):
            shutil.move(path, os.path.join(sub, "final_" + os.path.basename(path)))
    open(os.path.join(sub, "why.txt"), "w", encoding="utf-8").write(why + "\n")
    print("%s  %s; earlier files moved to %s" % (seed_id, why, os.path.relpath(sub, C.ROOT)))
    return sub


def factcheck_state(seed_id, f=None):
    """'pending' (no round yet), 'open' (last round found problems), 'passed', or 'stale' (passed, but the fact
    list has changed since; or any round made with prompts that have changed since)."""
    rounds = factcheck_rounds(seed_id)
    if not rounds:
        return "pending"
    last = json.load(open(os.path.join(cdir(seed_id), rounds[-1]), encoding="utf-8"))
    if last.get("prompts") != C.prompts_hash(FACTCHECK_PROMPTS):
        return "stale"                       # the check's prompts changed since: the earlier rounds no longer count
    if not last["passed"]:
        return "open"
    f = f or C.load_facts(seed_id)
    same = (last.get("fact_list") == C.render_facts(f, with_changes=True)
            and last.get("prompts") == C.prompts_hash(FACTCHECK_PROMPTS))
    return "passed" if same else "stale"


def factcheck_passed(seed_id, f=None):
    return factcheck_state(seed_id, f) == "passed"


def story_inputs(f):
    """What the writer and the checkers see: the fact list with the numbers filled in, and the return format."""
    return C.render_facts(f), C.render_text(f["return_spec"], C.param_values(f))


def story_state(seed_id, f=None):
    """'pending', 'passed', 'needs_yibo', 'stale' (finished for an earlier fact list or earlier writer prompts:
    the story is written again) or 'recheck' (only the check prompts changed: the story is kept and checked again)."""
    rp = os.path.join(C.CHECK, seed_id, "story_result.json")
    if not os.path.exists(rp):
        return "pending"
    r = json.load(open(rp, encoding="utf-8"))
    facts_text, spec = story_inputs(f or C.load_facts(seed_id))
    if r.get("fact_list") != facts_text or r.get("return_spec") != spec:
        return "stale"
    if r.get("write_prompts") != C.prompts_hash(WRITE_PROMPTS):
        return "stale"
    if r.get("check_prompts") != C.prompts_hash(CHECK_PROMPTS):
        return "recheck"
    return r["status"]


def factcheck(seed_id):
    cfg, a, f = C.config(), C.assignments()[seed_id], C.load_facts(seed_id)
    if not numbers_ready(f):
        sys.exit("%s  numbers not chosen yet: run draw_numbers.py first" % seed_id)
    state = factcheck_state(seed_id, f)
    if state == "passed":
        print("%s  fact list already passed the check against the source" % seed_id)
        return True
    if state == "stale":
        archive(seed_id, [n for n in os.listdir(cdir(seed_id)) if n.startswith("factcheck_round")],
                "the prompts changed, or the fact list changed after it passed the check against the source")
    n = len(factcheck_rounds(seed_id)) + 1
    if n > cfg["max_factcheck_rounds"]:
        print("%s  %d rounds used: hand this seed to Yibo" % (seed_id, cfg["max_factcheck_rounds"]))
        return False
    family = a["writer"]
    user = C.prompt("factcheck_user").replace("{SOURCE}", C.dossier(seed_id)).replace(
        "{FACTS}", C.render_facts(f, with_changes=True))
    _, js, rec = C.call_model(cfg["factcheck_config"].format(family=family), C.prompt("factcheck_system"), user,
                              seed_id, "factcheck", save_dir=cdir(seed_id), tag="factcheck_round%d" % n,
                              max_attempts=cfg["max_attempts_per_call"], want_json=True)
    probs = [p for p in js.get("problems") or [] if isinstance(p, dict) and (p.get("issue") or "").strip()]
    passed = not probs
    json.dump({"round": n, "family": family, "passed": passed, "verdict": js.get("verdict"), "problems": probs,
               "fact_list": C.render_facts(f, with_changes=True), "prompts": C.prompts_hash(FACTCHECK_PROMPTS)},
              open(os.path.join(cdir(seed_id), "factcheck_round%d_result.json" % n), "w", encoding="utf-8"),
              indent=2, ensure_ascii=False)
    log_check({"seed": seed_id, "step": "factcheck", "round": n, "family": family,
               "verdict": "ok" if passed else "problems", "n_issues": len(probs), "note": ""})
    print("%s  factcheck round %d by %s: %s" % (seed_id, n, family, "passed" if passed else "%d problem(s)" % len(probs)))
    for p in probs:
        print("    - [%s] %s | source: %s" % (p.get("fact_id"), p.get("issue"), (p.get("source_quote") or "")[:120]))
    return passed


def to_float(x):
    try:
        return float(x)
    except ValueError:
        return None


def missing_numbers(f, story):
    """Numbers of the fact list (table facts excepted: a script inserts those) that the text does not contain, in digits
    or, for whole numbers, in English words (since 2026-12-01)."""
    values = C.param_values(f)
    texts = ([C.render_text(x["text"], values) for x in f["facts"] if not x.get("table")]
             + [C.render_text(f["question"]["text"], values)])
    labels = f.get("labels")
    need = {to_float(n) for t in texts for n in C.numbers_in(C.strip_labels(t, labels))}
    plain = C.strip_labels(story, labels)
    have = {to_float(n) for n in C.numbers_in(plain) + C.number_words(plain)}   # digits, or whole numbers in words
    return sorted(x for x in need if not any(abs(x - h) < 1e-9 for h in have))


def valid_issues(js):
    good, bad = [], []
    for i in js.get("issues") or []:
        if not isinstance(i, dict):
            continue
        ok = (i.get("type") in ISSUE_TYPES and (i.get("fact_id") or "").strip() and (i.get("explanation") or "").strip()
              and (i.get("type") == "missing" or (i.get("text_quote") or "").strip()))
        (good if ok else bad).append(i)
    return good, bad


def check_parser(f):
    """Reply parser for a story check (Yibo, 2026-11-28): the reply must compare the text with every fact shown
    (table facts of bnlearn seeds are not shown), with Q and with the return format, one entry each; otherwise it
    is a format error and the call is retried."""
    ids = [x["id"] for x in f["facts"] if not x.get("table")] + ["Q", "RETURN_FORMAT"]
    def parse(text):
        js = C.extract_json(text)
        if not isinstance(js, dict) or not isinstance(js.get("facts"), list):
            return None
        got = {}
        for e in js["facts"]:
            if not isinstance(e, dict) or e.get("status") not in FACT_STATUSES:
                return None
            if e["status"] != "missing" and not (e.get("text_quote") or "").strip():
                return None
            got[str(e.get("fact_id", "")).strip()] = e
        return js if all(i in got for i in ids) else None
    return parse


def unexplained(js, good):
    """Facts the checker marked 'differs' or 'missing' in its fact-by-fact list without listing an issue for
    them: they count as issues too, so the writer sees them."""
    covered = {str(i.get("fact_id", "")).strip() for i in good}
    out = []
    for e in js.get("facts") or []:
        fid = str(e.get("fact_id", "")).strip()
        if e.get("status") in ("differs", "missing") and fid not in covered:
            kind = ("return_format" if fid == "RETURN_FORMAT" else "question" if fid == "Q"
                    else "missing" if e["status"] == "missing" else "wrong")
            out.append({"type": kind, "fact_id": fid, "text_quote": e.get("text_quote", ""),
                        "explanation": "in its fact-by-fact comparison the checker marked this fact as '%s'"
                                       % e["status"]})
    return out


def fmt_issues(issues):
    return "\n".join('- [%s] fact %s: "%s" -- %s' % (i.get("type"), i.get("fact_id"), i.get("text_quote", ""),
                                                     i.get("explanation", "")) for i in issues)


def parse_story(text):
    """{"problem", "question", "return_format"} from a writer reply, or None when the form is wrong or the
    question is not copied from the end of the problem text."""
    import re
    m = re.search(r"PROBLEM:\s*(.*?)\s*QUESTION:\s*(.*?)\s*RETURN FORMAT:\s*(.*)\s*$", text or "", re.S)
    if not m:
        return None
    problem, question, ret = (x.strip() for x in m.groups())
    norm = lambda t: " ".join(t.split()).lower()
    if not problem or not question or not ret or norm(question) not in norm(problem):
        return None
    return {"problem": problem, "question": question, "return_format": ret}


MARK = "[TABLES]"


def table_ids(f):
    ids = [x["id"] for x in f["facts"] if x.get("table")]
    return "" if not ids else ids[0] if len(ids) == 1 else "%s to %s" % (ids[0], ids[-1])


def prompt_parts(f):
    """(facts shown to writer and checkers, extra writer note, extra checker note, reply parser). For bnlearn seeds
    the table facts are left out and the writer must put one [TABLES] line before the question (Yibo, 2026-11-23)."""
    ids = table_ids(f)
    if not ids:
        return C.render_facts(f), "", "", parse_story
    def parse(text):
        st = parse_story(text)
        if not st:
            return None
        p = st["problem"]
        if p.count(MARK) != 1 or MARK not in [line.strip() for line in p.splitlines()]:
            return None
        norm = lambda t: " ".join(t.split()).lower()
        if norm(p).find(MARK.lower()) > norm(p).rfind(norm(st["question"])):
            return None
        return st
    return (C.render_facts(f, skip_tables=True), C.prompt("tables_writer").replace("{TABLE_IDS}", ids),
            C.prompt("tables_checker").replace("{TABLE_IDS}", ids), parse)


def final_story(f, st):
    """What tested models see: for bnlearn seeds the [TABLES] line becomes the tables (bif.tables_text)."""
    if not table_ids(f):
        return st
    import bif
    lines = [bif.tables_text(f) if line.strip() == MARK else line for line in st["problem"].splitlines()]
    return dict(st, problem="\n".join(lines), problem_written=st["problem"])


def story_text(st):
    return "PROBLEM:\n%s\nQUESTION:\n%s\nRETURN FORMAT:\n%s\n" % (st["problem"], st["question"], st["return_format"])


def write(seed_id, recheck=False):
    cfg, a, f = C.config(), C.assignments()[seed_id], C.load_facts(seed_id)
    d = cdir(seed_id)
    result_path = os.path.join(d, "story_result.json")
    story_path = os.path.join(C.STORIES, seed_id + ".json")
    state = story_state(seed_id, f)
    if recheck and state == "needs_yibo":
        state = "recheck_numbers"                 # Yibo, 2026-12-01: keep the last story, check it again from round 1
    if state in ("passed", "needs_yibo"):
        r = json.load(open(result_path, encoding="utf-8"))
        print("%s  story already finished: %s after %d round(s)" % (seed_id, r["status"], r["rounds"]))
        return r["status"] == "passed"
    if not numbers_ready(f):
        sys.exit("%s  numbers not chosen yet: run draw_numbers.py first" % seed_id)
    if not factcheck_passed(seed_id, f):
        sys.exit("%s  the fact list has not passed the check against the source: run factcheck first" % seed_id)
    earlier = [n for n in os.listdir(d) if n.startswith(("story_", "check_r"))]
    carried, carried_from = None, None
    if state == "recheck_numbers":
        carried = json.load(open(result_path, encoding="utf-8"))["final"]
        carried_from = archive(seed_id, earlier, "the script's number check now also accepts whole numbers written in "
                               "words (Yibo, 2026-12-01); the last story is kept and checked again from round 1",
                               extra=[story_path] if os.path.exists(story_path) else [])
    elif state == "recheck":
        carried = json.load(open(result_path, encoding="utf-8"))["final"]
        carried_from = archive(seed_id, earlier, "the check prompts changed after the story was finished; the story "
                               "is kept and checked again from round 1 with the new check prompts", extra=[story_path])
    elif state == "stale":
        archive(seed_id, earlier, "the fact list or the writer's prompts changed after the story was finished",
                extra=[story_path])
    elif earlier:
        archive(seed_id, earlier, "an earlier run stopped before the story was finished")
    facts_text, spec = story_inputs(f)                  # the whole fact list, kept to tell when the story is stale
    shown, note_writer, note_checker, parse = prompt_parts(f)
    parse_check = check_parser(f)
    writer = cfg["writer_config"].format(family=a["writer"])
    system = C.prompt("story_system")
    if carried:
        st = carried
    else:
        user = C.prompt("story_user").replace("{FACTS}", shown).replace("{RETURN_SPEC}", spec) + note_writer
        _, st, _ = C.call_model(writer, system, user, seed_id, "story", save_dir=d, tag="story_v1",
                                max_attempts=cfg["max_attempts_per_call"], validate=parse)
    history = []
    status = "needs_yibo"
    for rnd in range(1, cfg["max_story_rounds"] + 1):
        open(os.path.join(d, "story_v%d.txt" % rnd), "w", encoding="utf-8").write(story_text(st))
        issues = []
        miss = missing_numbers(f, st["problem"])
        if miss:
            issues = [{"type": "missing", "fact_id": "numbers", "text_quote": "",
                       "explanation": "these numbers from the fact list do not appear in the text in digits: %s"
                                      % ", ".join(C.fmt_number(x) for x in miss)}]
            log_check({"seed": seed_id, "step": "story_numbers", "round": rnd, "family": a["writer"],
                       "verdict": "issues", "n_issues": len(miss), "note": "missing numbers"})
        else:
            for fam in (a["checker_1"], a["checker_2"]):
                user = (C.prompt("check_user").replace("{FACTS}", shown).replace("{RETURN_SPEC}", spec)
                        .replace("{STORY}", st["problem"]).replace("{RETURN_FORMAT}", st["return_format"])) + note_checker
                _, js, _ = C.call_model(cfg["checker_config"].format(family=fam), C.prompt("check_system"), user,
                                        seed_id, "story_check", save_dir=d, tag="check_r%d_%s" % (rnd, fam),
                                        max_attempts=cfg["max_attempts_per_call"], validate=parse_check)
                good, bad = valid_issues(js)
                good += unexplained(js, good)
                issues += [dict(i, checker=fam) for i in good]
                log_check({"seed": seed_id, "step": "story_check", "round": rnd, "family": fam,
                           "verdict": "ok" if not good else "issues", "n_issues": len(good),
                           "note": ("%d malformed issue(s) ignored" % len(bad)) if bad else ""})
        history.append({"round": rnd, "issues": issues})
        print("%s  round %d: %s" % (seed_id, rnd, "passed" if not issues else "%d issue(s)" % len(issues)))
        for i in issues:
            print("    - [%s/%s] %s" % (i.get("checker", "script"), i["type"], i["explanation"][:140]))
        if not issues:
            status = "passed"
            break
        if rnd == cfg["max_story_rounds"]:
            break
        user = (C.prompt("revise_user").replace("{FACTS}", shown).replace("{RETURN_SPEC}", spec)
                .replace("{STORY}", st["problem"]).replace("{QUESTION}", st["question"])
                .replace("{RETURN_FORMAT}", st["return_format"]).replace("{ISSUES}", fmt_issues(issues))) + note_writer
        _, st, _ = C.call_model(writer, system, user, seed_id, "revise", save_dir=d, tag="story_v%d" % (rnd + 1),
                                max_attempts=cfg["max_attempts_per_call"], validate=parse)
    json.dump({"status": status, "rounds": len(history), "writer": a["writer"],
               "checkers": [a["checker_1"], a["checker_2"]], "history": history, "final": st,
               "story_v1_from": os.path.relpath(carried_from, C.ROOT) if carried_from else None,
               "fact_list": facts_text, "return_spec": spec, "prompts": C.prompts_hash(STORY_PROMPTS),
               "write_prompts": C.prompts_hash(WRITE_PROMPTS), "check_prompts": C.prompts_hash(CHECK_PROMPTS)},
              open(result_path, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    if status == "passed":
        os.makedirs(C.STORIES, exist_ok=True)
        json.dump(final_story(f, st), open(story_path, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print("%s  story %s after %d round(s)" % (seed_id, status, len(history)))
    return status == "passed"


def status(ids):
    ids = ids or [s for s in C.instances() if os.path.exists(C.fact_path(s))]
    for sid in ids:
        stage = []
        if not os.path.exists(C.fact_path(sid)):
            print("%s  no fact list" % sid)
            continue
        f = C.load_facts(sid)
        stage.append("numbers " + ("chosen" if numbers_ready(f) else "pending"))
        fs = factcheck_state(sid, f)
        stage.append("factcheck " + ("%d round(s), open" % len(factcheck_rounds(sid)) if fs == "open" else
                                     "to redo (older fact list or prompts)" if fs == "stale" else fs))
        ss = story_state(sid, f)
        stage.append("story " + ("finished for an older fact list or older writer prompts" if ss == "stale" else
                                 "to check again with the new check prompts (story kept)" if ss == "recheck" else ss))
        ap = os.path.join(C.ANSWERS, sid + ".json")
        ans = json.load(open(ap, encoding="utf-8")) if os.path.exists(ap) else None
        stage.append("answers " + ("pending" if not ans else "for older numbers" if ans.get("values") != C.param_values(f)
                                   else ans["status"]))
        print("%s  %s" % (sid, "; ".join(stage)))


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("factcheck", "write", "status"):
        sys.exit(__doc__)
    cmd, ids = sys.argv[1], [x for x in sys.argv[2:] if not x.startswith("--")]
    if cmd == "status":
        status(ids)
        return
    ok = True
    for sid in ids:
        ok = (factcheck(sid) if cmd == "factcheck" else write(sid, recheck="--recheck" in sys.argv)) and ok
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
