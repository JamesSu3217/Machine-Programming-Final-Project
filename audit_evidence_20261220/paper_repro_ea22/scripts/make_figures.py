"""Draw every figure of the paper from paper/data/*.csv into paper/figures (vector PDF for LaTeX; PNG copies go to paper/previews).

Encoding used throughout (one rule per channel):
  colour  = method        Direct #f47230 (orange), WebPPL #257de0 (blue)
  fill    = thinking      hollow marker = thinking off, filled = thinking on
  facet   = task / model  (no extra hues)
Error anatomy uses grey for correct outcomes (context) and two validated hues for the two error kinds.
Run: python make_figures.py
"""
import csv
import os
from collections import defaultdict

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

from illustrations import fig_overview, fig_tasks

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
FIGS = os.path.join(os.path.dirname(HERE), "figures")
PREVIEWS = os.path.join(os.path.dirname(HERE), "previews")
os.makedirs(FIGS, exist_ok=True)
os.makedirs(PREVIEWS, exist_ok=True)

DIRECT, WEB = "#f47230", "#257de0"
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
OK1, OK2, BAD, NONE = "#5c5c5c", "#b8b8b8", "#ec4647", "#6a4ce2"
TEXTW = 5.5  # NeurIPS text width, inches

mpl.rcParams.update({
    "font.family": "Arial", "font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7, "xtick.labelsize": 6.5,
    "ytick.labelsize": 6.5, "legend.fontsize": 6.5, "axes.edgecolor": AXIS, "axes.linewidth": 0.6,
    "xtick.color": INK2, "ytick.color": INK2, "axes.labelcolor": INK, "text.color": INK, "xtick.major.width": 0.6,
    "ytick.major.width": 0.6, "xtick.major.size": 2.5, "ytick.major.size": 2.5, "axes.spines.top": False,
    "axes.spines.right": False, "pdf.fonttype": 42,  # embed TrueType, not Type 3
   
    "axes.titleweight": "bold", "axes.titlepad": 4, "legend.frameon": False,
})

FAMS = ["claude", "gpt", "deepseek", "glm"]
FAM_NAME = {"claude": "Claude Sonnet 5.5", "gpt": "GPT-6.1 Terra", "deepseek": "DeepSeek V4.1 Flash", "glm": "GLM-5.2"}
FAM_SHORT = {"claude": "Claude", "gpt": "GPT", "deepseek": "DeepSeek", "glm": "GLM"}


