"""Estimate where the conclusion ends, without LaTeX: breaks every paragraph into lines with real Times metrics.

Uses the sizes and skips in neurips_2026.sty. Run: python estimate_length.py [paper_root]
"""
import os
import re
import struct
import sys

from fontTools.ttLib import TTFont

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, PAGE = 397.5, 650.4  # text width and height in TeX points
FONTS = {k: TTFont(r"C:\Windows\Fonts\%s.ttf" % v) for k, v in (("r", "times"), ("b", "timesbd"))}
CMAP = {k: f.getBestCmap() for k, f in FONTS.items()}
ADV = {k: f["hmtx"] for k, f in FONTS.items()}


def width(s, size, f="r"):
    return sum(ADV[f][CMAP[f].get(ord(c), "a")][0] for c in s) / 2048 * size


def bib(root):
    out = {}
    for m in re.finditer(r"@\w+\{([^,\s]+),(.*?)\n\}", open(os.path.join(root, "references.bib"), encoding="utf-8").read(), re.S):
        a = re.search(r"author\s*=\s*[\{\"](.*?)[\}\"],?\s*\n", m.group(2), re.S)
        y = re.search(r"year\s*=\s*[\{\"]?(\d{4})", m.group(2))
        names = [re.sub(r"[{}\\'\"`^~]", "", n).strip() for n in re.split(r"\s+and\s+", a.group(1))] if a else ["Anon"]
        last = [n.split(",")[0] if "," in n else n.split()[-1] for n in names]
        out[m.group(1)] = (last[0] if len(last) == 1 else " and ".join(last) if len(last) == 2 else last[0] + " et al.") + ", " + (y.group(1) if y else "n.d.")
    return out


def plain(t, B):
    t = re.sub(r"\\citep\{([^}]*)\}", lambda m: "(" + "; ".join(B.get(k.strip(), "Author et al., 2024") for k in m.group(1).split(",")) + ")", t)
    t = re.sub(r"\\footnote\{((?:[^{}]|\{[^{}]*\})*)\}", "1", t)
    t = re.sub(r"\\label\{[^}]*\}", "", t)
    t = re.sub(r"\\ref\{[^}]*\}", "4.2", t)
    t = re.sub(r"\\textcolor\{[^}]*\}", "", t)
    t = t.replace("\\pp", " pp").replace("\\direct", "Direct").replace("\\webppl", "WebPPL").replace("~", " ").replace("\\S", "\u00a7").replace("\\,", " ")
    t = re.sub(r"\\nicefrac", "", t).replace("\\times", "x").replace("\\pm", "+").replace("\\tau", "t").replace("\\max", "max").replace("\\le", "<")
    t = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?", "", t).replace("---", "\u2014").replace("--", "\u2013").replace("``", "\u201c").replace("''", "\u201d")
    return re.sub(r"\s+", " ", re.sub(r"[{}$\\]", "", t)).strip()


def lines(s, size, w):
    """Greedy breaking with hyphenation approximated by allowing a line to end inside a long word."""
    n, x, sp = 1, 0.0, width(" ", size)
    for word in s.split():
        ww = width(word, size)
        if x and x + sp * 0.9 + ww > w:
            room = w - x - sp
            if len(word) > 7 and room > 0.45 * ww:  # hyphenate
                n, x = n + 1, ww * 0.5
            else:
                n, x = n + 1, ww
        else:
            x += (sp if x else 0) + ww
    return n


def main(root):
    B = bib(root)
    total, log = 0.0, []

    def add(name, h):
        nonlocal total
        total += h
        log.append((name, h))
    add("title block", 7.2 + 4 + 18 + 2 * 20 + 21 + 1 + 6.5 + 24 + 26 + 21.7)
    for sec in ("abstract", "introduction", "related", "benchmark", "protocol", "results", "discussion"):
        t = open(os.path.join(root, "sections", sec + ".tex"), encoding="utf-8").read()
        t = re.sub(r"(?<!\\)%.*\n?", "", t)
        h = fl = 0.0
        for m in re.finditer(r"\\begin\{(figure|table)\}.*?\\end\{\1\}", t, re.S):
            body = m.group(0)
            cap = re.search(r"\\caption\{(.*)\}\s*\n\s*\\label", body, re.S).group(1)
            hh = 7 + 10 * lines("Figure 1: " + plain(cap, B), 9, W) + 20
            g = re.search(r"figures/(\w+)\.(?:png|pdf)", body)
            if g:
                png = os.path.join(root, "previews", g.group(1) + ".png")
                with open(png if os.path.exists(png) else png.replace("previews", "figures"), "rb") as f:
                    pw, ph = struct.unpack(">II", f.read(24)[16:24])
                hh += W * ph / pw
            else:
                rows = body.count("\\\\") + 1
                hh += rows * 10.5 + 12
            log.append(("   float " + (g.group(1) if g else "table"), hh))
            fl += hh
        t = re.sub(r"\\begin\{(figure|table)\}.*?\\end\{\1\}", "", t, flags=re.S)
        notes = len(re.findall(r"\\footnote\{", t))
        h += notes * (9.5 + 6.65 + 5)
        if sec == "abstract":
            h += 5.4 + 14 + 2.2 + 4 + 4 + 4.3 + 5.5 + 11 * lines(plain(re.sub(r"\\(begin|end)\{abstract\}", "", t), B), 10, W - 72)
        else:
            for m in re.finditer(r"\\section\{", t):
                h += 8.6 + 14 + 6.5 + 5.5
            for m in re.finditer(r"\\subsection\{", t):
                h += 7.7 + 11 + 3.4 + 5.5
            t = re.sub(r"\\(sub)?section\{[^}]*\}", "\n\n", t)
            t = re.sub(r"\\(begin|end)\{itemize\}(\[[^\]]*\])?", "\n\n", t)
            for p in re.split(r"\n\s*\n|\\item", t):
                p2 = plain(p, B)
                if len(p2) > 3:
                    h += 5.5 + 11 * lines(p2, 10, W) + (6.5 - 5.5 + 5.5 if "\\paragraph" in p else 0)
        add(sec, h + fl)
        log[-1] = (sec, h)
    for n, v in log:
        print("%-28s %6.0f pt  %.2f p" % (n, v, v / PAGE))
    print("conclusion ends after %.2f pages" % (total / PAGE))


main(ROOT)
