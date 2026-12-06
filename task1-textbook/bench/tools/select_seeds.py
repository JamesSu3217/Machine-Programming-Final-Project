"""Seed selection for the Task 1 benchmark (CONSTRUCTION_PLAN.md, section 5).

Rules, not model results: this script never calls a model. It builds a candidate pool, merges duplicates,
applies automatic and manual exclusions, and draws seeds in a fixed pseudo-random order under per-source
quotas. Every candidate ends up in the log with its status and reason.

usage (inside task1-textbook/):
  python3 -I bench/tools/select_seeds.py pool   # rebuild bench/selection/pool.csv (+ dup_suggestions.csv)
  python3 -I bench/tools/select_seeds.py draw   # write bench/logs/selection.csv and selection_meta.json
  python3 -I bench/tools/select_seeds.py draw --dry-run --extra-review FILE
      # try proposed review rows (FILE, same columns as review.csv, read after review.csv) without writing
      # anything; prints which seeds would leave and which would come in

Inputs
- survey/inventory/*_blocks.jsonl     code blocks of probmods, problang, agentmodels, forestdb
- bench/selection/gs_exercises.csv    Grinstead & Snell exercises (bench/tools/extract_gs.py)
- materials/bnlearn/*.bif             Bayesian networks
- bench/selection/own_candidates.csv  our own designs (cand_id,category,title,note); add rows by hand
- pilot/problems/problems.json, schemeB-pilot/hard/problems.json   the 26 pilot problems; since 2026-11-21 they are
                                      ordinary candidates of the source they were adapted from (no fixed seeds)
- bench/selection/quotas.json         random seed and per-source quotas
- bench/selection/review.csv          manual decisions, one row per touched candidate:
    cand_id, group, category, exclude, note
    group    put candidates that are the same model in one group (any shared name)
    category compute / nested / process, overrides the automatic guess
    exclude  a reason excludes the candidate; "keep" cancels an automatic exclusion
- bench/selection/eligibility.csv     eligibility review of the drawn seeds (after the draw), one row per seed:
    cand_id, verdict, reason
    verdict  keep / drop; reason says why (for keep: how to build the problem, e.g. "write from the full model")
How to review, two stages:
1. Duplicates and automatic exclusions (before the draw is final): put the decision in review.csv (exclude
   reason or group) and run `draw` again; the next candidate of the same source takes the free slot.
2. Eligibility (after the draw, decided 2026-11-16): read every drawn seed and record keep/drop in
   eligibility.csv. A dropped seed keeps its slot and its group, so nothing comes in to replace it and the
   other selections stay where they were (status "dropped"). Drop low-quality seeds (proofs, pure matrix
   algebra, trivial forward demos), seeds whose text is incomplete, seeds that cannot become a self-contained,
   exactly enumerable problem, and suspected duplicates of a seed ranked earlier (of the two, the later-ranked
   one is dropped; pilot problems get no preference). More seeds are added only
   by raising a quota on purpose; drawn seeds without an eligibility row are reported as unreviewed.

Draw rules
- Every candidate, the pilot problems included, is drawn by the same rules; there are no fixed seeds
  (Yibo, 2026-11-21: no special set, so that nothing in the bench is picked by Claude).
- Each group (one model) gets at most one drawn seed.
  A scaled-up second seed of the same model is added by hand later, not drawn.
- The order is a hash of (random seed, cand_id), so adding candidates later does not reshuffle the rest.
"""
import csv, difflib, glob, hashlib, json, math, os, re, sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # task1-textbook/
sys.path.insert(0, os.path.join(ROOT, "survey"))
import analyze  # noqa: E402  (survey/analyze.py: load, families)