def rows(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save(fig, name):
    fig.savefig(os.path.join(FIGS, name + ".pdf"), bbox_inches="tight", pad_inches=0.02)
    fig.savefig(os.path.join(PREVIEWS, name + ".png"), bbox_inches="tight", pad_inches=0.02, dpi=300)
    plt.close(fig)
    print("saved", name)


def grid(ax, axis="y"):
    ax.grid(axis=axis, color=GRID, lw=0.5, zorder=0)
    ax.set_axisbelow(True)


def mark(ax, x, y, color, on, size=4.2, z=3, **kw):
    ax.plot(x, y, marker=kw.pop("marker", "o"), ms=size, mew=1.0, color=color,
            mfc=color if on else "white", mec=color, ls="none", zorder=z, **kw)


# ----------------------------------------------------------------------------- Figure 3: paired gaps
def fig_gaps():
    g = rows("gaps.csv")
    tasks = ["Textbook", "Liar's Dice", "Hold'em river", "Hold'em two-street"]
    subtitle = {"Textbook": "154 problems \u00b7 362 trials", "Liar's Dice": "72 questions",
                "Hold'em river": "45 questions", "Hold'em two-street": "16 questions"}
    fig, axes = plt.subplots(1, 4, figsize=(TEXTW, 1.85), sharey=True)
    for ax, task in zip(axes, tasks):
        ax.axvspan(0, 104, color=WEB, alpha=0.06, lw=0, zorder=0)
        ax.axvspan(-104, 0, color=DIRECT, alpha=0.06, lw=0, zorder=0)
        ax.axvline(0, color=AXIS, lw=0.7, zorder=1)
        for i, fam in enumerate(FAMS):
            y0 = len(FAMS) - 1 - i
            hit = [r for r in g if r["task"] == task and r["model"] == fam]
            if not hit:
                ax.text(0, y0, "not run", fontsize=5.8, color=INK2, ha="center", va="center")
                continue
            for r in hit:
                on = r["setting"] == "On"
                y = y0 + (-0.17 if on else 0.17)
                d, lo, hi = float(r["delta_pp"]), float(r["low_pp"]), float(r["high_pp"])
                c = WEB if lo > 0 else DIRECT if hi < 0 else "#7d7d7d"  # colour only when the interval excludes zero
                ax.plot([lo, hi], [y, y], color=c, lw=1.6, alpha=0.45, zorder=2, solid_capstyle="round")
                mark(ax, d, y, c, on, size=4.4)
                left = hi > 60
                ax.text(min(lo - 5, d - 12) if left else max(hi + 5, d + 12), y, ("%+d" % np.floor(d + 0.5) if abs(d) >= 0.5 else "0").replace("-", "\u2212"), fontsize=5.4,
                        ha="right" if left else "left", va="center", color=INK if c != "#7d7d7d" else INK2, zorder=4)
        ax.set_xlim(-104, 104)
        ax.set_xticks([-80, -40, 0, 40, 80])
        ax.set_title(task, loc="left", pad=11)
        ax.text(0, 1.015, subtitle[task], transform=ax.transAxes, fontsize=5.8, color=INK2, va="bottom", ha="left")
        grid(ax, "x")
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(range(len(FAMS)))
    axes[0].set_yticklabels([FAM_SHORT[f] for f in reversed(FAMS)])
    fig.supxlabel("Accuracy of WebPPL (after repair) minus Direct, percentage points (95% cluster-bootstrap CI)", fontsize=6.8, y=-0.09)
    for ax in axes:
        ax.text(-100, -0.78, "Direct\nbetter", fontsize=5.2, color=DIRECT, va="center", linespacing=1.0)
        ax.text(100, -0.78, "WebPPL\nbetter", fontsize=5.2, color=WEB, va="center", ha="right", linespacing=1.0)
    axes[0].set_ylim(-1.1, len(FAMS) - 0.5)
    h = [Line2D([], [], marker="o", ls="none", mfc="white", mec=INK, color=INK, ms=4, label="thinking off"),
         Line2D([], [], marker="o", ls="none", mfc=INK, mec=INK, color=INK, ms=4, label="thinking on"),
         Line2D([], [], color=WEB, lw=1.6, alpha=0.6, label="CI favors WebPPL"), Line2D([], [], color=DIRECT, lw=1.6, alpha=0.6, label="CI favors Direct"),
         Line2D([], [], color="#7d7d7d", lw=1.6, alpha=0.6, label="CI includes 0")]
    fig.legend(handles=h, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.16), handletextpad=0.4, columnspacing=1.2, handlelength=1.4)
    fig.subplots_adjust(wspace=0.12)
    save(fig, "fig3_gaps")


# ----------------------------------------------------------------------------- Figure 4: difficulty
def cluster_band(sel, draws=4000, seed=72):
    """Accuracy and 95% percentile interval, resampling seeds with replacement."""
    g = defaultdict(lambda: [0, 0])
    for r in sel:
        g[r["seed"]][0] += int(r["correct"])
        g[r["seed"]][1] += 1
    a = np.array(list(g.values()), float)
    idx = np.random.default_rng(seed).integers(0, len(a), (draws, len(a)))
    boot = 100 * a[idx, 0].sum(1) / a[idx, 1].sum(1)
    return 100 * a[:, 0].sum() / a[:, 1].sum(), np.percentile(boot, 2.5), np.percentile(boot, 97.5)


