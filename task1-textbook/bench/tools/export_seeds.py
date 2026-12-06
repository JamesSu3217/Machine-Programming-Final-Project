"""Write the final seed list and one source file per seed (CONSTRUCTION_PLAN.md section 5).

usage (inside task1-textbook/):  python3 -I bench/tools/export_seeds.py [--no-pdf]

Inputs: bench/logs/selection.csv (the draw; run `select_seeds.py draw` first), bench/selection/tracks.json
(basic / hard_scaled / hard_original by source and category), the survey code-block inventory, the Grinstead &
Snell PDF (full exercise and example texts through macOS PDFKit; with --no-pdf the 400-character texts of
gs_exercises.csv are used instead), the bnlearn .bif files and the pilot problem files.

Outputs (bench/seeds/, rewritten on every run; nothing is decided here, everything comes from the inputs):
- seeds.csv   one row per seed: seed_id (S01... in draw order), cand_id, source, category, track, tier_range, e4, batch1,
              group, file, line, heading, construction_note (from the eligibility review), dossier
- Sxx.md      the seed's source material: metadata, the drawn code block or exercise text, the other members of
              its model group (the problem is written from the whole model), referenced examples, network tables
"""
import csv, glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # task1-textbook/
sys.path.insert(0, os.path.join(ROOT, "survey"))
sys.path.insert(0, os.path.join(ROOT, "bench", "tools"))
import analyze      # noqa: E402
import extract_gs   # noqa: E402

LOG = os.path.join(ROOT, "bench", "logs", "selection.csv")
TRACKS = os.path.join(ROOT, "bench", "selection", "tracks.json")
GS = os.path.join(ROOT, "bench", "selection", "gs_exercises.csv")
OUT = os.path.join(ROOT, "bench", "seeds")
INV = {"probmods": "probmods2_blocks.jsonl", "problang": "problang_blocks.jsonl",
       "agentmodels": "agentmodels_blocks.jsonl", "forestdb": "forestdb_blocks.jsonl"}
TRACK_LABEL = {"basic": "基础档（保持教材规模）", "hard_scaled": "难题档（放大）", "hard_original": "难题档（原规模）"}
TIER_RANGE = {"basic": "T1-T2", "hard_scaled": "T3-T4", "hard_original": "T3-T4"}
HISTORY = re.compile(r"（\d+/\d+[^）]*）")     # dated review markers such as "（11/21 新抽中）"


SRC_DIR = {"probmods": "probmods2/", "problang": "materials/problang/chapters/",
           "agentmodels": "materials/agentmodels/chapters/", "forestdb": "materials/forestdb/models/"}


def src_path(source, file):
    """Inventory paths ("problang/02-pragmatics.md") -> paths inside task1-textbook/."""
    if not file or source not in SRC_DIR:
        return file
    rel = file[len(source) + 1:] if file.startswith(source + "/") else file
    return SRC_DIR[source] + rel


def bif_vars(path):
    t = open(path, encoding="utf-8").read()
    states = {m.group(1): [s.strip() for s in m.group(2).split(",")]
              for m in re.finditer(r"variable\s+(\S+)\s*\{\s*type discrete \[ \d+ \] \{([^}]*)\}", t)}
    parents = {m.group(1): [p.strip() for p in (m.group(2) or "").split(",") if p.strip()]
               for m in re.finditer(r"probability\s*\(\s*(\S+)\s*(?:\|\s*([^)]*))?\)", t)}
    return [(v, states[v], parents.get(v, [])) for v in states]


def match_track(rules, row, n_vars):
    for r in rules:
        if r["source"] != row["source"]:
            continue
        if "category" in r and r["category"] != row["category"]:
            continue
        if "max_variables" in r and not (n_vars is not None and n_vars <= r["max_variables"]):
            continue
        return r
    sys.exit("no track rule for %s (%s, %s)" % (row["cand_id"], row["source"], row["category"]))


def code_families():
    """(source, file, line) of a family head -> all blocks of that family, rebuilt exactly as select_seeds.py does."""
    fam_of = {}
    for src, fn in INV.items():
        blocks = analyze.load(os.path.join(ROOT, "survey", "inventory", fn))
        for pick in (lambda b: b["reason"] == "enumerable", lambda b: b["reason"].startswith("continuous")):
            for fam in analyze.families([b for b in blocks if pick(b)]):
                fam_of[(src, fam[0]["file"], str(fam[0]["line"]))] = fam
    return fam_of


