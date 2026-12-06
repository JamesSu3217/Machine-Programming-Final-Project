"""Regenerate the appendix tables of PROBLEM_CONSTRUCTION.md (appendix A: every seed's two instances; B: the E2 sizes;
C: the E4 answers) from build_problems/problem_set/ and build_problems/e4/answers/.

usage (inside task1-textbook/):  python3 -I build_problems/tools/doc_tables.py

Everything from the line "## 附录 A" to the end of PROBLEM_CONSTRUCTION.md is replaced; the text above it is kept.
Run assemble.py first. The E2 sizes are listed in SIZES below (the size knob differs per seed); update it when
sweep instances change.
"""
import csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

DOC = os.path.join(C.ROOT, "docs", "PROBLEM_CONSTRUCTION.md")
SIZES = {"S69": ("颜色数", {"S69": 4, "S69-2": 17, "S69-4": 8, "S69-5": 35, "S69-6": 79}),
         "S55": ("取值个数", {"S55": 10, "S55-2": 3, "S55-3": 6, "S55-4": 18, "S55-5": 33, "S55-6": 50}),
         "S56": ("抽球次数", {"S56": 17, "S56-2": 16, "S56-3": 2, "S56-4": 4, "S56-5": 7, "S56-6": 21})}


def tables():
    os.chdir(C.BUILD)
    P = {p["id"]: p for p in json.load(open("problem_set/problems.json", encoding="utf-8"))}
    T = json.load(open("problem_set/truth.json", encoding="utf-8"))
    seeds = list(csv.DictReader(open(C.SEEDS_CSV, encoding="utf-8")))
    TRACK = {"basic": "基础", "hard_scaled": "难题·放大", "hard_original": "难题·原规模"}

    def ans(x):
        return "%.4g" % x

    def hc(n):
        return "{:,}".format(n)
    out = []
    out.append("## 附录 A：77 个种子的两个实例\n")
    out.append("按种子编号排列。\"手算量\"是第 7 节的规模数，基础档也记录但不用来分档。\"答案\"是关键答案（4 位有效数字）。\"第二个实例\"一栏说明它是怎么来的：数字重抽（基础档）、换大小（难题档，落在 T3/T4 线另一边或尽量往那边走）、同大小·数字重抽（大小不能动的难题种子）。完整内容在 `build_problems/facts/` 和 `problem_set/problems.json`。\n")
    out.append("| 种子 | 题目 | 类别 | 去向 | 第一个实例：档 / 手算量 / 答案 | 第二个实例：档 / 手算量 / 答案 | 第二个实例 | 写手（1 / 2） |")
    out.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for s in sorted(seeds, key=lambda r: r["seed_id"]):
        sid = s["seed_id"]; a, b = P[sid], P[sid + "-2"]
        f2 = json.load(open("facts/%s-2.json" % sid))
        if s["track"] == "basic":
            kind = "数字重抽"
        elif (f2.get("number_rules") or {}).get("differ_from_first"):
            kind = "同大小·数字重抽"
        else:
            kind = "换大小"
        title = a["title"].replace("|", "/")
        out.append("| %s | %s | %s | %s | %s / %s / %s | %s / %s / %s | %s | %s / %s |" % (
            sid, title, s["category"], TRACK[s["track"]],
            a["tier"], hc(a["metrics"]["hand_computation"]), ans(T[sid]["answer"]),
            b["tier"], hc(b["metrics"]["hand_computation"]), ans(T[sid + "-2"]["answer"]), kind, a["writer"], b["writer"]))
    out.append("\n## 附录 B：E2 扫描的 17 个大小\n")
    out.append("每个种子按大小排列。标\"（主实验）\"的是主实验的两个实例，其余是扫描实例（`variant` 为 sweep）。\n")
    out.append("| 种子 | 实例 | 大小 | 档 | 手算量 | 答案 | 写手 |")
    out.append("| --- | --- | --- | --- | ---: | ---: | --- |")
    for seed, (knob, d) in SIZES.items():
        for iid in sorted(d, key=lambda k: d[k]):
            p = P[iid]
            out.append("| %s | %s%s | %s %d | %s | %s | %s | %s |" % (seed, iid, "（主实验）" if p["variant"] == "main" else "", knob, d[iid],
                       p["tier"], hc(p["metrics"]["hand_computation"]), ans(T[iid]["answer"]), p["writer"]))
    out.append("\n## 附录 C：E4 的 22 个种子\n")
    out.append("\"原文版\"和\"只改数字版\"是两道 E4 题的关键答案，\"第一个实例\"是主实验第一个实例的答案。两者不同的原因写在 `build_problems/e4/<种子>.json` 的说明里。\n")
    out.append("| 种子 | 出处 | 原文版答案 | 只改数字版答案 | 第一个实例 | 两版相差 | 算法 |")
    out.append("| --- | --- | ---: | ---: | ---: | ---: | --- |")
    NAMES = {"code": "教材代码", "reference": "参考程序", "python": "公式"}
    for s in sorted([r for r in seeds if r["e4"] == "yes"], key=lambda r: r["seed_id"]):
        sid = s["seed_id"]
        e = json.load(open("e4/%s.json" % sid)); r = json.load(open("e4/answers/%s.json" % sid))
        meth = sorted({m for v in ("original_methods", "numbers_methods") for m, _ in r.get(v, [])}, key=lambda m: list(NAMES).index(m))
        src = e["source"].split(" (")[0]
        out.append("| %s | %s | %s | %s | %s | %s | %s |" % (sid, src, ans(r["answers"]["original"]), ans(r["answers"]["numbers"]),
                   ans(r["first_instance_answer"]), ("%.1f%%" if r["change"] < 0.1 else "%.0f%%") % (100 * r["change"]), "、".join(NAMES[m] for m in meth)))

    return "\n".join(out) + "\n"


def main():
    doc = open(DOC, encoding="utf-8").read()
    i = doc.index("## 附录 A")
    new = doc[:i] + tables()
    open(DOC, "w", encoding="utf-8").write(new)
    print("rewrote the appendix of", os.path.relpath(DOC, C.ROOT), "(%s)" % ("unchanged" if new == doc else "changed"))


if __name__ == "__main__":
    main()
