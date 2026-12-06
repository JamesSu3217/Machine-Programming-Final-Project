"""List the exercises of Grinstead & Snell, Introduction to Probability, as seed candidates.

usage (inside task1-textbook/):  python3 -I bench/tools/extract_gs.py
writes bench/selection/gs_exercises.csv

The PDF text is extracted with macOS PDFKit (through osascript), so this script runs on macOS only.
Exercise numbers are found with a tolerant pattern, so a few exercises may be merged or missed; the
list is a candidate pool, and every drawn exercise is read by a person before it becomes a seed.

Automatic exclusions (written into the auto_exclude column, never silently dropped):
- whole sections about continuous variables, limit theorems or generating functions;
- section 1.1 (simulation exercises);
- proofs and derivations, programming/simulation tasks, and exercises that need a figure, table or appendix.
"""
import csv, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # task1-textbook/
PDF = os.path.join(ROOT, "materials", "grinstead-snell", "prob.pdf")
OUT = os.path.join(ROOT, "bench", "selection", "gs_exercises.csv")

JXA = ('ObjC.import("PDFKit"); function run(argv){var d=$.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(argv[0]));'
       ' var s=""; for (var i=0;i<d.pageCount;i++){ var p=d.pageAtIndex(i).string; s += "\\n" + (p ? p.js : ""); } return s;}')

# Section titles (chapter.set -> title); the k-th exercise set of chapter c belongs to section c.k.
SECTIONS = {
    "1.1": "Simulation of Discrete Probabilities", "1.2": "Discrete Probability Distributions",
    "2.1": "Simulation of Continuous Probabilities", "2.2": "Continuous Density Functions",
    "3.1": "Permutations", "3.2": "Combinations", "3.3": "Card Shuffling",
    "4.1": "Discrete Conditional Probability", "4.2": "Continuous Conditional Probability", "4.3": "Paradoxes",
    "5.1": "Important Distributions", "5.2": "Important Densities",
    "6.1": "Expected Value of Discrete Random Variables", "6.2": "Variance of Discrete Random Variables",
    "6.3": "Continuous Random Variables",
    "7.1": "Sums of Discrete Random Variables", "7.2": "Sums of Continuous Random Variables",
    "8.1": "Law of Large Numbers (discrete)", "8.2": "Law of Large Numbers (continuous)",
    "9.1": "Central Limit Theorem (Bernoulli trials)", "9.2": "Central Limit Theorem (discrete)",
    "9.3": "Central Limit Theorem (continuous)",
    "10.1": "Generating Functions (discrete)", "10.2": "Branching Processes", "10.3": "Generating Functions (continuous)",
    "11.1": "Markov Chains: Introduction", "11.2": "Absorbing Markov Chains", "11.3": "Ergodic Markov Chains",
    "11.4": "Fundamental Limit Theorem for Regular Chains", "11.5": "Mean First Passage Time",
    "12.1": "Random Walks in Euclidean Space", "12.2": "Gambler's Ruin", "12.3": "Arc Sine Laws",
}
EXCLUDED_SECTIONS = {
    "1.1": "simulation exercises",
    "2.1": "continuous variables", "2.2": "continuous variables", "4.2": "continuous variables",
    "5.2": "continuous variables", "6.3": "continuous variables", "7.2": "continuous variables",
    "8.1": "limit theorem", "8.2": "limit theorem", "9.1": "limit theorem", "9.2": "limit theorem",
    "9.3": "limit theorem", "10.1": "generating functions", "10.2": "generating functions",
    "10.3": "generating functions",
}
PROCESS_CHAPTERS = {"11", "12"}
PROCESS_SECTIONS = {"4.3"}

PROOF_START = re.compile(r"^(\(a\)\s*)?(prove|show that|show\b|verify|explain|discuss|derive|give an example)", re.I)
PROOF_ANY = re.compile(r"\b(prove|show that|show how|verify that|derive)\b", re.I)
COMPUTE = re.compile(r"\b(find|what is|what are|compute|determine|calculate|how many|how much|estimate|"
                     r"what fraction|what proportion)\b", re.I)
