"""Figure 1 (one real question, both routes) and Figure 2 (the three task families).

Everything drawn is read from data/examples.json (built by build_examples.py) or quoted from a saved model response:
the direct answer is GPT-6.1 Terra, thinking off, sample 0 on problem S24-2; the program is the same model's sample 0.
"""
import json
import math
import os

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle

DIRECT, WEB = "#f47230", "#257de0"
DIRECT_T, WEB_T = "#fff5ef", "#f1f6fe"
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BAD, NONE, BAD_T, NONE_T = "#ec4647", "#6a4ce2", "#fde4e4", "#ebe7fc"
MONO = "Consolas"
U = 0.05  # one drawing unit in inches
FAMS = ["claude", "gpt", "deepseek", "glm"]
FAM_SHORT = {"claude": "Claude", "gpt": "GPT", "deepseek": "DeepSeek", "glm": "GLM"}
DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def canvas(w, h):
    fig = plt.figure(figsize=(w * U, h * U))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, fc="white", ec="none", lw=0.8, r=1.0, z=1, **kw):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=%s" % r, fc=fc, ec=ec, lw=lw, zorder=z, **kw))


def arrow(ax, p, q, color=INK2, lw=0.9, rad=0.0, z=4, ms=6):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=ms, color=color, lw=lw,
                                 connectionstyle="arc3,rad=%s" % rad, zorder=z, shrinkA=0, shrinkB=0))


def panel(ax, x, y, letter, title, color=INK):
    ax.text(x, y, letter, fontsize=8, weight="bold", va="center", color=INK, zorder=5)
    ax.text(x + 2.3, y, title, fontsize=7.2, weight="bold", va="center", color=color, zorder=5)


# --------------------------------------------------------------------------------------------- code with highlighting
KEY = {"var", "return", "function"}
PRIM = {"map", "sum", "categorical", "observe", "flip", "Infer", "filter"}


def code(ax, x, y, lines, size=4.9, step=1.75):
    """Draw monospace lines; each line is (prefix, text) with prefix '-', '+' or ' '."""
    adv = 0.5498 * size / 72 / U
    import re
    for i, (pre, text) in enumerate(lines):
        yy = y - i * step
        if pre in "+-" and pre != " ":
            ax.add_patch(Rectangle((x - 0.6, yy - step / 2), 43.2, step, fc=BAD_T if pre == "-" else "#dbe9fc", ec="none", zorder=2))
            ax.text(x, yy, pre, family=MONO, fontsize=size, va="center", color=BAD if pre == "-" else WEB, weight="bold", zorder=3)
        for m in re.finditer(r"//.*|[A-Za-z_.]+|[^A-Za-z_.\s]+", text):
            t = m.group(0)
            col = INK2 if t.startswith("//") else "#8a3ffc" if t in KEY else "#0b62c4" if t in PRIM else INK
            ax.text(x + (m.start() + 2) * adv, yy, t, family=MONO, fontsize=size, va="center", color=col, zorder=3)


# --------------------------------------------------------------------------------------------- tic-tac-toe
MARKS = {0: "O", 1: "O", 4: "X", 5: "X"}


