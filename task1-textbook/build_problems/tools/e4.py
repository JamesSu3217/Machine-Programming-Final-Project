"""E4 contamination versions of the basic seeds with textbook text (CONSTRUCTION_PLAN.md section 5, "E4 子集").

usage (inside task1-textbook/):  python3 -I build_problems/tools/e4.py check S22 [S47 ...]
                                 python3 -I build_problems/tools/e4.py check all
                                 python3 -I build_problems/tools/e4.py status

Each E4 seed gets two extra problems, run only in the direct-answer mode (Yibo, 2026-12-03):
  <seed>-e4o  the textbook's own text (prose and code exactly as printed, the text after the code that shows the
              result left out) plus the main instance's question asked in the textbook's terms;
  <seed>-e4n  the same text with the numbers replaced by the first instance's numbers (Yibo, 2026-12-01).

Claude writes build_problems/e4/<seed>.json:
  seed, source        the seed and where the text comes from ("file, lines a-b" or the G&S exercise)
  source_file         optional: path (from task1-textbook/) of a file the original text must occur in verbatim
  pdf_raw             optional (Grinstead & Snell): the exercise as macOS PDFKit extracts it from
                      materials/grinstead-snell/prob.pdf; the original text must be clean_pdf(pdf_raw)
  original            the textbook text
  question            the question for both versions (question_numbers overrides it for -e4n)
  replacements        [{"old", "new", "param", "count" (default 1), "why" (only for an edit that is not just a
                      number, such as flip() -> flip(0.15) or 'uniformDraw' -> 'categorical')}], applied in
                      order to `original` to make the -e4n text; each "old" must occur exactly "count" times
  answer              how the key answer of each version is computed; one or more methods, all must agree:
                      {"method": "code", "model": "<WebPPL expression sampled by model()>", "query": "<function>",
                       "run_edits": [{"old", "new"}], "blocks": [indices]}: runs the version's own code blocks
                       (all of them, or those listed in blocks; lines starting with viz or print removed, run_edits
                       applied)
                       with exact enumeration;
                      {"method": "reference", "original": {params}, "numbers": {params}}: runs
                       reference/<seed>.wppl with these numbers and the fact list's query (a reference or python
                       method may give only one of the two versions);
                      {"method": "python", "original": "<expression>", "numbers": "<expression>"}: evaluates an
                       exact expression (Fraction, comb, factorial, math available)
  notes               what differs from the first instance and why (optional)
  skip_source_reference  optional reason not to run the reference program at the fact list's source numbers (the
                      comparison printed for information only), e.g. when the source's size is too large for it

The check verifies: the original text is verbatim in source_file; every replacement applies and changes only numbers
(or says why not); every param whose first-instance value differs from the source is named by a replacement or
listed in "unmapped" with a reason; all answer methods agree (within 1e-9 relative); the two versions' answers differ
by more than the 2% grading tolerance. It also compares the -e4o answer with the reference program at the source's
numbers and the -e4n answer with the first instance's answer, and prints both (they differ when the first instance
changed the textbook's structure, which the notes must explain). Results go to build_problems/e4/answers/<seed>.json.
"""
import json, math, os, re, sys
from fractions import Fraction
from math import comb, factorial
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

E4 = os.path.join(C.BUILD, "e4")
E4_ANSWERS = os.path.join(E4, "answers")
NUM = re.compile(r"\d+(?:\.\d+)?|\.\d+")
TOL_AGREE = 1e-9


def e4_seeds():
    return [s for s, r in C.seeds().items() if r["e4"] == "yes"]


def load(seed):
    return json.load(open(os.path.join(E4, seed + ".json"), encoding="utf-8"))


def numbers_text(e):
    """Apply the replacements; returns (text, problems)."""
    text, problems = e["original"], []
    for i, r in enumerate(e.get("replacements", [])):
        n = text.count(r["old"])
        want = r.get("count", 1)
        if n != want:
            problems.append("replacement %d (%s): %r occurs %d times, expected %d" % (i + 1, r.get("param"), r["old"], n, want))
            continue
        if NUM.sub("#", r["old"]) != NUM.sub("#", r["new"]) and not r.get("why"):
            problems.append("replacement %d (%s) changes more than numbers and gives no why: %r -> %r" % (
                i + 1, r.get("param"), r["old"], r["new"]))
        text = text.replace(r["old"], r["new"])
    return text, problems