def fig_difficulty():
    from matplotlib.colors import LinearSegmentedColormap
    tb = rows("textbook_trials.csv")
    dice = rows("dice_trials.csv")
    tiers = ["T1", "T2", "T3", "T4"]
    dfam = ["T1", "T2", "T3", "T4", "joint", "nested", "sensor", "dual"]
    dlab = ["T1", "T2", "T3", "T4", "joint", "nested", "sensor", "dual"]
    fig = plt.figure(figsize=(TEXTW, 2.95))
    gs = fig.add_gridspec(2, 4, height_ratios=[1.25, 1], hspace=0.5, wspace=0.10)
    for j, fam in enumerate(FAMS):
        ax = fig.add_subplot(gs[0, j])
        for method, c in (("Direct", DIRECT), ("WebPPL", WEB)):
            for on in (False, True):
                v = np.array([cluster_band([r for r in tb if r["model"] == (fam + "-think" if on else fam) and r["method"] == method
                                            and r["tier"] == t]) for t in tiers])
                ax.fill_between(range(4), v[:, 1], v[:, 2], color=c, alpha=0.16 if on else 0.08, lw=0, zorder=1)
                ax.plot(range(4), v[:, 0], color=c, lw=1.6 if on else 0.9, ls="-" if on else (0, (3, 1.5)), zorder=2)
                mark(ax, range(4), v[:, 0], c, on, size=3.6)
        ax.set_xticks(range(4))
        ax.set_xticklabels(tiers)
        ax.set_xlim(-0.2, 3.2)
        ax.set_ylim(0, 103)
        ax.set_yticks([0, 25, 50, 75, 100])
        if j:
            ax.set_yticklabels([])
        else:
            ax.set_ylabel("Accuracy (%)")
            ax.text(-0.02, 1.2, "a  Textbook: accuracy by tier (hand-computation load grows T1 \u2192 T4)",
                    transform=ax.transAxes, fontsize=7.2, weight="bold")
        ax.set_title(FAM_SHORT[fam], loc="left")
        grid(ax)
    # b: one cell per question family; categories have no order, so a matrix instead of lines
    cmap = LinearSegmentedColormap.from_list("acc", ["#ffffff", "#d5d5d5", "#4a4a4a"])
    ys = {("Direct", "Off"): 0, ("WebPPL", "Off"): 1, ("Direct", "On"): 2.35, ("WebPPL", "On"): 3.35}
    count = {k: len({r["case"] for r in dice if r["tier"] == k}) for k in dfam}
    for j, fam in enumerate(FAMS):
        ax = fig.add_subplot(gs[1, j])
        for (method, s), y in ys.items():
            for i, k in enumerate(dfam):
                sel = [int(r["correct"]) for r in dice if r["model"] == FAM_NAME[fam] and r["setting"] == s and r["tier"] == k
                       and (r["method"] == "Direct") == (method == "Direct")]
                x = i + (0.3 if i > 3 else 0)
                a = sum(sel) / len(sel)
                ax.add_patch(Rectangle((x, y), 0.94, 0.94, fc=cmap(a), ec="#d0d0d0", lw=0.4))
                ax.text(x + 0.47, y + 0.5, "%d" % sum(sel), fontsize=5.4, ha="center", va="center", color="white" if a > 0.72 else INK)
        ax.set_xlim(-0.05, 8.3)
        ax.set_ylim(4.35, -0.05)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.tick_params(length=0, pad=1.5)
        ax.set_xticks([i + 0.6 + (0.3 if i > 3 else 0) for i in range(8)])
        ax.set_xticklabels(["%s" % l for l in dlab], rotation=55, ha="right", rotation_mode="anchor", fontsize=5.8)
        ax.set_yticks([])
        for i, k in enumerate(dfam):
            ax.text(i + 0.47 + (0.3 if i > 3 else 0), -0.32, "%d" % count[k], fontsize=5.0, ha="center", va="center", color=INK2)
        if j == 0:
            for (method, s), y in ys.items():
                ax.text(-0.3, y + 0.5, method, fontsize=6, ha="right", va="center", weight="bold", color=DIRECT if method == "Direct" else WEB)
            ax.text(-0.3, -0.32, "questions", fontsize=5.4, ha="right", va="center", color=INK2)
            for s, y in (("off", 1.0), ("on", 3.35)):
                ax.text(-4.3, y, "thinking\n" + s, fontsize=5.8, ha="center", va="center", color=INK2, rotation=90, linespacing=1.0)
            ax.text(-0.02, 1.2, "b  Liar's Dice: correct answers by question family (darker = higher accuracy)", transform=ax.transAxes, fontsize=7.2, weight="bold")
    h = [Line2D([], [], color=DIRECT, lw=1.6, marker="o", ms=3.6, mfc=DIRECT, label="Direct, thinking on"),
         Line2D([], [], color=DIRECT, lw=0.9, ls=(0, (3, 1.5)), marker="o", ms=3.6, mfc="white", label="Direct, thinking off"),
         Line2D([], [], color=WEB, lw=1.6, marker="o", ms=3.6, mfc=WEB, label="WebPPL, thinking on"),
         Line2D([], [], color=WEB, lw=0.9, ls=(0, (3, 1.5)), marker="o", ms=3.6, mfc="white", label="WebPPL, thinking off")]
    fig.legend(handles=h, loc="upper center", ncol=4, bbox_to_anchor=(0.51, 1.07), handletextpad=0.4, columnspacing=1.3, handlelength=2.4)
    save(fig, "fig4_difficulty")