INV = os.path.join(ROOT, "survey", "inventory")
SEL = os.path.join(ROOT, "bench", "selection")
LOGS = os.path.join(ROOT, "bench", "logs")
POOL = os.path.join(SEL, "pool.csv")
REVIEW = os.path.join(SEL, "review.csv")
ELIG = os.path.join(SEL, "eligibility.csv")
QUOTAS = os.path.join(SEL, "quotas.json")
OWN = os.path.join(SEL, "own_candidates.csv")
GS = os.path.join(SEL, "gs_exercises.csv")

CODE_SOURCES = [("probmods", "probmods2_blocks.jsonl"), ("problang", "problang_blocks.jsonl"),
                ("agentmodels", "agentmodels_blocks.jsonl"), ("forestdb", "forestdb_blocks.jsonl")]
POOL_FIELDS = ["cand_id", "source", "kind", "category", "group", "auto_exclude", "note",
               "file", "line", "heading", "n_blocks", "title"]

DEMO = re.compile(r"timing|performance|prologue|codebox|plotting|visuali[sz]|taster|sampling from random variables|"
                  r"creating your own agents|guide library|bonus exercise", re.I)
PROCESS = re.compile(r"sequen|markov|walk|urn|polya|process|observing|hmm|stochastic recursion|time series|"
                     r"gambler|random walk", re.I)
PART_LABEL = re.compile(r"^\(?[a-z0-9]{1,2}\)\s*$", re.I)    # "a)", "(b)", "3)"
TUTORIAL_FILE = re.compile(r"2-webppl\.md|app-06-intro-to-webppl\.md|appendix-js-basics\.md|app-07-function-glossary")
GENERIC_HEADING = re.compile(r"^(\(?[a-z0-9]{1,2}\)|exercise\s+[\d.]+[a-z]?\)?|bonus.*|\s*)$", re.I)  # "a)", "Exercise 2.3", ""
# Grinstead & Snell cross references: "Exercise 13", "Exercises 9 and 10", "Exercise 12 of Section 4.1",
# "the preceding exercise", "Example 11.6"
# (the PDF text keeps line-break hyphens, e.g. "Exam- ple 11.1")
GS_EXERCISE_REF = re.compile(r"Exer-?\s*cises?\s+(?P<nums>\d+(?:\s*(?:,|and|or)\s*\d+)*)"
                             r"(?:\s+(?:of|in)\s+Section\s+(?P<sec>\d+\.\d+))?")
GS_PRECEDING = re.compile(r"\b(?:preceding|previous|last)\s+exer-?\s*cise", re.I)
GS_EXAMPLE_REF = re.compile(r"Exam-?\s*ple\s+(\d+\.\d+)")
AGENT_LIB = re.compile(r"makeGridWorld|makeBandit|makeMDPAgent|makePOMDPAgent|simulateMDP|simulatePOMDP")


def first_code_line(code):
    return next((l.strip() for l in code.splitlines() if l.strip() and not l.strip().startswith("//")), "")[:80]


def code_candidates():
    """One candidate per model family, for exactly enumerable families and for continuous ones
    (the latter need a discretized version, as H06 and H10 did)."""
    out = []
    for src, fn in CODE_SOURCES:
        blocks = analyze.load(os.path.join(INV, fn))
        for kind, pick in (("exact", lambda b: b["reason"] == "enumerable"),
                           ("needs discretization", lambda b: b["reason"].startswith("continuous"))):
            for fam in analyze.families([b for b in blocks if pick(b)]):
                h = fam[0]
                text = h["file"] + " " + h["heading"]
                notes, excl = [], []
                if src == "probmods" and "inference-algorithms" in h["file"]:
                    excl.append("inference-algorithm demo")
                if DEMO.search(h["heading"]):
                    excl.append("demo or tutorial code")
                if TUTORIAL_FILE.search(h["file"]):
                    excl.append("WebPPL tutorial chapter")
                if src == "agentmodels" and "meetup" in h["file"]:
                    excl.append("talk slides that repeat the book chapters")
                if kind != "exact":
                    notes.append("needs discretization")
                if not any(x["condition"] for x in fam):
                    notes.append("forward model only (no observation)")
                if src == "forestdb" and re.search(r"/20\d\d-", h["file"]):
                    notes.append("course assignment, check quality")
                if any(AGENT_LIB.search(x["code"]) for x in fam):
                    notes.append("uses webppl-agents; the reference must be rewritten without the library")
                nested = any(x["nested"] for x in fam)
                category = "nested" if nested else ("process" if PROCESS.search(text) else "compute")
                rel = h["file"][len(src) + 1:] if h["file"].startswith(src + "/") else h["file"]
                out.append({"cand_id": "%s:%s:%s" % (src, rel, h["line"]),
                            "source": src, "kind": kind, "category": category, "auto_exclude": "; ".join(excl),
                            "note": "; ".join(notes), "file": h["file"], "line": h["line"],
                            "heading": h["heading"], "n_blocks": len(fam), "title": first_code_line(h["code"]),
                            "_norm": h["norm"]})
    return out


