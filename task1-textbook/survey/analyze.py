"""Summarize a block inventory (jsonl from survey_any.py): how many blocks are exactly enumerable,
why the others are not, and how many distinct model families the enumerable ones form.

usage: python3 analyze.py <blocks.jsonl> [--families out.csv]

The functions load(), reason(), norm() and families() are also imported by
bench/tools/select_seeds.py, which builds the seed candidate pool from these inventories.
"""
import csv, difflib, json, re, sys
from collections import Counter, defaultdict


def norm(code):
    code = re.sub(r"//.*", "", code)
    code = re.sub(r"/\*.*?\*/", "", code, flags=re.S)
    code = re.sub(r"\bviz(\.\w+)*\s*\([^\n]*", "", code)
    return re.sub(r"\s+", " ", code).strip()


def reason(b):
    if b["enum"] == "ok":
        return "enumerable"
    if b["enum"] == "skipped":
        if b["lang"] in ("norun", ".norun"):
            return "skip: norun"
        if b["physics"]:
            return "skip: physics"
        return "skip: no Infer"
    e = b["enum_err"]
    if b["enum"] == "timeout":
        return "enum timeout (infinite or too large)" if b["asis"] == "ok" else "timeout both"
    if "finite support" in e:
        return "continuous / infinite support"
    if b["asis"] != "ok" and ("ReferenceError" in e or "is not defined" in e):
        return "needs earlier block or library"
    if b["asis"] != "ok" and (b["placeholder"] or "SyntaxError" in e or "Line " in e):
        return "exercise skeleton / syntax"
    if b["asis"] == "ok":
        return "runs, but enumeration fails: " + e[:60]
    return "error both: " + e[:60]


def load(path):
    """Read an inventory and add the 'reason' and normalized-code fields to every block."""
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    for b in rows:
        b["reason"] = reason(b)
        b["norm"] = norm(b["code"])
    return rows


def families(blocks):
    """Drop exact duplicates, then merge step-by-step variants of one model into a family.
    Returns a list of families; each family is a list of blocks, first block first."""
    seen, uniq = set(), []
    for b in blocks:
        if b["norm"] in seen:
            continue
        seen.add(b["norm"])
        uniq.append(b)
    fams = []
    for b in uniq:
        best, best_r = None, 0.0
        # compare with every family so far (catches cross-file copies, e.g. exercise vs solution)
        for f in fams:
            r = max(difflib.SequenceMatcher(None, b["norm"], m["norm"], autojunk=False).quick_ratio() for m in f[-3:])
            if r > best_r:
                best, best_r = f, r
        if best is not None and best_r >= 0.75:
            r_exact = max(difflib.SequenceMatcher(None, b["norm"], m["norm"], autojunk=False).ratio() for m in best[-3:])
            if r_exact >= 0.6:
                best.append(b)
                continue
        fams.append([b])
    return fams


def main(argv):
    rows = load(argv[1])
    fam_out = argv[argv.index("--families") + 1] if "--families" in argv else None

    print("total blocks:", len(rows))
    by_kind = defaultdict(Counter)
    for b in rows:
        by_kind[b["kind"]][b["reason"]] += 1
    for k, c in by_kind.items():
        print("\n==", k, sum(c.values()))
        for r, n in c.most_common():
            print(f"  {n:4}  {r}")

    enum = [b for b in rows if b["reason"] == "enumerable"]
    uniq = len({b["norm"] for b in enum})
    print("\nenumerable blocks:", len(enum), " after removing exact duplicates:", uniq)
    fams = families(enum)
    print("families (similar step-by-step variants merged):", len(fams))
    fk = Counter(f[0]["kind"] for f in fams)
    print("  families by first-seen kind:", dict(fk))
    feat = Counter()
    for f in fams:
        feat["nested"] += any(x["nested"] for x in f)
        feat["mem"] += any(x["mem"] for x in f)
        feat["no condition (forward only)"] += not any(x["condition"] for x in f)
    print("  family features:", dict(feat))

    if fam_out:
        with open(fam_out, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["family", "n_blocks", "file", "line", "heading", "nested", "mem", "condition", "lines", "first_code_line"])
            for i, f in enumerate(fams, 1):
                h = f[0]
                first = next((l.strip() for l in h["code"].splitlines() if l.strip() and not l.strip().startswith("//")), "")
                w.writerow([i, len(f), h["file"], h["line"], h["heading"], any(x["nested"] for x in f),
                            any(x["mem"] for x in f), any(x["condition"] for x in f), h["lines"], first[:80]])


if __name__ == "__main__":
    main(sys.argv)