# ----------------------------------------------------------------------------- Figure 5: error anatomy
CATS = [("correct, first try", OK1), ("correct after repair", OK2), ("wrong number / ran but wrong", BAD),
        ("no number / never ran", NONE)]


def anatomy_textbook():
    out = {}
    for r in rows("textbook_trials.csv"):
        key = (r["model"].replace("-think", ""), r["setting"], r["method"])
        c = out.setdefault(key, [0, 0, 0, 0])
        if r["method"] == "Direct":
            idx = 0 if r["final_status"] == "pass" else 2 if r["final_status"] == "wrong_answer" else 3
        else:
            last = r["chain"].split(">")[-1] if r["chain"] else ""
            ran = last in ("pass", "wrong_distribution", "format_mismatch")
            idx = (0 if r["first_correct"] == "1" else 1) if r["correct"] == "1" else (2 if ran else 3)
        c[idx] += 1
    return out


def anatomy_dice():
    inv = {"Claude Sonnet 5.5": "claude", "GPT-6.1 Terra": "gpt", "DeepSeek V4.1 Flash": "deepseek", "GLM-5.2": "glm"}
    out = {}
    for r in rows("dice_trials.csv"):
        m = "Direct" if r["method"] == "Direct" else "WebPPL"
        c = out.setdefault((inv[r["model"]], r["setting"], m), [0, 0, 0, 0])
        if m == "Direct":
            idx = 0 if r["correct"] == "1" else 2 if r["status"] == "wrong_answer" else 3
        else:
            ran = r["status"] in ("pass", "wrong_distribution")
            idx = (0 if r["first"] == "1" else 1) if r["correct"] == "1" else (2 if ran else 3)
        c[idx] += 1
    return out


def anatomy_poker(dataset="holdem-v1"):
    out = {}
    for r in rows("poker_trials.csv"):
        if r["dataset"] != dataset:
            continue
        m = "Direct" if r["method"] == "Direct" else "WebPPL"
        c = out.setdefault((r["model"].replace("-think", ""), r["setting"], m), [0, 0, 0, 0])
        if r["correct"] == "1":
            idx = 0 if (m == "Direct" or r["first"] == "1") else 1
        else:
            idx = 2 if r["valid"] == "1" else 3
        c[idx] += 1
    return out


def web_fates():
    """For each thinking setting, how many programs are correct / wrong / failed after run 1, 2 and 3 (all four question sets)."""
    out = {s: [[0, 0, 0] for _ in range(3)] for s in ("Off", "On")}
    trials = []
    for r in rows("textbook_trials.csv"):
        if r["method"] != "Direct" and r["model"].replace("-think", "") in FAMS:
            trials.append((r["setting"], int(r["attempts"]), r["correct"] == "1", r["chain"].split(">")[-1] in ("pass", "wrong_distribution", "format_mismatch")))
    for r in rows("dice_trials.csv"):
        if r["method"] != "Direct":
            trials.append((r["setting"], int(r["repairs"]) + 1, r["correct"] == "1", r["status"] in ("pass", "wrong_distribution")))
    for r in rows("poker_trials.csv"):
        if r["method"] != "Direct":
            trials.append((r["setting"], int(r["repairs"]) + 1, r["correct"] == "1", r["valid"] == "1"))
    for s, k, ok, ran in trials:
        assert ran or k == 3, "a failed program was not sent back twice"
        for i in range(k - 1):
            out[s][i][2] += 1
        out[s][k - 1][0 if ok else 1 if ran else 2] += 1
    for s in out:
        assert sum(out[s][0]) == 1980 and all(out[s][i][2] == sum(out[s][i + 1]) for i in (0, 1))
    return out


def ribbon(ax, x0, x1, a, b, color, alpha):
    """Band from the interval a=(lo, hi) at x0 to b at x1."""
    from matplotlib.path import Path
    from matplotlib.patches import PathPatch
    m = (x0 + x1) / 2
    v = [(x0, a[1]), (m, a[1]), (m, b[1]), (x1, b[1]), (x1, b[0]), (m, b[0]), (m, a[0]), (x0, a[0]), (x0, a[1])]
    k = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.LINETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(v, k), fc=color, ec="none", alpha=alpha, zorder=2))