def gs_candidates():
    if not os.path.exists(GS):
        sys.exit("missing %s: run bench/tools/extract_gs.py first" % os.path.relpath(GS, ROOT))
    out = []
    for r in csv.DictReader(open(GS, encoding="utf-8")):
        out.append({"cand_id": r["cand_id"], "source": "gs", "kind": "exact", "category": r["category"],
                    "auto_exclude": r["auto_exclude"], "note": "",
                    "file": "grinstead-snell section " + r["section"], "line": r["number"],
                    "heading": r["section_title"], "n_blocks": "", "title": r["text"][:100], "_text": r["text"]})
    return out


def bif_size(path):
    t = open(path, encoding="utf-8").read()
    card = [int(n) for n in re.findall(r"variable\s+\S+\s*\{\s*type discrete \[ (\d+) \]", t)]
    return len(card), math.log2(math.prod(card)) if card else 0


def bnlearn_candidates():
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, "materials", "bnlearn", "*.bif"))):
        name = os.path.basename(path)[:-4]
        n, bits = bif_size(path)
        note = "%d variables, joint 2^%.1f" % (n, bits)
        if bits > 22:
            note += "; must be cut to a sub-network to stay enumerable"
        out.append({"cand_id": "bnlearn:" + name, "source": "bnlearn", "kind": "exact", "category": "compute",
                    "auto_exclude": "", "note": note, "file": "materials/bnlearn/" + name + ".bif",
                    "line": "", "heading": name, "n_blocks": "", "title": "Bayesian network " + name})
    return out


def own_candidates():
    if not os.path.exists(OWN):
        with open(OWN, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["cand_id", "category", "title", "note"])
        return []
    return [{"cand_id": r["cand_id"], "source": "own", "kind": "exact", "category": r["category"],
             "auto_exclude": "", "note": r.get("note", ""), "file": "", "line": "", "heading": "",
             "n_blocks": "", "title": r["title"]} for r in csv.DictReader(open(OWN, encoding="utf-8"))]


def pilot_candidates():
    """The 26 pilot problems, written with Claude in October 2026. Since 2026-11-21 they are ordinary candidates:
    each belongs to the source it was adapted from ("own" when it has no textbook source) and is grouped with that
    textbook model, so it is drawn only if it comes first in its group's hash order like any other candidate."""
    out = []
    sets = [("pilot", os.path.join(ROOT, "pilot", "problems", "problems.json")),
            ("hard", os.path.join(ROOT, "schemeB-pilot", "hard", "problems.json"))]
    for _, path in sets:
        for p in json.load(open(path, encoding="utf-8")):
            src_text = p["source"]
            if "problang" in src_text:
                source = "problang"
            elif "probmods2" in src_text:
                source = "probmods"
            else:
                source = "own"
            cat = p.get("category", "")
            if ":" in cat:
                category = cat.split(":")[0].strip()
            elif p["id"] in ("P14", "P15", "P16"):
                category = "nested"
            elif p["id"] == "P12":
                category = "process"
            else:
                category = "compute"
            out.append({"cand_id": "pilot:" + p["id"], "source": source, "kind": "exact", "category": category,
                        "auto_exclude": "", "note": "pilot problem (an ordinary candidate); source: " + src_text,
                        "file": "", "line": "", "heading": "", "n_blocks": "", "title": p["title"],
                        "_src": src_text})
    return out