def gs_texts(use_pdf):
    if not use_pdf:
        return ({r["cand_id"]: r["text"] for r in csv.DictReader(open(GS, encoding="utf-8"))}, "")
    text = extract_gs.pdf_text()
    ex = {"gs-%s-%02d" % (sec, num): t for sec, num, t in extract_gs.exercises(text)}
    return ex, text


def gs_example(pdf, number):
    lines = pdf.split("\n")
    for i, l in enumerate(lines):
        if re.match(r"^\s*Example\s+%s\b" % re.escape(number), l):
            out = []
            for l2 in lines[i:i + 60]:
                if out and re.match(r"^\s*(Example\s+\d+\.\d+|Exercises\s*$)", l2):
                    break
                if not extract_gs.RUNNING_HEAD.match(l2):
                    out.append(l2.strip())
            return re.sub(r"\s+", " ", " ".join(out))[:2500]
    return ""


def first_batch(chosen, rule_of, size=30):
    """The first batch to build (Yibo, 2026-11-22): seeds are stratified by (track, category); each stratum gets
    a share of `size` proportional to its size (largest remainder, ties by stratum name), and within a stratum the
    seeds are taken in draw order. Nobody picks individual seeds."""
    strata = {}
    for e in chosen:                                       # chosen is already in draw order
        strata.setdefault((rule_of[e["cand_id"]]["track"], e["category"]), []).append(e["cand_id"])
    total = len(chosen)
    exact = {k: size * len(v) / total for k, v in strata.items()}
    share = {k: int(x) for k, x in exact.items()}
    for k in sorted(strata, key=lambda k: (-(exact[k] - share[k]), k))[:size - sum(share.values())]:
        share[k] += 1
    return {cid for k, v in strata.items() for cid in v[:share[k]]}


def fence(code):
    return "```js\n" + code.rstrip() + "\n```"