def draw_flow(ax, f, title):
    """Sankey: run 1 -> run 2 -> run 3 -> final outcome. Heights are proportional to trials."""
    n, gap = 1980.0, 170
    ax.set_xlim(0, 100)
    ax.set_ylim(-gap * 2 - 60, n + 480)
    ax.axis("off")
    ok = [f[i][0] for i in range(3)]
    bad = [f[i][1] for i in range(3)]
    fail = [f[i][2] for i in range(3)]
    xs, w, xf = [0, 25, 50], 2.4, 74
    end = {"ok": (n - sum(ok), n), "bad": (n - sum(ok) - gap - sum(bad), n - sum(ok) - gap)}
    end["fail"] = (end["bad"][0] - gap - fail[2], end["bad"][0] - gap)
    top = n
    pos_ok, pos_bad = n, end["bad"][1]
    for i in range(3):
        total = ok[i] + bad[i] + fail[i]
        lo = top - total
        ax.add_patch(Rectangle((xs[i], lo), w, total, fc=INK2 if i == 0 else NONE, ec="none", zorder=3))
        ax.text(xs[i] + w / 2 if i else 0, n + 60, "run %d" % (i + 1), fontsize=6, ha="center" if i else "left", va="bottom", color=INK2)
        ribbon(ax, xs[i] + w, xf, (top - ok[i], top), (pos_ok - ok[i], pos_ok), OK1 if i == 0 else OK2, 0.55 if i == 0 else 0.8)
        pos_ok -= ok[i]
        ribbon(ax, xs[i] + w, xf, (top - ok[i] - bad[i], top - ok[i]), (pos_bad - bad[i], pos_bad), BAD, 0.6)
        pos_bad -= bad[i]
        nxt = (lo, lo + fail[i])
        if i < 2:
            new_top = lo + fail[i] - gap * 0.9
            ribbon(ax, xs[i] + w, xs[i + 1], nxt, (new_top - fail[i], new_top), NONE, 0.38)
            ax.text((xs[i] + w + xs[i + 1]) / 2, new_top - fail[i] - 30, "%d fail" % fail[i], fontsize=5.8, ha="center", va="top", color=NONE)
            top = new_top
        else:
            ribbon(ax, xs[i] + w, xf, nxt, end["fail"], NONE, 0.38)
    for k, col, lab, v in (("ok", OK1, "correct", sum(ok)), ("bad", BAD, "ran, wrong", sum(bad)), ("fail", NONE, "never ran", fail[2])):
        lo, hi = end[k]
        ax.add_patch(Rectangle((xf, lo), w, hi - lo, fc=col, ec="none", zorder=3))
        y = (lo + hi) / 2
        last = y if k == "ok" else min(y, last - 230)
        ax.text(xf + w + 1.2, last, "%.1f%% %s" % (100 * v / n, lab), fontsize=6, va="center", weight="bold" if k == "ok" else "normal")
    ax.text(xf + w, n + 60, "final", fontsize=6, ha="right", va="bottom", color=INK2)
    ax.text(12, n - ok[0] / 2, "%.1f%% right\nat the first run" % (100 * ok[0] / n), fontsize=5.8, va="center", color=INK, zorder=5, linespacing=1.05)
    ax.text(0, n + 420, title, fontsize=7, weight="bold", va="center")