_MD_CACHE = {}


def parent_heading(rel_file, line):
    """Nearest heading above `line` in a probmods2 markdown file that is not a bare part label like 'a)'."""
    path = os.path.join(ROOT, "probmods2", rel_file)
    if path not in _MD_CACHE:
        _MD_CACHE[path] = open(path, encoding="utf-8").read().splitlines() if os.path.exists(path) else []
    lines = _MD_CACHE[path]
    for i in range(min(line, len(lines)) - 1, -1, -1):
        m = re.match(r"^#+\s+(.*\S)", lines[i])
        if m and not PART_LABEL.match(m.group(1).strip()):
            return m.group(1).strip()
    return ""


class DSU:
    def __init__(self):
        self.p = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[max(ra, rb)] = min(ra, rb)


def build_pool():
    code = code_candidates()
    pilots = pilot_candidates()
    cands = code + gs_candidates() + bnlearn_candidates() + own_candidates() + pilots
    ids = [c["cand_id"] for c in cands]
    dup_ids = [k for k, v in Counter(ids).items() if v > 1]
    if dup_ids:
        sys.exit("duplicate candidate ids: %s" % dup_ids[:5])

    dsu = DSU()
    for c in cands:
        dsu.find(c["cand_id"])
    # 1. near-identical code across families and sources (e.g. forestdb copies of problang models)
    suggestions = []
    for i in range(len(code)):
        for j in range(i + 1, len(code)):
            a, b = code[i]["_norm"], code[j]["_norm"]
            sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
            if sm.quick_ratio() < 0.5:
                continue
            r = sm.ratio()
            if r >= 0.75:
                dsu.union(code[i]["cand_id"], code[j]["cand_id"])
            elif r >= 0.5:
                suggestions.append((round(r, 3), code[i]["cand_id"], code[j]["cand_id"],
                                    code[i]["heading"], code[j]["heading"]))
    # 2. the same model written up in several code blocks:
    #    - blocks under the same specific section heading of one file (step-by-step variants of one model)
    #    - all blocks of one forestdb page (each page describes one model)
    #    - a probmods exercise and its solution (exercises/X.md and solutions/X.md, same specific heading)
    by_section = defaultdict(list)
    for c in code:
        heading = c["heading"].strip()
        if c["source"] == "probmods":
            if not heading or PART_LABEL.match(heading):
                heading = parent_heading(c["file"], int(c["line"]))     # "a)" -> "Exercise 2: The Ultimatum Game"
            if heading:                                                  # "Exercise 4" is a valid key within a file
                fname = re.sub(r"^(exercises|solutions)/", "exsol/", c["file"])
                by_section[("probmods", fname, heading.lower())].append(c["cand_id"])
        elif c["source"] == "forestdb":
            by_section[("forestdb", c["file"])].append(c["cand_id"])
        elif heading and not GENERIC_HEADING.match(heading):
            fname = re.sub(r"^(exercises|solutions)/", "exsol/", c["file"])
            by_section[(c["source"], fname, heading.lower())].append(c["cand_id"])
    for ids in by_section.values():
        for other in ids[1:]:
            dsu.union(ids[0], other)
    # 3. pilot problems -> the textbook families they were adapted from (same file, quoted section title)
    #    and scaled-up hard problems -> the pilot problem they scale ("(pilot P06)")
    for p in pilots:
        m = re.search(r"probmods2 (chapters|exercises|solutions)/([\w.\-]+)", p["_src"])
        q = re.search(r"'([^']+)'|\"([^\"]+)\"", p["_src"])
        if m and q:
            fname, phrase = "%s/%s.md" % (m.group(1), m.group(2)), (q.group(1) or q.group(2)).lower()
            for c in code:
                if c["source"] == "probmods" and c["file"] == fname and \
                        (phrase in c["heading"].lower() or c["heading"].lower().replace("example: ", "") in phrase):
                    dsu.union(p["cand_id"], c["cand_id"])
        for ref in re.findall(r"pilot (P\d\d)", p["_src"]):
            dsu.union(p["cand_id"], "pilot:" + ref)
    # 4. Grinstead & Snell exercises that build on another exercise or on a worked example of the book
    #    ("In Exercise 13 ...", "the preceding exercise", "In Example 11.6 ...") ask about the same model
    gs_ids = {c["cand_id"] for c in cands if c["source"] == "gs"}
    for c in cands:
        if c["source"] != "gs":
            continue
        sec, num = re.match(r"gs-([\d.]+)-(\d+)$", c["cand_id"]).groups()
        targets = ["gs-example-" + ex for ex in GS_EXAMPLE_REF.findall(c["_text"])]
        for m in GS_EXERCISE_REF.finditer(c["_text"]):
            targets += ["gs-%s-%02d" % (m.group("sec") or sec, int(n)) for n in re.findall(r"\d+", m.group("nums"))]
        if GS_PRECEDING.search(c["_text"]):
            targets.append("gs-%s-%02d" % (sec, int(num) - 1))
        for t in targets:
            if t in gs_ids or t.startswith("gs-example-"):
                dsu.union(c["cand_id"], t)

    for c in cands:
        c["group"] = dsu.find(c["cand_id"])
    os.makedirs(SEL, exist_ok=True)
    with open(POOL, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=POOL_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(cands)
    with open(os.path.join(SEL, "dup_suggestions.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["similarity", "cand_a", "cand_b", "heading_a", "heading_b"])
        w.writerows(sorted(suggestions, reverse=True))
    if not os.path.exists(REVIEW):
        with open(REVIEW, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["cand_id", "group", "category", "exclude", "note"])

    by_src = Counter(c["source"] for c in cands)
    groups = len({c["group"] for c in cands})
    excl = sum(1 for c in cands if c["auto_exclude"])
    print("candidates: %d (%s)" % (len(cands), ", ".join("%s %d" % kv for kv in sorted(by_src.items()))))
    print("groups after merging near-identical code and pilot sources: %d" % groups)
    print("automatically excluded: %d; pairs to check by hand in dup_suggestions.csv: %d" % (excl, len(suggestions)))
    print("wrote", os.path.relpath(POOL, ROOT))


def order_key(seed, cand_id):
    return hashlib.sha256(("%s:%s" % (seed, cand_id)).encode()).hexdigest()


def draw(dry_run=False, extra_review=None):
    if not os.path.exists(POOL):
        sys.exit("run `pool` first")
    cfg = json.load(open(QUOTAS, encoding="utf-8"))
    seed, quota = cfg["seed"], cfg["source_quota"]
    pool = list(csv.DictReader(open(POOL, encoding="utf-8")))
    review = {r["cand_id"]: r for r in csv.DictReader(open(REVIEW, encoding="utf-8"))} if os.path.exists(REVIEW) else {}
    if extra_review:
        review.update({r["cand_id"]: r for r in csv.DictReader(open(extra_review, encoding="utf-8"))})
    unknown = [k for k in review if k not in {c["cand_id"] for c in pool}]
    if unknown:
        print("warning: review rows for unknown candidates: %s" % unknown[:5])
    elig = {r["cand_id"]: r for r in csv.DictReader(open(ELIG, encoding="utf-8"))} if os.path.exists(ELIG) else {}

    for c in pool:
        r = review.get(c["cand_id"], {})
        c["group"] = r.get("group") or c["group"]
        c["category"] = r.get("category") or c["category"]
        ex = (r.get("exclude") or "").strip()
        c["exclude"] = "" if ex.lower() == "keep" else (("review: " + ex) if ex else
                                                       (("auto: " + c["auto_exclude"]) if c["auto_exclude"] else ""))
        c["review_note"] = r.get("note", "")

    # a source quota is a number, or a {category: number} map that also fixes the category mix of that source
    def cell(c):
        q = quota.get(c["source"])
        return (c["source"], c["category"]) if isinstance(q, dict) else (c["source"], None)

    def cell_quota(key):
        q = quota.get(key[0])
        return q.get(key[1], 0) if isinstance(q, dict) else q

    # forestdb is a community collection of variants: it only contributes models that no other source has
    textbook_groups = {c["group"] for c in pool if c["source"] != "forestdb" and not c["exclude"]}

    if any(c.get("fixed") for c in pool):
        sys.exit("pool.csv still has fixed seeds (old format): run `pool` again")
    used_groups, per_cell, per_source, log = {}, Counter(), Counter(), []
    rank = 0
    for c in sorted(pool, key=lambda c: order_key(seed, c["cand_id"])):
        if c["exclude"]:
            status, reason = "excluded", c["exclude"]
        elif c["source"] not in quota:
            status, reason = "skipped", "no quota for source " + c["source"]
        elif c["group"] in used_groups:
            status, reason = "skipped", "same model as %s, already chosen" % used_groups[c["group"]]
        elif c["source"] == "forestdb" and c["group"] in textbook_groups:
            status, reason = "skipped", "forestdb variant of a model that a textbook source also has"
        elif per_cell[cell(c)] >= cell_quota(cell(c)):
            status, reason = "reserve", "quota full for %s" % "/".join(x for x in cell(c) if x)
        else:
            # an eligibility drop keeps the slot and the group: nothing is drawn in its place
            used_groups[c["group"]] = c["cand_id"]
            per_cell[cell(c)] += 1
            v = elig.get(c["cand_id"], {})
            if v.get("verdict", "").strip() == "drop":
                status, reason = "dropped", "eligibility: " + v.get("reason", "")
            else:
                status, reason = "selected", ""
                per_source[c["source"]] += 1
        rank += 1
        log.append(dict(c, status=status, reason=reason, rank=rank))
    for e in log:
        v = elig.get(e["cand_id"])
        e["eligibility"] = ("%s: %s" % (v["verdict"].strip(), v["reason"])) if v else ""

    # pairs of moderately similar code (dup_suggestions.csv) that both ended up chosen: a person checks these
    chosen_ids = {e["cand_id"] for e in log if e["status"] == "selected"}
    check = defaultdict(list)
    sugg = os.path.join(SEL, "dup_suggestions.csv")
    if os.path.exists(sugg):
        for s in csv.DictReader(open(sugg, encoding="utf-8")):
            if s["cand_a"] in chosen_ids and s["cand_b"] in chosen_ids:
                check[s["cand_a"]].append("%s (%s)" % (s["cand_b"], s["similarity"]))
                check[s["cand_b"]].append("%s (%s)" % (s["cand_a"], s["similarity"]))
    for e in log:
        e["check_dup_with"] = "; ".join(check.get(e["cand_id"], []))

    if dry_run:
        old_path = os.path.join(LOGS, "selection.csv")
        old = {r["cand_id"] for r in csv.DictReader(open(old_path, encoding="utf-8"))
               if r["status"] in ("fixed", "selected")} if os.path.exists(old_path) else set()
        new = {e["cand_id"]: e for e in log if e["status"] == "selected"}
        print("DRY RUN, nothing written. Compared with the current bench/logs/selection.csv:")
        print("would leave (%d):" % len(old - set(new)))
        for cid in sorted(old - set(new)):
            e = next(x for x in log if x["cand_id"] == cid)
            print("  - %-55s %s" % (cid, e["reason"][:70]))
        print("would come in (%d):" % len(set(new) - old))
        for cid in sorted(set(new) - old, key=lambda c: int(new[c]["rank"])):
            e = new[cid]
            print("  + %-55s rank %-4s %-8s %s" % (cid, e["rank"], e["category"],
                                                   (e["heading"] or e["title"])[:45]))
            if e["check_dup_with"]:
                print("      check_dup_with: " + e["check_dup_with"][:110])
        print("by category:", dict(Counter(e["category"] for e in new.values())))
        print("by source (chosen / quota):", ", ".join(
            "%s %d/%d" % (s, per_source[s], sum(q.values()) if isinstance(q, dict) else q) for s, q in sorted(quota.items())))
        return

    os.makedirs(LOGS, exist_ok=True)
    fields = ["rank", "status", "cand_id", "source", "kind", "category", "group", "reason", "check_dup_with", "note",
              "review_note", "eligibility", "file", "line", "heading", "title"]
    with open(os.path.join(LOGS, "selection.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(log)
    pool_sha = hashlib.sha256(open(POOL, "rb").read()).hexdigest()
    review_sha = hashlib.sha256(open(REVIEW, "rb").read()).hexdigest() if os.path.exists(REVIEW) else None
    elig_sha = hashlib.sha256(open(ELIG, "rb").read()).hexdigest() if os.path.exists(ELIG) else None
    meta = {"seed": seed, "source_quota": quota, "pool_sha256": pool_sha, "review_sha256": review_sha,
            "eligibility_sha256": elig_sha,
            "counts": dict(Counter(e["status"] for e in log))}
    json.dump(meta, open(os.path.join(LOGS, "selection_meta.json"), "w"), indent=2)

    chosen = [e for e in log if e["status"] == "selected"]
    dropped = Counter((e["source"], e["category"]) for e in log if e["status"] == "dropped")
    print("seeds: %d (pilot problems among them %d; dropped after the eligibility review %d)" % (
        len(chosen), sum(e["cand_id"].startswith("pilot:") for e in chosen), sum(dropped.values())))
    print("by source (seeds / quota, dropped):")
    for s in sorted(quota):
        q = quota[s]
        total = sum(q.values()) if isinstance(q, dict) else q
        n_drop = sum(n for (src, _), n in dropped.items() if src == s)
        detail = "  (" + ", ".join("%s %d/%d, dropped %d" % (k, per_cell[(s, k)] - dropped[(s, k)], v, dropped[(s, k)])
                                   for k, v in q.items()) + ")" if isinstance(q, dict) else ""
        print("  %-12s %3d / %d, dropped %d%s" % (s, per_source[s], total, n_drop, detail))
    unreviewed = [e["cand_id"] for e in log if e["status"] == "selected" and e["cand_id"] not in elig]
    stale = sorted(k for k in elig if k not in {e["cand_id"] for e in log if e["status"] in ("selected", "dropped")})
    print("drawn seeds without an eligibility row (to review): %d%s" % (
        len(unreviewed), (" " + ", ".join(unreviewed[:8])) if unreviewed else ""))
    if stale:
        print("warning: eligibility rows for candidates that are no longer drawn: %s" % stale[:8])
    print("by category:", dict(Counter(e["category"] for e in chosen)))
    print("needs discretization:", sum("discretization" in e["note"] for e in chosen))
    print("chosen seeds with a possible duplicate to check by hand:", sum(1 for e in chosen if e["check_dup_with"]))
    print("statuses:", dict(Counter(e["status"] for e in log)))
    print("wrote bench/logs/selection.csv and selection_meta.json")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "pool":
        build_pool()
    elif cmd == "draw":
        extra = sys.argv[sys.argv.index("--extra-review") + 1] if "--extra-review" in sys.argv else None
        draw(dry_run="--dry-run" in sys.argv, extra_review=extra)
    else:
        sys.exit(__doc__)