def clean_pdf(raw):
    """Grinstead & Snell text as PDFKit extracts it -> the book's text: ligatures spelled out, words hyphenated at a
    line break joined, line breaks made spaces."""
    t = raw.replace("\ufb00", "ff").replace("\ufb01", "fi").replace("\ufb02", "fl").replace("\ufb03", "ffi")
    t = re.sub(r"-\n(?=[a-z])", "", t)
    return re.sub(r"\s*\n\s*", " ", t).strip()


def code_blocks(text):
    return [m.group(1) for m in re.finditer(r"^~~~~[^\n]*\n(.*?)^~~~~\s*$", text, re.S | re.M)]


def runnable(text, how):
    blocks = code_blocks(text)
    code = "\n".join(blocks[i] for i in how["blocks"]) if "blocks" in how else "\n".join(blocks)
    for ed in how.get("run_edits", []):
        if code.count(ed["old"]) != 1:
            raise ValueError("run_edit %r occurs %d times" % (ed["old"], code.count(ed["old"])))
        code = code.replace(ed["old"], ed["new"])
    # display-only lines of the textbook site (viz, viz.table, print), which plain WebPPL does not define
    code = "\n".join(l for l in code.split("\n") if not re.match(r"\s*(viz(\.\w+)?|print)\(", l))
    return code + "\nvar model = function() { return %s; };\n" % how["model"]


def answer_by(method, version, text, e, f):
    if method["method"] == "code":
        r = C.grader.run_program(runnable(text, method), query=method["query"], timeout=600)
        if not r["ok"]:
            raise RuntimeError("%s code failed: %s: %s" % (version, r["error_type"], r["error"]))
        return r["query_value"]
    if method["method"] == "reference":
        vals = method[version]
        r = C.run_reference(e["seed"], vals, query=C.query_of(f, vals), timeout=600)
        if not r["ok"]:
            raise RuntimeError("%s reference failed: %s: %s" % (version, r["error_type"], r["error"]))
        return r["query_value"]
    if method["method"] == "python":
        # one globals dict, so that names are visible inside generator expressions too
        return float(eval(method[version], {
            "__builtins__": {}, "Fraction": Fraction, "comb": comb, "factorial": factorial, "math": math,
            "sum": sum, "range": range, "min": min, "max": max, "abs": abs, "len": len, "pow": pow}))
    raise ValueError("unknown answer method %r" % method["method"])


def rel(a, b):
    return abs(a - b) / max(abs(b), 1e-12)