def board(ax, x, y, s, cells=None, fills=None, lw=0.8, target=None, size=5.4, colors=None):
    """3x3 board with lower-left corner (x, y) and cell size s; cells maps empty squares to text."""
    cells, fills, colors = cells or {}, fills or {}, colors or {}
    for k in range(9):
        cx, cy = x + (k % 3) * s, y + (2 - k // 3) * s
        if k in fills:
            ax.add_patch(Rectangle((cx, cy), s, s, fc=fills[k], ec="none", zorder=2))
        m = s / 2
        if MARKS.get(k) == "O":
            ax.add_patch(Circle((cx + m, cy + m), s * 0.27, fc="none", ec=INK if not cells else "#9a9a9a", lw=1.5 * s / 6, zorder=3))
        elif MARKS.get(k) == "X":
            d = s * 0.24
            for a, b in ((-d, d), (d, -d)):
                ax.plot([cx + m - d, cx + m + d], [cy + m + a, cy + m + b], color=INK if not cells else "#9a9a9a", lw=1.5 * s / 6,
                        zorder=3, solid_capstyle="round")
        elif k in cells:
            ax.text(cx + m, cy + m, cells[k], fontsize=size, ha="center", va="center", color=colors.get(k, INK), zorder=4,
                    weight="bold" if k in colors else "normal")
    for i in (1, 2):
        ax.plot([x + i * s] * 2, [y, y + 3 * s], color=AXIS, lw=lw, zorder=2.5)
        ax.plot([x, x + 3 * s], [y + i * s] * 2, color=AXIS, lw=lw, zorder=2.5)
    if target is not None:
        cx, cy = x + (target % 3) * s, y + (2 - target // 3) * s
        ax.add_patch(Rectangle((cx + 0.12 * s, cy + 0.12 * s), 0.76 * s, 0.76 * s, fc="none", ec=INK, lw=0.9, ls=(0, (2, 1.5)), zorder=4))


def any_draw(n):
    return n.get("end") == "draw" or any(map(any_draw, n["kids"]))


def game_tree(ax, root, x0, x1, y0, y1):
    """All complete games from the position; line width follows the probability of reaching the node."""
    def leaves(n):
        return sum(map(leaves, n["kids"])) if n["kids"] else 1

    def depth(n):
        return 1 + max(map(depth, n["kids"])) if n["kids"] else 0
    total, dmax = leaves(root), depth(root)
    gap = (y1 - y0) / total
    counter = [0]

    def place(n, d):
        x = x0 + (x1 - x0) * d / dmax
        if not n["kids"]:
            y = y1 - (counter[0] + 0.5) * gap
            counter[0] += 1
            col = {"O": INK, "X": "white", "draw": "#b8b8b8"}[n["end"]]
            ax.plot(x, y, "o", ms=1.7, mfc=col, mec=INK if n["end"] != "draw" else "#b8b8b8", mew=0.35, zorder=5)
            return x, y
        pts = [place(k, d + 1) for k in n["kids"]]
        y = sum(p[1] for p in pts) / len(pts)
        for k, (px, py) in zip(n["kids"], pts):
            ax.plot([x, px], [y, py], color=WEB, lw=0.25 + 2.6 * math.sqrt(k["reach"]) * 0.6, alpha=0.35 + 0.5 * math.sqrt(k["reach"]),
                    zorder=3, solid_capstyle="round")
        return x, y
    place(root, 0)
    assert not any_draw(root), "add a draw entry to the legend"
    return total


def blues(p):
    lo, hi = (0.945, 0.965, 0.995), (0.56, 0.75, 0.96)
    t = min(p / 0.43, 1)
    return tuple(a + (b - a) * t for a, b in zip(lo, hi))


def fig_overview(save):
    ex = json.load(open(os.path.join(DATA, "examples.json")))["ttt"]
    eu, prob = ({int(k): v for k, v in ex[n].items()} for n in ("eu", "prob"))
    fig, ax = canvas(110, 72)

    # ---- a: the question
    box(ax, 0.3, 20.6, 23.4, 51.0, fc="#f7f7f7")
    panel(ax, 1.4, 69.6, "a", "Question")
    board(ax, 3.6, 49.2, 5.6, target=2)
    ax.text(17.6, 63.2, "?", fontsize=9, ha="center", va="center", weight="bold")
    ax.text(1.4, 46.6, "Olivia (O) moves next. On every\nturn, a player picks a square\nwith probability proportional to\n"
            "exp(expected utility), given that\nboth keep playing by this rule.", fontsize=5.5, va="top", linespacing=1.35)
    ax.text(1.4, 34.6, "P(Olivia takes top-right) = ?", fontsize=5.9, va="top", weight="bold")
    for i, (w, t) in enumerate(((21.0, "Olivia predicts Xavier,"), (17.6, "who predicts Olivia,"), (14.2, "who predicts \u2026"))):
        x, y = 1.4 + i * 1.7, 28.2 - i * 2.75
        box(ax, x, y, 21.2 - 1.7 * i, 2.5, fc=("#ececec", "#e0e0e0", "#d4d4d4")[i], r=0.6, z=2)
        ax.text(x + 0.9, y + 1.2, t, fontsize=5.4, va="center", color=INK, zorder=3)

    # ---- b: direct
    box(ax, 28.0, 52.0, 81.7, 19.6, fc=DIRECT_T, ec=DIRECT, lw=0.9)
    panel(ax, 29.2, 69.6, "b", "Direct: reason in words, state a number", DIRECT)
    ax.text(29.4, 66.6, "\u201cFor each of Olivia\u2019s five available\nmoves, recursively evaluating the\nstated choice rule gives these\n"
            "expected utilities: \u2026\u201d", fontsize=5.6, style="italic", va="top", linespacing=1.35, color=INK)
    ax.text(29.4, 54.3, "FINAL ANSWER: 0.3435733", family=MONO, fontsize=5.6, va="center")
    claim = {2: 1.0, 3: 0.0, 6: 0.4683105, 7: 0.0, 8: 0.4683105}
    fmt = lambda v: ("%.2f" % v).replace("-", "\u2212") if v not in (0, 1) else "%d" % v
    wrong = [k for k in claim if abs(claim[k] - eu[k]) > 0.01]
    board(ax, 59.4, 53.0, 4.25, cells={k: fmt(v) for k, v in claim.items()}, colors={k: BAD for k in wrong},
          fills={k: BAD_T for k in wrong}, size=5.2)
    board(ax, 76.6, 53.0, 4.25, cells={k: fmt(v) for k, v in eu.items()}, size=5.2)
    ax.text(65.8, 67.0, "utilities it states", fontsize=5.5, ha="center", va="center", color=INK2)
    ax.text(83.0, 67.0, "true utilities", fontsize=5.5, ha="center", va="center", color=INK2)
    ax.text(74.4, 59.4, "\u2260", fontsize=9, ha="center", va="center", color=BAD)
    arrow(ax, (90.4, 59.4), (94.2, 59.4), DIRECT)
    ax.text(101.8, 61.0, "0.3436", fontsize=10, weight="bold", ha="center", va="center", color=BAD)
    ax.text(101.8, 57.2, "stated, but wrong", fontsize=5.4, ha="center", va="center", color=INK2)

    # ---- c: WebPPL
    box(ax, 28.0, 20.6, 81.7, 29.6, fc=WEB_T, ec=WEB, lw=0.9)
    panel(ax, 29.2, 48.2, "c", "WebPPL: write the model, let the interpreter compute", WEB)
    box(ax, 29.2, 21.8, 44.6, 20.3, fc="white", r=0.7, z=1.5)
    box(ax, 29.2, 43.2, 44.6, 3.0, fc=BAD_T, r=0.6, z=2)
    ax.text(30.0, 44.65, "run 1", fontsize=5.4, weight="bold", va="center", color=BAD, zorder=3)
    ax.text(34.4, 44.65, "ReferenceError: value is not defined (line 36)", fontsize=5.0, family=MONO, va="center", zorder=3)
    src = [("-", "var value = mem(function(board, player) {"),
           ("+", "var value = function(board, player) {"),
           (" ", "  return hasWon(board, 1) ? 1 :"),
           (" ", "         hasWon(board, -1) ? -1 : ..."),
           (" ", "    var values = map(function(move) {"),
           (" ", "      return value(place(board, move, player),"),
           (" ", "                   -player);"),
           (" ", "    }, moves);"),
           (" ", "    var weights = map(function(v) {"),
           (" ", "      return Math.exp(player * v);"),
           (" ", "    }, values); ...")]
    code(ax, 30.2, 40.8, [(p, t) for p, t in src], size=5.0, step=1.78)
    arrow(ax, (72.4, 43.2), (72.4, 39.6), INK2, lw=0.8, ms=5)
    ax.text(71.6, 36.9, "repair", fontsize=5.4, color=WEB, ha="right", va="center", weight="bold", zorder=5)
    arrow(ax, (73.8, 33.4), (76.6, 33.4), WEB)
    ax.text(77.2, 46.0, "run 2", fontsize=5.4, weight="bold", va="center", color=WEB)
    n = game_tree(ax, ex["tree"], 77.6, 91.0, 25.0, 44.6)
    ax.text(84.2, 23.6, "all %d possible games" % n, fontsize=5.4, ha="center", va="center", color=INK2)
    for lx, name, fc in ((77.9, "O wins", INK), (85.0, "X wins", "white")):
        ax.plot(lx, 21.9, "o", ms=2.2, mfc=fc, mec=INK, mew=0.4, zorder=5)
        ax.text(lx + 0.8, 21.8, name, fontsize=5.0, va="center", color=INK2)
    arrow(ax, (91.8, 33.4), (94.2, 33.4), WEB)
    ax.text(101.8, 44.6, "P(next move)", fontsize=5.5, ha="center", va="center", color=INK2)
    board(ax, 95.4, 30.4, 4.25, cells={k: ("%.2f" % v)[1:] for k, v in prob.items()}, fills={k: blues(v) for k, v in prob.items()},
          size=5.4, target=2)
    ax.text(101.8, 26.9, "0.4238", fontsize=10, weight="bold", ha="center", va="center", color=WEB)
    ax.text(101.8, 23.2, "exact", fontsize=5.4, ha="center", va="center", color=INK2)

    # ---- arrows from the question
    arrow(ax, (23.7, 61.3), (28.0, 61.3), DIRECT, lw=1.3, ms=8)
    arrow(ax, (23.7, 35.4), (28.0, 35.4), WEB, lw=1.3, ms=8)

    # ---- d: every run on this question
    panel(ax, 1.4, 17.6, "d", "Every run on this question (3 samples per model; exact answer 0.4238)")
    x0, cw, gap = 24.2, 6.15, 1.2
    ys = [10.9, 8.2, 4.4, 1.7]
    for j, f in enumerate(FAMS):
        ax.text(x0 + j * (3 * cw + gap) + 1.5 * cw, 14.5, FAM_SHORT[f], fontsize=5.9, ha="center", va="center", weight="bold")
    for on, yt in ((False, 9.55), (True, 3.05)):
        ax.text(1.4, yt, "thinking\n" + ("on" if on else "off"), fontsize=5.6, va="center", color=INK2, linespacing=1.1)
    ax.text(105.8, 14.5, "correct", fontsize=5.6, ha="center", va="center", color=INK2)
    for y, (on, method) in zip(ys, ((False, "Direct"), (False, "WebPPL"), (True, "Direct"), (True, "WebPPL"))):
        col = DIRECT if method == "Direct" else WEB
        ax.text(x0 - 1.6, y, method, fontsize=6, ha="right", va="center", weight="bold", color=col)
        good = 0
        for j, f in enumerate(FAMS):
            for s in range(3):
                r = next(r for r in ex["runs"] if r["model"] == f and r["on"] == on and r["sample"] == s and r["method"] == method)
                x = x0 + j * (3 * cw + gap) + s * cw
                ok = r["status"] == "pass"
                good += ok
                none = r["value"] is None
                box(ax, x + 0.12, y - 1.15, cw - 0.24, 2.3, fc="#dcdcdc" if ok else NONE_T if none else BAD_T, r=0.5, z=2)
                t = "%.4f" % r["value"] if not none else ("no answer" if method == "Direct" else "no run")
                ax.text(x + cw / 2, y, t.replace("0.", ".") if not none else t, fontsize=5.0 if not (none and method == "Direct") else 4.4,
                        ha="center", va="center", color=INK if ok else NONE if none else "#b3191b", zorder=3)
        ax.text(105.8, y, "%d/12" % good, fontsize=6.4, ha="center", va="center", weight="bold")
    save(fig, "fig1_overview")


# --------------------------------------------------------------------------------------------- Figure 2: tasks
# teal marks the queried event; orange and blue stay reserved for the two methods
TEAL, MISS, HIDDEN = "#159480", "#cbd3d1", "#4d8279"
PIPS = {1: [(0, 0)], 2: [(-1, 1), (1, -1)], 3: [(-1, 1), (0, 0), (1, -1)], 4: [(-1, 1), (1, 1), (-1, -1), (1, -1)],
        5: [(-1, 1), (1, 1), (0, 0), (-1, -1), (1, -1)], 6: [(-1, 1), (1, 1), (-1, 0), (1, 0), (-1, -1), (1, -1)]}


def die(ax, x, y, s, v=None):
    box(ax, x, y, s, s, fc="white" if v else HIDDEN, ec=INK if v else HIDDEN, lw=0.7, r=s * 0.2, z=3)
    if v:
        for px, py in PIPS[v]:
            ax.add_patch(Circle((x + s / 2 + px * s * 0.26, y + s / 2 + py * s * 0.27), s * 0.085, fc=INK, ec="none", zorder=4))
    else:
        ax.text(x + s / 2, y + s / 2 - 0.05, "?", color="white", fontsize=6, weight="bold", ha="center", va="center", zorder=4)


SUIT = {"h": "\u2665", "d": "\u2666", "c": "\u2663", "s": "\u2660"}


def playing_card(ax, x, y, c, w=3.7, h=5.0, size=6):
    col = "#c8102e" if c[1] in "hd" else INK
    box(ax, x, y, w, h, fc="white", ec=AXIS, lw=0.6, r=0.5, z=3)
    ax.text(x + w / 2, y + h * 0.69, c[0].replace("T", "10"), fontsize=size, ha="center", va="center", color=col, weight="bold", zorder=4)
    ax.text(x + w / 2, y + h * 0.27, SUIT[c[1]], fontsize=size, ha="center", va="center", color=col, family="DejaVu Sans", zorder=4)


def bars(ax, x, y, w, h, prior, post, labels, hit, ymax):
    """Prior (outline) and posterior (solid; dark where the queried event holds)."""
    n = len(prior)
    cw = w / n
    ax.plot([x, x + w], [y, y], color=AXIS, lw=0.6, zorder=3)
    for i, (a, b) in enumerate(zip(prior, post)):
        cx = x + i * cw
        ax.add_patch(Rectangle((cx + 0.14 * cw, y), 0.72 * cw, h * b / ymax, fc=TEAL if hit[i] else MISS, ec="none", zorder=3))
        ax.add_patch(Rectangle((cx + 0.14 * cw, y), 0.72 * cw, h * a / ymax, fc="none", ec=INK, lw=0.6, ls=(0, (1.6, 1.2)), zorder=4))
        if labels:
            ax.text(cx + cw / 2, y - 1.2, labels[i], fontsize=5.4, ha="center", va="center", color=INK2)


def policy_table(ax, x, y, rows, w, note):
    ax.text(x, y + 2.6, note, fontsize=5.5, va="center", color=INK2)
    for i, (name, p, act) in enumerate(rows):
        yy = y - i * 2.35
        ax.text(x, yy, name, fontsize=5.6, va="center")
        bx, bw = x + 13.2, w - 25.0
        ax.add_patch(Rectangle((bx, yy - 0.65), bw, 1.3, fc="#ececec", ec="none", zorder=2))
        ax.add_patch(Rectangle((bx, yy - 0.65), bw * p, 1.3, fc=TEAL, ec="none", zorder=3))
        ax.text(bx + bw + 0.8, yy, "%.2f" % p, fontsize=5.6, va="center")
        ax.text(x + w, yy, act, fontsize=5.6, va="center", ha="right", weight="bold")


def fig_tasks(save):
    ex = json.load(open(os.path.join(DATA, "examples.json")))
    fig, ax = canvas(110, 50)
    W, xs = 35.6, (0.3, 37.2, 74.1)
    for x in xs:
        box(ax, x, 0.4, W, 49.2, fc="#f7f7f7")
    foot = ["154 problems from 77 seeds", "72 questions from 34 positions", "61 questions from 23 boards"]
    ans = ["answer: one probability", "answer: one probability, then accept or challenge", "answer: P(win, tie, lose), then call or fold"]
    for x, f, a in zip(xs, foot, ans):
        ax.plot([x + 1.2, x + W - 1.2], [6.0, 6.0], color=AXIS, lw=0.5)
        ax.text(x + 1.2, 4.4, f, fontsize=5.8, weight="bold", va="center")
        ax.text(x + 1.2, 2.2, a, fontsize=5.5, va="center", color=INK2)

    # ---- a: textbook
    x = xs[0]
    panel(ax, x + 1.2, 47.5, "a", "Textbook")
    cross = {(c, t): n for c, t, n in ex["cross"]}
    tiers = ["T1", "T2", "T3", "T4"]
    tc = dict(zip(tiers, ("#cdebe4", "#86cbbb", "#35a08a", "#0d5c50")))
    rows = [("compute", "Bayes nets, urns", 34.4), ("nested", "agents about agents", 22.4), ("process", "chains, random walks", 10.4)]
    for cat, desc, y in rows:
        n = sum(cross.get((cat, t), 0) for t in tiers)
        ax.text(x + 11.6, y + 8.3, cat, fontsize=6, weight="bold", va="center")
        ax.text(x + 11.6 + {"compute": 7.7, "nested": 6.4, "process": 7.3}[cat], y + 8.3, desc, fontsize=5.5, va="center", color=INK2)
        cells = [t for t in tiers for _ in range(cross.get((cat, t), 0))]
        for i, t in enumerate(cells):  # one square per problem, five per column
            ax.add_patch(Rectangle((x + 11.6 + (i // 5) * 1.42, y + 5.6 - (i % 5) * 1.42), 1.18, 1.18, fc=tc[t], ec="none", zorder=3))
        ax.text(x + 11.6 + ((n - 1) // 5 + 1) * 1.42 + 0.6, y + 3.4, "%d" % n, fontsize=6, va="center", weight="bold")
    for i, t in enumerate(tiers):
        ax.add_patch(Rectangle((x + 16.9 + i * 4.6, 46.9), 1.18, 1.18, fc=tc[t], ec="none"))
        ax.text(x + 18.5 + i * 4.6, 47.5, t, fontsize=5.4, va="center", color=INK2)

    def node(cx, cy, r=1.25, fc="white"):
        ax.add_patch(Circle((cx, cy), r, fc=fc, ec=INK, lw=0.7, zorder=4))
    gx = x + 1.6
    pts = [(gx + 1.4, 41.4), (gx + 6.2, 41.4), (gx + 3.8, 37.6), (gx + 7.6, 35.2)]  # Bayesian network; shaded = observed
    for a, b in ((0, 2), (1, 2), (2, 3)):
        (x1, y1), (x2, y2) = pts[a], pts[b]
        d = math.hypot(x2 - x1, y2 - y1)
        arrow(ax, (x1 + (x2 - x1) * 1.3 / d, y1 + (y2 - y1) * 1.3 / d), (x2 - (x2 - x1) * 1.3 / d, y2 - (y2 - y1) * 1.3 / d), INK, lw=0.6, ms=4)
    for i, p in enumerate(pts):
        node(*p, fc="#86cbbb" if i == 3 else "white")
    # nested agents: a head whose thought contains a head whose thought ...
    def head(cx, cy, s):
        ax.add_patch(Circle((cx, cy + 0.62 * s), 0.42 * s, fc="#0d5c50", ec="none", zorder=5))
        ax.add_patch(Polygon([(cx - 0.62 * s, cy - 0.7 * s), (cx - 0.5 * s, cy), (cx + 0.5 * s, cy), (cx + 0.62 * s, cy - 0.7 * s)], fc="#0d5c50", ec="none", zorder=5))
    head(gx + 1.1, 24.6, 1.7)
    box(ax, gx + 2.4, 24.3, 6.4, 6.0, fc="white", ec=INK, lw=0.6, r=1.5, z=4)
    head(gx + 3.7, 26.1, 1.1)
    box(ax, gx + 5.0, 26.0, 3.4, 3.4, fc="#cdebe4", ec=INK, lw=0.5, r=0.9, z=5)
    head(gx + 6.7, 27.3, 0.8)
    for k, r in enumerate((0.42, 0.26)):
        ax.add_patch(Circle((gx + 2.6 - 0.1 - k * 0.5, 27.2 - k * 0.55), r, fc="white", ec=INK, lw=0.5, zorder=4))
    for i in range(3):  # Markov chain
        node(gx + 1.0 + i * 3.4, 14.2, 1.1, fc="#86cbbb" if i == 0 else "white")
        if i < 2:
            arrow(ax, (gx + 1.8 + i * 3.4, 15.1), (gx + 3.6 + i * 3.4, 15.1), INK, lw=0.6, rad=-0.55, ms=3.6)
            arrow(ax, (gx + 3.6 + i * 3.4, 13.3), (gx + 1.8 + i * 3.4, 13.3), INK, lw=0.6, rad=-0.55, ms=3.6)

    # ---- b: Liar's Dice
    x = xs[1]
    panel(ax, x + 1.2, 47.5, "b", "Liar\u2019s Dice")
    ax.text(x + 1.2, 44.2, "you hold", fontsize=5.5, va="center", color=INK2)
    ax.text(x + 13.2, 44.2, "the bidder hides", fontsize=5.5, va="center", color=INK2)
    for i, v in enumerate((6, 2)):
        die(ax, x + 1.2 + i * 4.2, 38.8, 3.7, v)
    for i in range(5):
        die(ax, x + 13.2 + i * 4.2, 38.8, 3.7)
    box(ax, x + 13.2, 34.0, 21.0, 3.3, fc="white", ec=INK, lw=0.7, r=1.2, z=3)
    ax.add_patch(Polygon([(x + 19, 37.2), (x + 20.4, 38.5), (x + 21.4, 37.2)], fc="white", ec=INK, lw=0.7, zorder=2.9))
    ax.add_patch(Rectangle((x + 19.1, 36.9), 2.2, 0.45, fc="white", ec="none", zorder=3.1))
    ax.text(x + 23.7, 35.6, "\u201cat least three 6s\u201d", fontsize=6.2, ha="center", va="center", weight="bold", zorder=4)
    prior = [math.comb(5, k) * 5 ** (5 - k) / 6 ** 5 for k in range(6)]
    like = [0.1, 0.4, 0.8, 1, 1, 1]
    z = sum(p * l for p, l in zip(prior, like))
    post = [p * l / z for p, l in zip(prior, like)]
    assert abs(sum(post[2:]) - 0.4495332041571252) < 1e-12
    hit = [k >= 2 for k in range(6)]
    bars(ax, x + 1.2, 20.6, 21.0, 11.0, prior, post, ["%d" % k for k in range(6)], hit, 0.5)
    ax.text(x + 22.8, 19.4, "hidden 6s", fontsize=5.4, va="center", color=INK2)
    lx = x + 22.8
    ax.add_patch(Rectangle((lx, 29.9), 1.5, 1.2, fc="none", ec=INK, lw=0.6, ls=(0, (1.6, 1.2))))
    ax.text(lx + 2.2, 30.5, "before the bid", fontsize=5.4, va="center")
    ax.add_patch(Rectangle((lx, 27.2), 1.5, 1.2, fc=MISS, ec="none"))
    ax.text(lx + 2.2, 27.8, "after: bid false", fontsize=5.4, va="center")
    ax.add_patch(Rectangle((lx, 24.5), 1.5, 1.2, fc=TEAL, ec="none"))
    ax.text(lx + 2.2, 25.1, "after: bid true", fontsize=5.4, va="center")
    policy_table(ax, x + 1.2, 13.4, [("random bidder", 1526 / 7776, "challenge"), ("truth-dependent", 0.44869156130549837, "challenge"),
                                     ("private hand", sum(post[2:]), "challenge")], W - 2.4, "P(bid true), by how the bidder behaves")
    assert abs(1526 / 7776 - sum(prior[2:])) < 1e-12

    # ---- c: Hold'em
    x = xs[2]
    panel(ax, x + 1.2, 47.5, "c", "Texas Hold\u2019em")
    h = ex["holdem"]
    ax.text(x + 1.2, 44.2, "you hold", fontsize=5.5, va="center", color=INK2)
    ax.text(x + 13.2, 44.2, "board", fontsize=5.5, va="center", color=INK2)
    for i, c in enumerate(h["hero"]):
        playing_card(ax, x + 1.2 + i * 4.2, 37.9, c)
    for i, c in enumerate(h["board"]):
        playing_card(ax, x + 13.2 + i * 4.2, 37.9, c)
    box(ax, x + 13.2, 34.0, 21.0, 3.0, fc="white", ec=INK, lw=0.7, r=1.2, z=3)
    ax.text(x + 23.7, 35.45, "opponent bets %d into %d" % (h["bet"], h["pot"]), fontsize=5.5, ha="center", va="center", weight="bold", zorder=4)
    lik = {"pair": 0.3, "flush": 0.9, "straight": 0.9}
    w0 = [q["weight"] for q in h["hands"]]
    w1 = [q["weight"] * lik[q["category"]] for q in h["hands"]]
    pr, po = [v / sum(w0) for v in w0], [v / sum(w1) for v in w1]
    hit = [q["outcome"] == "win" for q in h["hands"]]
    assert abs(sum(p for p, k in zip(po, hit) if k) - 0.4) < 1e-12
    order = sorted(range(6), key=lambda i: not hit[i])
    bars(ax, x + 1.2, 22.6, 24.0, 9.6, [pr[i] for i in order], [po[i] for i in order], None, [hit[i] for i in order], 0.32)
    for j, i in enumerate(order):
        for k, c in enumerate(h["hands"][i]["cards"]):
            cx = x + 1.2 + (j + 0.5) * 4.0
            ax.text(cx - 0.75, 21.3 - k * 1.8, c[0].replace("T", "10"), fontsize=5.0, ha="center", va="center", zorder=4,
                    color="#c8102e" if c[1] in "hd" else INK)
            ax.text(cx + 0.95, 21.3 - k * 1.8, SUIT[c[1]], fontsize=4.8, ha="center", va="center", family="DejaVu Sans",
                    color="#c8102e" if c[1] in "hd" else INK)
    lx = x + 25.8
    ax.text(lx, 30.5, "candidate", fontsize=5.4, va="center", color=INK2)
    ax.text(lx, 28.6, "hands", fontsize=5.4, va="center", color=INK2)
    ax.add_patch(Rectangle((lx, 25.5), 1.5, 1.2, fc=TEAL, ec="none"))
    ax.text(lx + 2.2, 26.1, "you win", fontsize=5.4, va="center")
    ax.add_patch(Rectangle((lx, 23.0), 1.5, 1.2, fc=MISS, ec="none"))
    ax.text(lx + 2.2, 23.6, "you lose", fontsize=5.4, va="center")
    a = ex["holdem_answers"]

    def frac(s):
        n, _, d = s.partition("/")
        return int(n) / int(d or 1)
    policy_table(ax, x + 1.2, 13.4, [(n, frac(a["P05-" + k]["posterior"]["win"]), a["P05-" + k]["optimal"][0]) for n, k in
                                     (("random bettor", "random"), ("omniscient", "omniscient"), ("private hand", "private"))],
                 W - 2.4, "P(win), by how the opponent bets")
    save(fig, "fig2_tasks")


if __name__ == "__main__":
    from make_figures import save
    fig_overview(save)
    fig_tasks(save)
