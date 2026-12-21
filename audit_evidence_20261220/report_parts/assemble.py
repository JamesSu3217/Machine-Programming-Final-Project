"""Assemble RESEARCH_AUDIT.md from parts, apply renumbering fixes and check cross-references."""
import io, os, re, sys
here = os.path.dirname(os.path.abspath(__file__))
out_path = sys.argv[1]
rd = lambda n: io.open(os.path.join(here, n), encoding="utf-8").read().replace("\r\n", "\n").strip() + "\n"

p1 = rd("part1_summary.md")
p2 = rd("part2_scope.md")
p3 = rd("part3_proposal.md")
p4a = rd("part4a_textbook.md")
p4b = rd("part4b_dice.md")
p4c = rd("part4c_poker.md")
p5 = rd("part5_issues.md")
p6 = rd("part6_compare.md")
p7 = rd("part7_10.md")
p11 = rd("part11_appendix.md")

# --- part 2 fixes
p2 = p2.replace("| `main` | `7367420f…` | — | 7 / 24 |", "| `main` | `7367420f…` | — | 4（另 3 个是共同祖先）/ 24 |")
p2 = p2.replace("独有提交 / 文件数", "独有提交数 / 文件数")
assert p2.rstrip().endswith("### 2.5 远端复查")
p2 = p2.rstrip() + "\n\n" + (
    "审查结束前（2026-12-20 22:36:06 −05:00）再次执行 `git ls-remote origin`：6 个分支的 SHA 与开始时完全相同，远端没有移动。"
    "原工作区复查：HEAD 仍为 `44115c7`（`liars-dice/initial-baseline`），`.gitignore` 的未提交修改与审查前相同（SHA-256 `7C3C78EE…B94E`），"
    "没有新的 reflog 条目，唯一的变化是新增未跟踪文件 `RESEARCH_AUDIT.md`。**审查截止点：上述 6 个 SHA。**\n")

# --- part 4 renumbering
i = p4a.index("### 4.5 最可信的一组结果及其适用边界")
p4_cred = p4a[i:].replace("### 4.5 最可信的一组结果及其适用边界", "### 4.6 最可信的一组结果及其适用边界")
p4a = p4a[:i].rstrip() + "\n"
p4a = p4a.replace("区间下界 1.6–10.8", "区间下界 1.2–10.8")
assert "### 4.3 Liar's Dice" in p4b
p4b = p4b.replace("### 4.3 Liar's Dice", "### 4.4 Liar's Dice").replace("#### 4.3.", "#### 4.4.").replace("见 4.3.4", "见 4.4.4")
assert "4.3." not in p4b, [m.start() for m in re.finditer(r"4\.3\.", p4b)]
assert "### 4.4 Texas Hold'em" in p4c
p4c = p4c.replace("### 4.4 Texas Hold'em", "### 4.5 Texas Hold'em").replace("#### 4.4.", "#### 4.5.")
assert "4.4." not in p4c

# --- part 7-10 fixes
p7 = re.sub(r"\bC-R(\d)\b", r"R-0\1", p7)
p7 = p7.replace("本审查核对的约 150 个论文数字里", "本审查核对的一百多个论文数字里")

# --- appendix SHAs
p11 = p11.replace("| `ea22a2a` | 以 `git rev-parse ea22a2a` 解析（mirror 中唯一） |", "| `ea22a2a` | `ea22a2a131e02d8489c13e5ce91ad5c1bc126586` |")
p11 = p11.replace("| `07f722c`、`5caafc7` | 以 `git rev-parse` 解析 |", "| `07f722c`、`5caafc7` | `07f722ccec4d7451b797afead8fb53ae37428397`、`5caafc73eb0aef5315dbb773fb506e0fb0ea8626` |")
p11 = p11.replace("| `8042d49`、`d1fad65` | 以 `git rev-parse` 解析 |", "| `8042d49`、`d1fad65` | `8042d495284a8c3e78a57ea2015f82738d69d464`、`d1fad6541836999a4f30825792117bfeae321b3a` |")
assert "以 `git rev-parse" not in p11

doc = "\n".join([p1, p2, p3, p4a, p4b, p4c, p4_cred, p5, p6, p7, p11])
doc = re.sub(r"\n{3,}", "\n\n", doc)

# --- cross-reference checks
def defined(prefix_pat, text):
    return set(re.findall(r"^\| (" + prefix_pat + r") \|", text, re.M))
ids_def = {}
ids_def["P"] = defined(r"P-\d\d", doc); ids_def["PL"] = defined(r"PL-\d\d", doc); ids_def["N"] = defined(r"N-\d\d", doc)
ids_def["I"] = defined(r"I-\d\d", doc); ids_def["C"] = defined(r"C-\d\d", doc)
ids_def["A"] = defined(r"A-\d\d", doc); ids_def["B"] = defined(r"B-\d\d", doc); ids_def["R"] = defined(r"R-\d\d", doc)
ids_def["E"] = defined(r"E-[GMXTDH]\d\d", doc)
problems = []
for kind, pat in [("P", r"(?<![A-Za-z-])P-\d\d"), ("PL", r"PL-\d\d"), ("I", r"(?<![A-Za-z])I-\d\d"), ("C", r"(?<![A-Za-z-])C-\d\d"),
                  ("A", r"(?<![A-Za-z-])A-\d\d"), ("B", r"(?<![A-Za-z-])B-\d\d"), ("E", r"E-[GMXTDH]\d\d")]:
    used = set(re.findall(pat, doc))
    missing = sorted(used - ids_def[kind])
    print("%-2s defined %3d, referenced %3d, undefined references: %s" % (kind, len(ids_def[kind]), len(used), missing))
    if missing: problems.append((kind, missing))
# expanded ranges like E-G01–E-G06, P-01 至 P-25 are fine as endpoints
unused_E = sorted(ids_def["E"] - set(re.findall(r"E-[GMXTDH]\d\d", doc.split("### 11.2 证据索引")[0])))
print("evidence IDs defined but not cited in body:", unused_E)
# table sanity: every table row has same number of pipes as its header
bad = 0
lines = doc.split("\n")
k = 0
while k < len(lines):
    if lines[k].startswith("|") and k + 1 < len(lines) and re.match(r"^\|[-:| ]+\|$", lines[k + 1]):
        ncol = lines[k].count("|")
        j = k + 2
        while j < len(lines) and lines[j].startswith("|"):
            # ignore pipes inside inline code
            row = re.sub(r"`[^`]*`", "", lines[j])
            hdr = re.sub(r"`[^`]*`", "", lines[k])
            if row.count("|") != hdr.count("|"):
                bad += 1; print("  column mismatch line %d: %d vs %d :: %s" % (j + 1, row.count("|"), hdr.count("|"), lines[j][:90]))
            j += 1
        k = j
    else:
        k += 1
print("table rows with column mismatch:", bad)
heads = [l for l in lines if l.startswith("#")]
print("headings:", len(heads)); print("\n".join(heads))
with io.open(out_path, "w", encoding="utf-8", newline="\n") as f:
    f.write(doc)
print("wrote", out_path, len(doc), "chars", len(lines), "lines")