def fig_anatomy():
    panels = [("Textbook", anatomy_textbook()), ("Liar's Dice", anatomy_dice()), ("Hold'em river", anatomy_poker())]
    fig = plt.figure(figsize=(TEXTW, 3.05))
    top = fig.add_gridspec(1, 2, top=0.985, bottom=0.67, wspace=0.2)
    fates = web_fates()
    for j, s in enumerate(("Off", "On")):
        draw_flow(fig.add_subplot(top[0, j]), fates[s], "thinking " + s.lower())
    fig.text(0.075, 1.0, "a  What happens to 1,980 WebPPL trials per thinking setting", fontsize=7.2, weight="bold", va="bottom")
    fig.text(0.075, 0.612, "b  Outcome of every trial by model", fontsize=7.2, weight="bold", va="bottom")
    bot = fig.add_gridspec(1, 3, top=0.515, bottom=0.0, wspace=0.16)
    axes = [fig.add_subplot(bot[0, 0])]
    axes += [fig.add_subplot(bot[0, k], sharey=axes[0]) for k in (1, 2)]
    labels, ys = [], []
    for ax, (title, data) in zip(axes, panels):
        y = 0
        ticks = []
        for fam in FAMS:
            for setting in ("Off", "On"):
                for k, m in enumerate(("Direct", "WebPPL")):
                    yy = -(y * 2.35 + k * 0.95)
                    c = data.get((fam, setting, m))
                    if c:
                        n = sum(c)
                        left = 0
                        for (name, col), v in zip(CATS, c):
                            w = 100 * v / n
                            if w > 0:
                                ax.barh(yy, w - (0.6 if w > 1.2 else 0), left=left, height=0.8, color=col, lw=0, zorder=2)
                            left += w
                    else:
                        ax.text(50, yy, "not run", fontsize=5.4, color=INK2, ha="center", va="center")
                    ax.text(-2, yy, "D" if m == "Direct" else "W", fontsize=5.6, ha="right", va="center",
                            color=DIRECT if m == "Direct" else WEB, weight="bold")
                ticks.append(-(y * 2.35 + 0.475))
                if ax is axes[0]:
                    labels.append("%s %s" % (FAM_SHORT[fam], setting.lower()))
                y += 1
        ys = ticks
        ax.set_xlim(0, 100)
        ax.set_xticks([0, 50, 100])
        ax.set_title(title, loc="left")
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0, pad=9, labelleft=ax is axes[0])
        ax.set_xlabel("% of trials")
    axes[0].set_yticks(ys)
    axes[0].set_yticklabels(labels)
    h = [Patch(color=c, label=n) for n, c in CATS]
    fig.legend(handles=h, loc="upper center", ncol=4, bbox_to_anchor=(0.52, 0.615), handlelength=1.0, columnspacing=1.2)
    save(fig, "fig5_anatomy")


# ----------------------------------------------------------------------------- Figure 6: cost
def fig_cost():
    """Paired rows: tokens per trial of the two methods on a log axis, with both accuracies printed at the right."""
    team = rows("team_comparison.csv")
    panels = [("textbook", "E1", "Textbook"), ("liars-dice", "matched-72", "Liar's Dice"), ("texas-holdem", "holdem-v1", "Hold'em river")]
    fig, axes = plt.subplots(1, 3, figsize=(TEXTW, 1.85), sharey=True)
    yy = {(s, f): -(i + (4.7 if s == "Off" else 0)) for s in ("On", "Off") for i, f in enumerate(FAMS)}
    for ax, (task, ds, title) in zip(axes, panels):
        sel = [r for r in team if r["task"] == task and r["dataset"] == ds and r["model"].replace("-think", "") in FAMS]
        assert len(sel) == 8, (task, len(sel))
        for r in sel:
            y, on, n = yy[(r["setting"], r["model"].replace("-think", ""))], r["setting"] == "On", int(r["n"])
            d, w = int(r["direct_tokens"]) / n, int(r["web_tokens"]) / n
            ax.plot([d, w], [y, y], color=WEB if w < d else DIRECT, lw=2.6, alpha=0.28, zorder=2, solid_capstyle="butt")
            mark(ax, d, y, DIRECT, on, size=4.4)
            mark(ax, w, y, WEB, on, size=4.4)
            ax.text(max(d, w) * 1.28, y, ("%.2f\u00d7" % (w / d)), fontsize=5.4, va="center", color=INK2)
            for x, c, k in ((1.10, DIRECT, "direct_correct"), (1.25, WEB, "web_correct")):
                ax.text(x, y, "%.0f" % (100 * int(r[k]) / n), fontsize=5.8, ha="right", va="center", color=INK, transform=ax.get_yaxis_transform(),
                        weight="bold" if int(r[k]) == max(int(r["direct_correct"]), int(r["web_correct"])) else "normal")
        ax.set_xscale("log")
        ax.set_xlim(330, 260000)
        ax.set_xticks([1e3, 1e4, 1e5])
        ax.set_xticklabels(["1k", "10k", "100k"])
        ax.set_ylim(-8.4, 0.6)
        ax.set_title(title, loc="left")
        ax.text(1.165, 1.75, "accuracy (%)", fontsize=5.6, ha="center", va="center", color=INK2, transform=ax.get_yaxis_transform())
        for x, c, l in ((1.10, DIRECT, "D"), (1.25, WEB, "W")):
            ax.text(x, 0.9, l, fontsize=5.8, ha="right", va="center", color=c, weight="bold", transform=ax.get_yaxis_transform())
        ax.set_xlabel("Tokens per trial (log scale)")
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
        grid(ax, "x")
    axes[0].set_yticks([yy[(s, f)] for s in ("On", "Off") for f in FAMS])
    axes[0].set_yticklabels([FAM_SHORT[f] for _ in range(2) for f in FAMS])
    for s, y in (("on", -1.5), ("off", -6.2)):
        axes[0].text(-0.52, y, "thinking " + s, fontsize=6.2, rotation=90, ha="center", va="center", weight="bold", transform=axes[0].get_yaxis_transform())
    h = [Line2D([], [], marker="o", ls="none", color=DIRECT, mfc=DIRECT, ms=4, label="Direct"),
         Line2D([], [], marker="o", ls="none", color=WEB, mfc=WEB, ms=4, label="WebPPL"),
         Line2D([], [], color=WEB, lw=2.6, alpha=0.28, label="WebPPL cheaper"), Line2D([], [], color=DIRECT, lw=2.6, alpha=0.28, label="Direct cheaper")]
    fig.legend(handles=h, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 1.11), handletextpad=0.4, columnspacing=1.4)
    fig.subplots_adjust(wspace=0.42)
    save(fig, "fig6_cost")