def main():
    use_pdf = "--no-pdf" not in sys.argv
    rules = json.load(open(TRACKS, encoding="utf-8"))["rules"]
    log = list(csv.DictReader(open(LOG, encoding="utf-8")))
    chosen = sorted((e for e in log if e["status"] == "selected"), key=lambda e: int(e["rank"]))
    by_group = {}
    for e in log:
        if e["status"] != "excluded":
            by_group.setdefault(e["group"], []).append(e)
    fams = code_families()
    gs_text, pdf = gs_texts(use_pdf)
    pilots = {}
    for d in ("pilot/problems", "schemeB-pilot/hard"):
        for p in json.load(open(os.path.join(ROOT, d, "problems.json"), encoding="utf-8")):
            pilots["pilot:" + p["id"]] = dict(p, _ref=os.path.join(d, "reference", p["id"] + ".wppl"))

    rule_of = {}
    for e in chosen:
        n_vars = len(bif_vars(os.path.join(ROOT, e["file"]))) if e["source"] == "bnlearn" else None
        rule_of[e["cand_id"]] = match_track(rules, e, n_vars)
    batch1 = first_batch(chosen, rule_of)

    os.makedirs(OUT, exist_ok=True)
    for old in glob.glob(os.path.join(OUT, "S*.md")):
        os.remove(old)
    rows = []
    for i, e in enumerate(chosen, 1):
        sid = "S%02d" % i
        rule = rule_of[e["cand_id"]]
        note = HISTORY.sub("", e["eligibility"].split(": ", 1)[1] if ": " in e["eligibility"] else e["eligibility"])
        members = [m for m in by_group.get(e["group"], []) if m["cand_id"] != e["cand_id"]]
        md = ["# %s  %s" % (sid, e["cand_id"]), "",
              "| 项目 | 内容 |", "| --- | --- |",
              "| 来源 | %s |" % e["source"],
              "| 出处 | %s%s |" % (src_path(e["source"], e["file"]) or "（pilot 题）", (" 第 %s 行" % e["line"]) if e["line"] and e["source"] not in ("gs", "bnlearn") else ""),
              "| 标题 | %s |" % (e["heading"] or e["title"]).replace("|", "/"),
              "| 类别 | %s |" % e["category"],
              "| 档 | %s，%s |" % (TRACK_LABEL[rule["track"]], TIER_RANGE[rule["track"]]),
              "| E4 子集 | %s |" % ("是" if rule["e4"] else "否"),
              "| 第一批试做 | %s |" % ("是" if e["cand_id"] in batch1 else "否"),
              "| 抽取顺序 | 第 %s 位 |" % e["rank"],
              "| 模型组 | %s（组里另有 %d 个候选） |" % (e["group"], len(members)),
              "", "**出题要点（资格审核结论）**：" + note, ""]
        if e["note"]:
            md += ["**自动备注**：" + e["note"], ""]

        if e["cand_id"].startswith("pilot:"):
            p = pilots[e["cand_id"]]
            md += ["## pilot 题（只作参考，事实表以出处的教材模型为准）", "",
                   "出处：" + p["source"], "", "题面：", "", "> " + p["description"], "",
                   "返回格式：" + p.get("return_spec", ""), "", "参考程序：`%s`" % p["_ref"], ""]
        elif e["source"] in INV:
            fam = fams.get((e["source"], e["file"], e["line"]), [])
            md += ["## 抽中的代码块（同一模型族共 %d 个代码块）" % max(len(fam), 1), ""]
            for b in fam or []:
                md += ["### %s 第 %s 行：%s" % (src_path(e["source"], b["file"]), b["line"], b["heading"]), "", fence(b["code"]), ""]
        elif e["source"] == "gs":
            md += ["## 习题原文（PDF 文本提取，可能有断行，以原书为准）", "", "> " + gs_text.get(e["cand_id"], ""), ""]
        elif e["source"] == "bnlearn":
            vs = bif_vars(os.path.join(ROOT, e["file"]))
            md += ["## 网络结构（%s，%d 个变量）" % (e["file"], len(vs)), "", "| 变量 | 取值 | 父节点 |", "| --- | --- | --- |"]
            md += ["| %s | %s | %s |" % (v, ", ".join(s), ", ".join(ps) or "（根节点）") for v, s, ps in vs]
            md += ["", "条件概率表见 .bif 文件。", ""]

        if members:
            md += ["## 同组的其他候选（同一个模型；写题时以整组的完整模型为准）", ""]
            for m in sorted(members, key=lambda m: m["cand_id"]):
                md += ["### %s（%s）" % (m["cand_id"], m["status"]), ""]
                if m["cand_id"].startswith("pilot:"):
                    p = pilots[m["cand_id"]]
                    md += ["pilot 题：" + p["title"] + "。出处：" + p["source"], ""]
                elif m["source"] in INV:
                    for b in fams.get((m["source"], m["file"], m["line"]), []):
                        md += ["%s 第 %s 行：%s" % (src_path(m["source"], b["file"]), b["line"], b["heading"]), "", fence(b["code"]), ""]
                elif m["source"] == "gs":
                    md += ["> " + gs_text.get(m["cand_id"], ""), ""]
        if e["source"] == "gs" and pdf:
            texts = gs_text.get(e["cand_id"], "") + " " + " ".join(gs_text.get(m["cand_id"], "") for m in members)
            for num in sorted(set(re.findall(r"Exam-?\s*ple\s+(\d+\.\d+)", texts))):
                ex = gs_example(pdf, num)
                md += ["## 引用的例 %s（PDF 文本提取，以原书为准）" % num, "", "> " + (ex or "（没找到，查原书）"), ""]

        path = os.path.join(OUT, sid + ".md")
        open(path, "w", encoding="utf-8").write("\n".join(md).rstrip() + "\n")
        rows.append({"seed_id": sid, "cand_id": e["cand_id"], "source": e["source"], "category": e["category"],
                     "track": rule["track"], "tier_range": TIER_RANGE[rule["track"]], "e4": "yes" if rule["e4"] else "no",
                     "batch1": "yes" if e["cand_id"] in batch1 else "no",
                     "group": e["group"], "file": src_path(e["source"], e["file"]), "line": e["line"],
                     "heading": e["heading"] or e["title"], "construction_note": note,
                     "dossier": "bench/seeds/%s.md" % sid})
    with open(os.path.join(OUT, "seeds.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    from collections import Counter
    print("seeds: %d" % len(rows))
    for t in ("basic", "hard_scaled", "hard_original"):
        sub = [r for r in rows if r["track"] == t]
        print("  %-14s %2d  %s" % (t, len(sub), dict(Counter(r["category"] for r in sub))))
    print("  e4: %d" % sum(r["e4"] == "yes" for r in rows))
    print("wrote bench/seeds/seeds.csv and %d dossiers" % len(rows))


if __name__ == "__main__":
    main()