def check(seed):
    e, f = load(seed), C.load_facts(seed)
    problems = []
    if e.get("seed") != seed:
        problems.append("seed field is %r" % e.get("seed"))
    if e.get("pdf_raw") is not None and clean_pdf(e["pdf_raw"]) != e["original"]:
        problems.append("the original text is not the cleaned pdf_raw text")
    if e.get("source_file"):
        src = open(os.path.join(C.ROOT, e["source_file"]), encoding="utf-8").read()
        if e["original"] not in src:
            problems.append("the original text is not verbatim in " + e["source_file"])
    num_text, p = numbers_text(e)
    problems += p
    named = {r.get("param") for r in e.get("replacements", [])}
    unmapped = e.get("unmapped", {})
    for k, prm in f["params"].items():
        if prm.get("original") is not None and prm.get("value") is not None and prm["value"] != prm["original"] \
                and k not in named and k not in unmapped:
            problems.append("param %s changed in the first instance (%s -> %s) but has no replacement and is not in "
                            "unmapped" % (k, prm["original"], prm["value"]))
    out = {"seed": seed, "time": C.now(), "problems": problems}
    answers = {}
    if not problems:
        for version, text in (("original", e["original"]), ("numbers", num_text)):
            vals = []
            for m in e["answer"] if isinstance(e["answer"], list) else [e["answer"]]:
                if m["method"] != "code" and version not in m:
                    continue          # a method may cover one version only (e.g. the reference is too slow at the source's size)
                try:
                    vals.append((m["method"], answer_by(m, version, text, e, f)))
                except Exception as ex:   # noqa: BLE001 (reported, not hidden)
                    problems.append(str(ex))
            if vals and any(rel(v, vals[0][1]) > TOL_AGREE for _, v in vals):
                problems.append("%s: answer methods disagree: %s" % (version, vals))
            if vals:
                answers[version] = vals[0][1]
                out[version + "_methods"] = vals
    if len(answers) == 2:
        change = rel(answers["numbers"], answers["original"])
        out["change"] = change
        if change <= 0.02:
            problems.append("the two versions' answers differ by only %.2f%%" % (100 * change))
    first = json.load(open(os.path.join(C.ANSWERS, seed + ".json"), encoding="utf-8"))
    out["first_instance_answer"] = first["answer"]
    src_vals = C.param_values(f, "original")
    if e.get("skip_source_reference"):
        out["reference_at_source_numbers"] = "skipped: " + e["skip_source_reference"]
    elif all(v is not None for v in src_vals.values()):
        r = C.run_reference(seed, src_vals, query=C.query_of(f, src_vals), timeout=600)
        out["reference_at_source_numbers"] = r["query_value"] if r["ok"] else "failed: %s" % r["error_type"]
    out.update(answers=answers, problems=problems, status="ok" if not problems and len(answers) == 2 else "problem")
    os.makedirs(E4_ANSWERS, exist_ok=True)
    json.dump(out, open(os.path.join(E4_ANSWERS, seed + ".json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    fmt = lambda v: ("%.6g" % v) if isinstance(v, (int, float)) else str(v)
    print("%s  %s  e4o=%s  e4n=%s  change=%s  | reference at source numbers=%s  first instance=%s" % (
        seed, out["status"], fmt(answers.get("original", "-")), fmt(answers.get("numbers", "-")),
        ("%.1f%%" % (100 * out["change"])) if "change" in out else "-",
        fmt(out.get("reference_at_source_numbers", "-")), fmt(first["answer"])))
    for p in problems:
        print("   problem:", p)
    return out["status"] == "ok"


def ready(seed):
    """(entries, truth) for assemble.py, or None when the seed's E4 check is missing, failed or out of date."""
    path, apath = os.path.join(E4, seed + ".json"), os.path.join(E4_ANSWERS, seed + ".json")
    if not os.path.exists(path) or not os.path.exists(apath):
        return None
    if os.path.getmtime(apath) < os.path.getmtime(path):
        return None
    out = json.load(open(apath, encoding="utf-8"))
    if out["status"] != "ok":
        return None
    e = load(seed)
    num_text, _ = numbers_text(e)
    entries, truth = [], {}
    for suffix, version, text, q in (("e4o", "original", e["original"], e["question"]),
                                     ("e4n", "numbers", num_text, e.get("question_numbers", e["question"]))):
        pid = "%s-%s" % (seed, suffix)
        entries.append({"id": pid, "description": text, "question": q, "variant": "e4_" + version,
                        "modes": ["direct"], "e4_source": e["source"], "answer": out["answers"][version]})
        truth[pid] = {"dist": None, "answer": out["answers"][version], "seconds": None}
    return entries, truth


def main():
    args = sys.argv[1:]
    if not args or args[0] not in ("check", "status"):
        sys.exit(__doc__)
    if args[0] == "status":
        for s in e4_seeds():
            have = os.path.exists(os.path.join(E4, s + ".json"))
            print(s, "ready" if ready(s) else ("written, check missing/failed/out of date" if have else "not written"))
        return
    ids = e4_seeds() if args[1:] == ["all"] else args[1:]
    ok = all([check(s) for s in ids if os.path.exists(os.path.join(E4, s + ".json")) or print(s, "not written")])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