# ----------------------------------------------------------------------------- Appendix figure: dice predictions
def fig_dice_scatter():
    d = rows("dice_trials.csv")
    shapes = {"Claude Sonnet 5.5": "o", "GPT-6.1 Terra": "s", "DeepSeek V4.1 Flash": "^", "GLM-5.2": "D"}
    fig, axes = plt.subplots(1, 4, figsize=(TEXTW, 1.72), sharey=True)
    combos = [("Direct", "Off"), ("Original WebPPL", "Off"), ("Direct", "On"), ("Original WebPPL", "On")]
    for ax, (m, s) in zip(axes, combos):
        col = DIRECT if m == "Direct" else WEB
        on = s == "On"
        ax.add_patch(Rectangle((0, 0.5), 0.5, 0.5, fc="#f1f1f1", ec="none", zorder=0))
        ax.add_patch(Rectangle((0.5, 0), 0.5, 0.5, fc="#f1f1f1", ec="none", zorder=0))
        ax.plot([0, 1], [0, 1], color=AXIS, lw=0.7, zorder=1)
        sel = [r for r in d if r["method"] == m and r["setting"] == s]
        miss = 0
        for r in sel:
            if r["prediction"] in ("", None):
                miss += 1
                continue
            x, y = float(r["target"]), float(r["prediction"])
            ax.plot(x, y, marker=shapes[r["model"]], ms=2.2 if r["model"] == "GLM-5.2" else 2.6, clip_on=False, mew=0.6, mec=col, mfc=col if on else "white",
                    alpha=0.85, ls="none", zorder=2)
        acc = sum(int(r["correct"]) for r in sel)
        dec = 0
        for r in sel:
            if r["prediction"] not in ("", None):
                dec += (float(r["prediction"]) >= 0.5) == (float(r["target"]) >= 0.5)
        ax.text(0, 1.05, "accurate %d/%d\nright action %d/%d" % (acc, len(sel), dec, len(sel)),
                transform=ax.transAxes, fontsize=5.4, va="bottom", color=INK2)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_aspect("equal")
        ax.set_xticks([0, 0.5, 1])
        ax.set_xticklabels(["0", ".5", "1"])
        ax.set_yticks([0, 0.5, 1])
        ax.set_yticklabels(["0", ".5", "1"])
        ax.set_title("%s, thinking %s" % ("Direct" if m == "Direct" else "WebPPL", s.lower()), loc="left", color=col, fontsize=7, pad=19)
        ax.set_xlabel("Exact posterior")
    axes[0].set_ylabel("Predicted")
    h = [Line2D([], [], marker=v, ls="none", mec=INK2, mfc="white", ms=3.4, label=k) for k, v in shapes.items()]
    h.append(Patch(fc="#f1f1f1", ec="none", label="wrong accept/challenge"))
    fig.legend(handles=h, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.2), handletextpad=0.25, columnspacing=1.0)
    fig.subplots_adjust(wspace=0.12)
    save(fig, "figA1_dice_scatter")


if __name__ == "__main__":
    fig_overview(save)
    fig_tasks(save)
    fig_gaps()
    fig_difficulty()
    fig_anatomy()
    fig_cost()
    fig_dice_scatter()