PROGRAM = re.compile(r"\bwrite a (computer )?program|\bsimulat|\bcomputer\b|\bprogram\b", re.I)
PROBABILITY = re.compile(r"probab|chance|expect|random|likel|odds|distribut|\bbet\b|fair|markov|transition|"
                         r"absorb|walk|ruin|toss|roll|dice|\bdie\b|coin|draw|lottery|game", re.I)
NEEDS_FIGURE = re.compile(r"\bfigure\s+\d|\btable\s+\d|\bappendix\b", re.I)
RUNNING_HEAD = re.compile(r"^\s*(\d+\s+CHAPTER\s+\d+\.|\d+\.\d+\.\s+[A-Z][A-Z ,'\-]+\s+\d+\s*$)")


def pdf_text():
    r = subprocess.run(["osascript", "-l", "JavaScript", "-e", JXA, PDF], capture_output=True, text=True)
    if r.returncode != 0 or not r.stdout.strip():
        sys.exit("could not extract text from %s (needs macOS): %s" % (PDF, r.stderr.strip()[:200]))
    return r.stdout


def exercises(text):
    lines = text.split("\n")
    chap, starts = None, []
    for k, l in enumerate(lines):
        m = re.search(r"CHAPTER (\d+)\.", l)
        if m:
            chap = m.group(1)
        if re.match(r"^\s*Exercises\s*$", l):
            starts.append((k, chap))
    starts.append((len(lines), None))
    per_chapter = {}
    for (k, chap), (k2, _) in zip(starts, starts[1:]):
        per_chapter[chap] = per_chapter.get(chap, 0) + 1
        section = "%s.%d" % (chap, per_chapter[chap])
        last, cur, items = 0, None, []
        for j in range(k + 1, k2):
            l = lines[j]
            if RUNNING_HEAD.match(l):
                continue
            if last > 3 and re.match(r"^\d{1,2}\.\d [A-Z][a-z]+( [A-Za-z’']+)*$", l.strip()):
                break                                   # next numbered section heading
            m = re.match(r"^(\d{1,3}) ?(\*)?\s*(?=\S)", l)
            if m and last < int(m.group(1)) <= last + 2:
                last = int(m.group(1))
                cur = {"number": last, "text": l[m.end():].strip()}
                items.append(cur)
            elif cur is not None and len(cur["text"]) < 800:
                cur["text"] += " " + l.strip()
        for it in items:
            yield section, it["number"], re.sub(r"\s+", " ", it["text"]).strip()


def main():
    rows = []
    for section, number, text in exercises(pdf_text()):
        chap = section.split(".")[0]
        reasons = []
        if section in EXCLUDED_SECTIONS:
            reasons.append("section: " + EXCLUDED_SECTIONS[section])
        if PROOF_START.search(text) or (PROOF_ANY.search(text) and not COMPUTE.search(text)):
            reasons.append("proof or derivation")
        if PROGRAM.search(text):
            reasons.append("programming or simulation task")
        if NEEDS_FIGURE.search(text):
            reasons.append("needs a figure, table or appendix")
        if len(re.findall(r"[A-Za-z]", text)) < 40:
            reasons.append("not an exercise (parsing noise, e.g. a table row)")
        elif not PROBABILITY.search(text):
            reasons.append("no probability question (pure counting or algebra)")
        category = "process" if (chap in PROCESS_CHAPTERS or section in PROCESS_SECTIONS) else "compute"
        rows.append({"cand_id": "gs-%s-%02d" % (section, number), "section": section,
                     "section_title": SECTIONS.get(section, ""), "number": number, "category": category,
                     "auto_exclude": "; ".join(reasons), "text": text[:400]})
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    kept = sum(1 for r in rows if not r["auto_exclude"])
    print("exercises: %d, kept after automatic exclusions: %d -> %s" % (len(rows), kept, os.path.relpath(OUT, ROOT)))


if __name__ == "__main__":
    main()
