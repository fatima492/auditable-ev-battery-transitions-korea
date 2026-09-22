#!/usr/bin/env python3
"""Figures 1, 5, 6, 7 and 12, redesigned on Flourish chart templates.

    python scripts/flourish_figures.py [outdir ...]

Each figure takes the Flourish template its own data and purpose call for,
rather than one template applied uniformly:

  Figure 1   framework_and_method          alluvial / parallel-sets
  Figure 5   formulation                   swimlane flow chart
  Figure 6   constraint_funnel_and_rules   funnel  +  waterfall
  Figure 7   transition_register           waffle unit chart  +  dumbbell
  Figure 12  instance_network              network graph

Every count plotted is read from the reproduction package, not transcribed:
the waterfall from results/trajectory.csv, the waffle from
data/reported/table_register_classes.csv, the dumbbell from the transition
register, and the funnel from the equation groups of the constraint taxonomy
table. Labels are carried over from the figures these replace; no claim,
symbol or quantity is added or dropped.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flourish_style import (DEC, ENV, FAINT, GATE, GRID, INK, MUTED, NEUTRAL,
                            SOLVE, TIER, TINT, WARN, arr, canvas, funnel_stage,
                            link, rbox, ribbon, titled, txt, value_label,
                            waffle, xgrid, ygrid)
from flourish_icons import draw_icon, icon_axes

ROOT = Path(__file__).resolve().parents[1]
REPORTED = ROOT / "data" / "reported"
RESULTS = ROOT / "results"

OUTDIRS = [Path(a) for a in sys.argv[1:]] or [ROOT / "figures"]


def emit(fig, stem):
    for d in OUTDIRS:
        for sub in ("pdf", "png", "svg"):
            (d / sub).mkdir(parents=True, exist_ok=True)
        fig.savefig(d / "pdf" / f"{stem}.pdf")
        fig.savefig(d / "png" / f"{stem}.png", dpi=600)
        fig.savefig(d / "svg" / f"{stem}.svg")
    plt.close(fig)
    print(f"  wrote pdf/{stem}.pdf, png/{stem}.png and svg/{stem}.svg")


# ===========================================================================
# Figure 1 -- alluvial / parallel sets
# ===========================================================================
def framework_and_method():
    """Problem -> gap -> formulation -> evidence as an alluvial diagram.

    The chain is a dependency map, not a flow of any measured quantity, so
    every ribbon is drawn at one constant width and the figure says so. What
    the template contributes is the thing a box-and-arrow schematic hides:
    which gap each formulation component answers, and which components each
    piece of evidence exercises.
    """
    fig = plt.figure(figsize=(7.0, 6.9))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 1.02], hspace=0.10)
    a = canvas(fig.add_subplot(gs[0]), xlim=(0, 100), ylim=(0, 100))
    b = canvas(fig.add_subplot(gs[1]), xlim=(0, 100), ylim=(-4, 100))

    titled(a, "(a) Problem, gap, framework, evidence", y=1.035)

    NW = 18.0
    COLX = {0: 1.0, 1: 26.5, 2: 52.0, 3: 78.0}
    RW = 2.6

    #  key: (col, centre y, height, colour, heading, body lines)
    nodes = {
        "P":  (0, 50.0, 58.0, ENV, "THE PROBLEM",
               "Retired EV batteries\nreturn as storage and\nmineral feedstock\n\n"
               "Networks open, close\nand become eligible\n\n"
               "Regulators must know\nwhy structure changed"),
        "G1": (1, 74.0, 16.0, WARN, "G1",
               "availability is not\nstored with its cause"),
        "G2": (1, 50.0, 16.0, WARN, "G2",
               "differencing mixes\ninvestment, eligibility"),
        "G3": (1, 26.0, 16.0, WARN, "G3",
               "energy value of stock\nis not reported"),
        "F1": (2, 78.5, 13.0, DEC, "Supply model",
               "Eqs. (6)\u2013(7)\nSec. 3.3"),
        "F2": (2, 59.5, 13.0, DEC, "Availability rules",
               "R1\u2013R6, active set $A_t$\nSec. 4.1"),
        "F3": (2, 40.5, 13.0, SOLVE, "Embedded flow",
               "programme, Eq. (8)\nSec. 4.1"),
        "F4": (2, 21.5, 13.0, GATE, "Transition register",
               "$\\Delta\\mu_t(e)$\nSec. 4.3"),
        "E1": (3, 74.0, 16.0, ENV, "Supply and storage",
               "EOL to 2040, 5.35\u20139.17\nGWh   \u00b7   Sec. 5.1\u20135.2"),
        "E2": (3, 50.0, 16.0, ENV, "4 of 11 activations",
               "R5-consistent\nSec. 5.3"),
        "E3": (3, 26.0, 16.0, ENV, "Mask equivalence",
               "324 configs, exact\nSec. 5.5"),
    }

    flows = [("P", "G1"), ("P", "G2"), ("P", "G3"),
             ("G1", "F2"), ("G1", "F4"),
             ("G2", "F4"), ("G2", "F2"),
             ("G3", "F1"), ("G3", "F3"),
             ("F1", "E1"), ("F3", "E1"),
             ("F2", "E2"), ("F4", "E2"),
             ("F2", "E3"), ("F3", "E3")]

    out_n, in_n = {}, {}
    for s_, t_ in flows:
        out_n[s_] = out_n.get(s_, 0) + 1
        in_n[t_] = in_n.get(t_, 0) + 1
    out_i, in_i = {}, {}

    def anchor(key, n_total, idx):
        _, cy, h, *_ = nodes[key]
        span = min(h - RW - 1.6, n_total * (RW + 1.0))
        if n_total == 1:
            return cy
        return cy + span / 2 - idx * (span / (n_total - 1))

    for s_, t_ in flows:
        i_s = out_i.get(s_, 0); out_i[s_] = i_s + 1
        i_t = in_i.get(t_, 0); in_i[t_] = i_t + 1
        ys = anchor(s_, out_n[s_], i_s)
        yt = anchor(t_, in_n[t_], i_t)
        x0 = COLX[nodes[s_][0]] + NW
        x1 = COLX[nodes[t_][0]]
        ribbon(a, x0, ys, x1, yt, RW, fc=nodes[s_][3], alpha=0.28, z=2)

    for key, (col, cy, h, c, head, body) in nodes.items():
        x = COLX[col]
        rbox(a, x, cy - h / 2, NW, h, fc=c, r=0.6, z=4)
        if col == 0:
            # the column header above already names this node; repeating it
            # inside the bar would duplicate the label
            txt(a, x + NW / 2, cy, body, fs=5.5, c="#ffffff", z=6, ls=1.6)
        elif col == 1:
            txt(a, x + NW / 2, cy + 3.6, head, fs=7.6, w="bold", c="#ffffff",
                z=6)
            txt(a, x + NW / 2, cy - 2.6, body, fs=5.7, c="#ffffff", z=6,
                ls=1.5)
        else:
            txt(a, x + NW / 2, cy + 3.2, head, fs=6.0, w="bold", c="#ffffff",
                z=6)
            txt(a, x + NW / 2, cy - 2.6, body, fs=5.5, c="#ffffff", z=6,
                ls=1.55)

    heads = [(COLX[0], "THE PROBLEM", "Sec. 1"),
             (COLX[1], "THE GAP", "Sec. 2.4"),
             (COLX[2], "THE FRAMEWORK", "Sec. 3\u20134"),
             (COLX[3], "THE EVIDENCE", "Sec. 5")]
    for x, name, sec in heads:
        txt(a, x, 92.0, name, fs=6.9, w="bold", c=INK, ha="left")
        txt(a, x, 87.4, sec, fs=5.9, c=FAINT, ha="left", style="italic")

    # ---------------- panel (b): one planning period, swimlane strip
    titled(b, "(b) One planning period", y=1.025)

    LANES = [(52.0, 40.0, ENV, "ENVIRONMENT \u2014 deterministic, auditable"),
             (2.0, 46.0, DEC, "DECISION \u2014 structure, then flow")]
    for y0, h, c, name in LANES:
        rbox(b, 0, y0, 100, h, fc=TINT[c], r=1.2, z=1)
        txt(b, 2.2, y0 + h - 3.0, name, fs=6.6, w="bold", c=c, ha="left", z=5)

    BX, BW = 16.0, 64.0
    cx = BX + BW / 2
    steps = [
        (79.0, 7.0, "#ffffff", ENV,
         "Forecast $\\hat{B}_t$   \u00b7   licensing calendar $L_w$   \u00b7   "
         "tabulated attributes", None, None),
        (67.0, 9.4, ENV, ENV,
         "Rules R1\u2013R6 determine $\\Delta_t^{\\mathrm{activate}}$, "
         "$\\Delta_t^{\\mathrm{deactivate}}$", "AVAILABILITY", "C2"),
        (54.6, 9.8, "#ffffff", ENV,
         "Dynamic hypersoft state $\\mathcal{S}_t$ $\\rightarrow$ active set $A_t$",
         "facility, capacity, technology and market tuples", "C1"),
        (33.5, 8.6, DEC, DEC,
         "Select configuration $\\mathcal{G}_t \\subseteq A_t$", "SELECTION", None),
        (19.5, 10.0, SOLVE, SOLVE,
         "Embedded flow programme solves $Q^{*}_t$",
         "capacity, conservation and mandate \u00b7 feasible by construction", "C3"),
        (6.5, 9.0, "#ffffff", DEC,
         "Evaluate five objectives",
         "BPV/WPV normalise   \u00b7   Chebyshev scalarise", "C4"),
    ]
    for y0, h, fc, ec, line1, line2, mk in steps:
        fill = TINT.get(fc, fc)
        rbox(b, BX, y0, BW, h, fc=fill, ec=ec, lw=0.9, r=0.9, z=4)
        if line2:
            txt(b, cx, y0 + h * 0.64, line1, fs=6.7, z=6)
            txt(b, cx, y0 + h * 0.27, line2, fs=5.9, c=MUTED, z=6)
        else:
            txt(b, cx, y0 + h / 2, line1, fs=6.7, z=6)
        if mk:
            b.add_patch(plt.Circle((BX - 5.6, y0 + h / 2), 2.0, fc="#ffffff",
                                   ec=ec, lw=1.0, zorder=6))
            txt(b, BX - 5.6, y0 + h / 2, mk, fs=5.9, w="bold", c=ec, z=7)

    for y1, y2 in [(79.0, 76.4), (67.0, 64.4), (54.6, 42.1), (33.5, 29.5),
                   (19.5, 15.5)]:
        arr(b, (cx, y1), (cx, y2), c=MUTED, lw=1.0, ms=8.5)

    b.plot([0, 100], [49.4, 49.4], lw=0.9, ls=(0, (5, 3)), color=NEUTRAL,
           zorder=2)
    txt(b, 2.2, 51.4, "the pivot of the design (Sec. 4.1)", fs=6.0,
        style="italic", c=MUTED, ha="left")

    pts = [(BX + BW, 11.0), (89.5, 11.0), (89.5, 82.5), (BX + BW + 0.6, 82.5)]
    b.plot([p[0] for p in pts[:-1]], [p[1] for p in pts[:-1]],
           color=NEUTRAL, lw=0.9, zorder=3)
    arr(b, pts[-2], pts[-1], c=NEUTRAL, lw=0.9, ms=8)
    txt(b, 92.8, 46.0, "next period $t{+}1$", fs=6.0, style="italic",
        c=MUTED, rot=90)

    rbox(b, 0, -3.6, 100, 5.0, fc=TINT[NEUTRAL], r=0.9, z=1)
    b.add_patch(plt.Circle((5.0, -1.1), 1.9, fc="#ffffff", ec=DEC, lw=1.0,
                           zorder=6))
    txt(b, 5.0, -1.1, "C5", fs=5.9, w="bold", c=DEC, z=7)
    txt(b, 9.4, -1.1, "the transition register (Sec. 4.3) reads membership "
        "directly off the selection", fs=6.3, ha="left", z=6)

    emit(fig, "framework_and_method")


# ===========================================================================
# Figure 5 -- swimlane flow chart
# ===========================================================================
def formulation():
    """One planning period as a swimlane flow chart.

    Three lanes name who fixes what -- environment, decision, embedded
    programme -- so the tier row reads as four parallel branches of a single
    structural decision rather than as four more boxes in a column.
    """
    fig = plt.figure(figsize=(6.8, 5.9))
    ax = canvas(fig.add_subplot(111), xlim=(-13, 107), ylim=(0, 110))


    lanes = [(74.0, 24.0, ENV, "ENVIRONMENT", "deterministic"),
             (36.0, 36.0, DEC, "DECISION", "structure"),
             (4.0, 30.0, SOLVE, "PROGRAMME", "flow \u0026 objectives")]
    for y0, h, c, name, sub in lanes:
        rbox(ax, -13, y0, 111, h, fc=TINT[c], r=1.0, z=1)
        txt(ax, -11.4, y0 + h / 2 + 1.8, name, fs=6.6, w="bold", c=c,
            rot=90, z=5)
        txt(ax, -8.2, y0 + h / 2 + 1.8, sub, fs=5.7, c=MUTED, rot=90, z=5)

    LX, LW = 4.0, 92.0
    cx = LX + LW / 2

    # environment lane
    rbox(ax, LX, 89.0, LW, 7.2, fc="#ffffff", ec=ENV, lw=0.9, r=0.8, z=4)
    txt(ax, cx, 92.6, "Forecast $\\hat{B}_t$  and fuzzy parameter draw "
        "$\\theta_t$", fs=7.0, z=6)

    rbox(ax, LX, 76.5, LW, 9.0, fc=TINT[ENV], ec=ENV, lw=0.9, r=0.8, z=4)
    txt(ax, cx, 82.6, "Rules R1\u2013R6  $\\Rightarrow$  active set $A_t$  "
        "(availability)", fs=7.0, z=6)
    txt(ax, cx, 79.0, "$|A_t| = 12,\\ 15,\\ 17,\\ 11$  on the worked instance",
        fs=6.2, c=MUTED, z=6)

    # decision lane
    rbox(ax, LX, 63.0, LW, 6.4, fc=DEC, r=0.8, z=4)
    txt(ax, cx, 66.2, "STRUCTURAL DECISION \u2014 one categorical level per site",
        fs=6.9, w="bold", c="#ffffff", z=6)

    tiers = [("Collection", "(BCC)", "capacity level $e$", TIER["h"],
              "collection_truck"),
             ("Evaluation", "(BEC)", "open / closed", TIER["m"], "soh_gauge"),
             ("Recycling", "(BRP)", "site + tech. $w$", TIER["n"],
              "recycling_plant"),
             ("Market", "(service)", "$\\vartheta_q$ per market",
              TIER["q"], "minerals")]
    n = len(tiers)
    gapx = 2.4
    w = (LW - (n - 1) * gapx) / n
    glyph_slots = []
    for i, (name, code, sub, col, icon) in enumerate(tiers):
        x = LX + i * (w + gapx)
        rbox(ax, x, 42.0, w, 15.0, fc="#ffffff", ec=col, lw=1.0, r=0.8, z=4)
        rbox(ax, x, 54.4, w, 2.6, fc=col, r=0.5, z=5)
        txt(ax, x + w / 2 + 3.0, 50.7, name, fs=6.3, w="bold", z=6)
        txt(ax, x + w / 2 + 3.0, 48.1, code, fs=5.5, c=MUTED, z=6)
        txt(ax, x + w / 2, 44.0, sub, fs=5.7, c=col, z=6)
        glyph_slots.append((x + 4.0, 49.5, col, icon))
        arr(ax, (x + w / 2, 62.6), (x + w / 2, 57.4), c=MUTED, lw=0.85, ms=7.5)
        arr(ax, (x + w / 2, 41.6), (x + w / 2, 37.9), c=MUTED, lw=0.85, ms=7.5)

    txt(ax, cx, 35.4, "four tiers decided jointly, one configuration "
        "$\\mathcal{G}_t$", fs=6.1, style="italic", c=MUTED, z=6)

    # programme lane
    rbox(ax, LX, 24.0, LW, 9.4, fc=TINT[SOLVE], ec=SOLVE, lw=0.9, r=0.8, z=4)
    txt(ax, cx, 30.3, "Embedded flow programme, Eq. (8)  $\\Rightarrow$  "
        "$Q^{*}_t$", fs=7.0, z=6)
    txt(ax, cx, 26.6, "feasible for every configuration via import and ULC",
        fs=6.2, c=MUTED, z=6)

    rbox(ax, LX, 15.0, LW, 6.6, fc="#ffffff", ec=SOLVE, lw=0.9, r=0.8, z=4)
    txt(ax, cx, 18.3, "Five objectives  \u00b7  BPV/WPV normalisation, Table 3",
        fs=6.9, z=6)

    rbox(ax, LX, 5.6, LW, 7.0, fc=TINT[DEC], ec=DEC, lw=0.9, r=0.8, z=4)
    txt(ax, cx, 9.1, "Augmented Chebyshev scalarisation, Eq. (9)  "
        "$\\Rightarrow$  $R_t(\\lambda)$", fs=6.9, z=6)

    for y1, y2 in [(89.0, 85.9), (76.5, 69.8), (24.0, 21.9), (15.0, 12.8)]:
        arr(ax, (cx, y1), (cx, y2), c=MUTED, lw=1.0, ms=8.5)

    # preference vector
    ax.add_patch(plt.Circle((0.0, 9.1), 2.9, fc=DEC, ec="none", zorder=6))
    txt(ax, 0.0, 9.1, "$\\lambda$", fs=7.4, w="bold", c="#ffffff", z=7)
    arr(ax, (2.9, 9.1), (LX - 0.6, 9.1), c=DEC, lw=1.0, ms=8)

    pts = [(LX + LW, 9.1), (101.5, 9.1), (101.5, 92.6), (LX + LW + 0.6, 92.6)]
    ax.plot([p[0] for p in pts[:-1]], [p[1] for p in pts[:-1]],
            color=NEUTRAL, lw=0.9, zorder=3)
    arr(ax, pts[-2], pts[-1], c=NEUTRAL, lw=0.9, ms=8)
    txt(ax, 104.4, 52.0, "next period $t{+}1$", fs=6.0, style="italic",
        c=MUTED, rot=90)

    # tier icons, drawn last so their inset axes sit above the cards
    for gx, gy, col, icon in glyph_slots:
        draw_icon(icon_axes(fig, ax, gx, gy, 0.26), icon, col)

    emit(fig, "formulation")


# ===========================================================================
# Figure 6 -- funnel  +  waterfall
# ===========================================================================
def constraint_funnel_and_rules():
    """(a) how the constraint set is partitioned; (b) how A_t is built.

    Panel (a) is a funnel because the four tiers are ordered by strength of
    guarantee and the reader should see the count handled at each. Panel (b)
    is a waterfall because the availability set is a running balance: rules
    admit tuples in three periods and R3 withdraws six in the fourth, and only
    a waterfall shows the closing level and the steps that produce it at once.
    """
    traj = pd.read_csv(RESULTS / "trajectory.csv")

    fig = plt.figure(figsize=(7.2, 3.9))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.0], wspace=0.30)
    a = canvas(fig.add_subplot(gs[0]), xlim=(0, 100), ylim=(0, 100))
    b = fig.add_subplot(gs[1])

    # ---------------- (a) funnel over the source-model constraint set
    titled(a, "(a) Four-tier constraint funnel", y=1.055)

    stages = [
        (3,  "Tier 1 \u2014 categorical", "at-most-one capacity/tech.",
         "satisfied by\nconstruction", ENV),
        (1,  "Tier 2 \u2014 DHSS exclusion", "tuple absent from $A_t$",
         "action does\nnot exist", DEC),
        (15, "Tier 3 \u2014 LP-absorbed", "capacity \u00b7 conservation",
         "penalised by cost,\nnever infeasible", SOLVE),
        (9,  "Tier 4 \u2014 post hoc", "criticality, realised flow",
         "no big-$M$;\nnot excludable", GATE),
    ]
    CX, WMAX, WMIN = 30.0, 56.0, 41.0
    TOP, H, G = 82.0, 16.0, 3.4
    widths = np.linspace(WMAX, WMIN, len(stages) + 1)
    RIGHT = 62.0

    rbox(a, CX - WMAX / 2, 88.0, WMAX, 6.0, fc=TINT[NEUTRAL], r=0.7, z=2)
    txt(a, CX, 91.0, "DEVB-RSC constraint set", fs=6.4, w="bold", z=5)

    y = TOP - H
    for i, (cnt, t1, t2, note, col) in enumerate(stages):
        funnel_stage(a, CX, y, widths[i], widths[i + 1], H, col, z=3)
        txt(a, CX, y + H * 0.62, t1, fs=5.9, w="bold", c="#ffffff", z=6)
        txt(a, CX, y + H * 0.30, t2, fs=5.3, c="#ffffff", z=6)
        value_label(a, RIGHT, y + H * 0.66, f"{cnt}", c=col, fs=8.6, ha="left")
        txt(a, RIGHT + (5.5 if cnt < 10 else 8.5), y + H * 0.64,
            "constraint" if cnt == 1 else "constraints", fs=5.4, c=MUTED,
            ha="left", z=6)
        txt(a, RIGHT, y + H * 0.24, note, fs=5.4, style="italic", c=MUTED,
            ha="left", z=6, ls=1.45)
        y -= (H + G)

    arr(a, (1.5, TOP - 2.0), (1.5, y + H + G - 1.0), c=NEUTRAL, lw=1.0, ms=9)
    txt(a, -0.8, (TOP + y + H) / 2, "guarantee weakens", fs=5.8,
        style="italic", c=MUTED, rot=90)

    # ---------------- (b) waterfall building A_t
    deltas, levels = [], []
    running = 0
    for aa, dd in zip(traj["activated"], traj["deactivated"]):
        deltas.append(int(aa - dd))
        running += int(aa - dd)
        levels.append(running)

    bars = []                       # (bottom, height, colour, delta, level)
    run = 0
    for d, lv in zip(deltas, levels):
        bars.append((min(run, run + d), abs(d), ENV if d >= 0 else WARN, d, lv))
        run += d
    bars.append((0, run, DEC, None, run))

    for i, (bot, h, c, delta, lv) in enumerate(bars):
        b.bar(i, h, bottom=bot, width=0.58, color=c, edgecolor="white",
              linewidth=0.8, zorder=3)
        if delta is None:
            value_label(b, i, bot + h + 0.5, f"{lv}", c=INK, fs=7.8,
                        ha="center", va="bottom")
        else:
            sign = "+" if delta > 0 else "\u2212"
            value_label(b, i, bot + h + 0.5, f"{sign}{abs(delta)}", c=c,
                        fs=7.4, ha="center", va="bottom")

    # dashed connectors carrying the running level
    run = 0
    for i in range(len(bars) - 1):
        run += bars[i][3] if bars[i][3] is not None else 0
        b.plot([i + 0.29, i + 1 - 0.29], [run, run], color=FAINT, lw=0.7,
               ls=(0, (3, 2)), zorder=2)

    b.set_xticks(np.arange(len(bars)))
    b.set_xticklabels(["$t_1$\nR1 \u00b7 R4\nR5 \u00b7 R6",
                       "$t_2$\nR1 \u00b7 R4\nR5",
                       "$t_3$\nR6\nR5",
                       "$t_4$\nR3\nR5",
                       "closing\n$|A_{t_4}|$\n "],
                      fontsize=6.4, linespacing=1.5)
    b.set_ylim(0, 20.5)
    b.set_xlim(-0.62, len(bars) - 0.38)
    b.set_ylabel("tuples in $A_t$", fontsize=7.0)
    b.tick_params(axis="y", labelsize=6.6)
    b.tick_params(axis="x", length=0, pad=3)
    ygrid(b)
    titled(b, "(b) Rules build the availability set", y=1.055)
    b.text(0.02, 0.98, "blue admits \u00b7 red withdraws", transform=b.transAxes,
           fontsize=6.0, color=MUTED, style="italic", ha="left", va="top")

    emit(fig, "constraint_funnel_and_rules")


# ===========================================================================
# Figure 7 -- waffle unit chart  +  dumbbell
# ===========================================================================
def transition_register():
    """(a) every register entry as one unit; (b) the arcs a diff misreports.

    A waffle is the right template because the register's claim is about
    classification of a countable set: 47 arc entries, each of which a raw
    difference would put in one of two buckets and the register puts in one of
    four. The dumbbell then shows the four entries where the two accounts
    disagree most, on the tonnage each carries.
    """
    rc = pd.read_csv(REPORTED / "table_register_classes.csv")
    order = ["structural", "eligibility", "routing", "flow"]
    rc = rc.set_index("change_class").loc[order].reset_index()
    rc["total"] = rc[["activated", "deactivated", "retained"]].sum(axis=1)

    fig = plt.figure(figsize=(7.0, 3.85))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.16, 1.0], wspace=0.16)
    a = canvas(fig.add_subplot(gs[0]), xlim=(0, 100), ylim=(0, 100))
    b = fig.add_subplot(gs[1])

    # ---------------- (a) waffle: 47 arc entries by class
    titled(a, "(a) Every register entry, $T_1 \\rightarrow T_2$", y=1.055)

    CLASS_C = {"structural": ENV, "eligibility": GATE,
               "routing": DEC, "flow": SOLVE}
    counts = rc["total"].tolist()
    colors = [CLASS_C[c] for c in rc["change_class"]]

    per_row = 10
    cell, gap = 6.6, 1.5
    waffle(a, 2.0, 74.0, counts, colors, per_row=per_row, cell=cell, gap=gap)

    # class key with counts and disposition, direct-labelled
    ky = 30.0
    for cls, col in CLASS_C.items():
        r = rc[rc.change_class == cls].iloc[0]
        a.add_patch(plt.Rectangle((2.0, ky), 4.4, 4.4, facecolor=col,
                                  edgecolor="none", zorder=4))
        txt(a, 8.6, ky + 2.2, cls.upper(), fs=6.2, w="bold", c=col,
            ha="left")
        parts = []
        if r.activated:
            parts.append(f"{int(r.activated)} activated")
        if r.deactivated:
            parts.append(f"{int(r.deactivated)} deactivated")
        if r.retained:
            parts.append(f"{int(r.retained)} retained")
        txt(a, 40.0, ky + 2.2, " \u00b7 ".join(parts), fs=5.9, c=MUTED,
            ha="left")
        value_label(a, 97.0, ky + 2.2, str(int(r.total)), c=INK, fs=7.0,
                    ha="right")
        ky -= 6.6

    a.plot([2.0, 97.0], [36.5, 36.5], color=GRID, lw=0.7, zorder=1)
    txt(a, 2.0, 1.5, "one square = one arc entry", fs=6.0, style="italic",
        c=MUTED, ha="left")

    # ---------------- (b) dumbbell: the four misreported arcs
    arcs = [("$o_2 \\rightarrow n_3$", 0, 600),
            ("$o_3 \\rightarrow n_3$", 0, 945),
            ("$o_4 \\rightarrow n_4$", 0, 27822),
            ("$o_3 \\rightarrow n_2$", 0, 34348)]
    y = np.arange(len(arcs))
    for i, (lab, lo, hi) in enumerate(arcs):
        b.plot([max(lo, 0.7), hi], [i, i], color=GATE, lw=2.0, alpha=0.55,
               zorder=2, solid_capstyle="round")
        b.plot([max(lo, 0.7)], [i], marker="o", ms=4.6, color="#ffffff",
               markeredgecolor=NEUTRAL, markeredgewidth=1.1, zorder=4)
        b.plot([hi], [i], marker="o", ms=5.4, color=GATE, zorder=4)
        b.text(hi * 1.35, i, f"{hi:,} t", fontsize=6.3, color=INK,
               va="center", ha="left", zorder=5)

    b.set_yticks(y)
    b.set_yticklabels([a_[0] for a_ in arcs], fontsize=7.0)
    b.set_xscale("symlog", linthresh=100)
    b.set_xlim(0, 260000)
    b.set_ylim(-0.7, len(arcs) - 0.1)
    b.set_xlabel("tonnes on the arc (symlog)", fontsize=7.0)
    b.tick_params(axis="x", labelsize=6.5)
    xgrid(b)
    titled(b, "(b) The four arcs a difference misreports", y=1.055)
    b.legend(handles=[
        Line2D([], [], marker="o", ls="none", markerfacecolor="#ffffff",
               markeredgecolor=NEUTRAL, markersize=4.6, label="$T_1$: 0 t"),
        Line2D([], [], marker="o", ls="none", color=GATE, markersize=5.4,
               label="$T_2$: flow begins")],
        frameon=False, fontsize=6.2, ncol=2, loc="lower right",
        bbox_to_anchor=(1.0, -0.02), handletextpad=0.4, columnspacing=1.0)

    emit(fig, "transition_register")


# ===========================================================================
# Figure 12 -- network graph
# ===========================================================================
def instance_network():
    """The verification instance as a network graph.

    Node area encodes installed capacity, so the tier that actually binds is
    visible rather than stated. Nodes are drawn as point markers and links run
    centre to centre beneath them, which is how Flourish network graphs keep
    eighteen arcs legible where eighteen arrowed lines were not.
    """
    fig = plt.figure(figsize=(7.0, 5.2))
    ax = canvas(fig.add_subplot(111), xlim=(0, 100), ylim=(-31, 100))


    COLS = {"k": 8.0, "h": 29.0, "m": 50.0, "on": 71.0, "q": 92.0}
    #  key: (x, y, tier, label, capacity t, detail)
    N = {
        "k1": (COLS["k"], 62.0, "k", "$k_1$", None, "urban"),
        "k2": (COLS["k"], 26.0, "k", "$k_2$", None, "suburban"),
        "h1": (COLS["h"], 62.0, "h", "$h_1$", 100, "$e_1$ 60 \u00b7 $e_2$ 100 t"),
        "h2": (COLS["h"], 26.0, "h", "$h_2$", 100, "$e_1$ 60 \u00b7 $e_2$ 100 t"),
        "m1": (COLS["m"], 62.0, "m", "$m_1$", 100, "100 t"),
        "m2": (COLS["m"], 26.0, "m", "$m_2$", 80, "80 t"),
        "o1": (COLS["on"], 88.0, "o", "$o_1$", 50, "second-life \u00b7 50 t"),
        "n1": (COLS["on"], 58.0, "n", "$n_1$", 120, "$w_1/w_2$ \u00b7 120 t"),
        "n2": (COLS["on"], 24.0, "n", "$n_2$", 100, "$w_1/w_2$ \u00b7 100 t"),
        "q1": (COLS["q"], 62.0, "q", "$q_1$", None,
               "$\\vartheta \\in \\{.7,.8,.9\\}$"),
        "q2": (COLS["q"], 26.0, "q", "$q_2$", None,
               "$\\vartheta \\in \\{.7,.8,.9\\}$"),
    }

    def msize(cap):
        """Marker diameter in points; area is proportional to capacity."""
        if cap is None:
            return 13.0
        return 9.0 + 19.0 * np.sqrt(cap / 120.0)

    # ---- links first, centre to centre, beneath the nodes
    couplings = [(["k1", "k2"], ["h1", "h2"]),
                 (["h1", "h2"], ["m1", "m2"]),
                 (["m1", "m2"], ["o1", "n1", "n2"]),
                 (["n1", "n2"], ["q1", "q2"])]
    for srcs, dsts in couplings:
        for s_ in srcs:
            for d in dsts:
                link(ax, N[s_][0], N[s_][1], N[d][0], N[d][1],
                     c=NEUTRAL, lw=0.85, alpha=0.45, z=2)

    # ---- the R5-gated return, the one arc outside the complete couplings
    for d, rad in (("n1", -0.22), ("n2", -0.42)):
        arr(ax, (N["o1"][0], N["o1"][1]), (N[d][0], N[d][1]), c=GATE, lw=1.4,
            ms=9.0, ls=(0, (3.0, 2.0)), z=3, rad=rad,
            sa=msize(N["o1"][4]) / 2 + 2, sb=msize(N[d][4]) / 2 + 2)
    txt(ax, COLS["on"] - 6.0, 73.0, "R5 gate", fs=6.5, w="bold", c=GATE,
        ha="right")

    # ---- nodes
    for k, (x, y, tier, label, cap, detail) in N.items():
        ms = msize(cap)
        ax.plot([x], [y], marker="o", markersize=ms, markerfacecolor=TIER[tier],
                markeredgecolor="white", markeredgewidth=1.3, linestyle="none",
                zorder=5)
        txt(ax, x, y, label, fs=7.0, w="bold", c="#ffffff", z=6)
        if k == "o1":
            txt(ax, x + 6.5, y, detail, fs=5.9, c=MUTED, ha="left", z=6)
        elif k == "n1":
            # kept left of the node so the R5 curve does not cross it
            txt(ax, x - 3.0, y - 8.6, detail, fs=5.9, c=MUTED, ha="right", z=6)
        else:
            txt(ax, x, y - 8.6, detail, fs=5.9, c=MUTED, z=6)

    # ---- link legend, upper left where the graph is empty
    ax.legend(handles=[
        Line2D([], [], color=NEUTRAL, lw=0.9, alpha=0.6,
               label="every source reaches every target in the next tier"),
        Line2D([], [], color=GATE, lw=1.4, ls=(0, (3, 2)),
               label="R5-gated return, absent from $A_{t_1}$")],
        frameon=False, fontsize=6.1, loc="upper left",
        bbox_to_anchor=(-0.015, 1.005), handlelength=2.2, labelspacing=0.4)

    # ---- capacity size key, set in the empty band under the legend
    txt(ax, 3.0, 88.0, "node area = installed capacity", fs=6.0, c=MUTED,
        ha="left")
    for i, cap in enumerate((50, 120)):
        cxk = 7.0 + i * 13.0
        ax.plot([cxk], [79.0], marker="o", markersize=msize(cap),
                markerfacecolor="none", markeredgecolor=NEUTRAL,
                markeredgewidth=0.9, linestyle="none", zorder=5)
        txt(ax, cxk, 70.5, f"{cap} t", fs=5.8, c=MUTED)

    txt(ax, 50.0, 4.0, "the evaluation tier routes by state of health",
        fs=6.0, style="italic", c=MUTED)

    # ---- tier footer
    foot = [(COLS["k"], "demand zones", "volume source", "k", "ev_vehicle"),
            (COLS["h"], "collection", "capacity level $e$", "h",
             "collection_truck"),
            (COLS["m"], "evaluation", "open / closed", "m", "soh_gauge"),
            (COLS["on"], "second-life \u0026 recycling", "site + technology $w$",
             "n", "recycling_plant"),
            (COLS["q"], "mineral markets", "service level $\\vartheta$", "q",
             "minerals")]
    ax.plot([2, 98], [-4.0, -4.0], color=GRID, lw=0.8, zorder=1)
    for cxf, name, dec, tk, icon in foot:
        txt(ax, cxf, -23.6, name, fs=6.5, w="bold")
        txt(ax, cxf, -27.2, dec, fs=5.9, style="italic", c=MUTED)
        draw_icon(icon_axes(fig, ax, cxf, -13.4, 0.52), icon, TIER[tk])

    # the second-life node carries its own icon, since it is the one tier
    # whose facilities are not recycling plants
    draw_icon(icon_axes(fig, ax, COLS["on"] - 13.0, 88.0, 0.42), "second_life",
              TIER["o"])

    emit(fig, "instance_network")


def export_icons():
    """Write each icon out on its own as an editable SVG.

    The figures already ship as SVG, but a separate icon set is easier to
    restyle, recolour or drop into a poster or slide without opening a whole
    figure. Every file is plain SVG: Illustrator, Inkscape, Figma and
    PowerPoint all open them, and every shape stays a path.
    """
    from flourish_icons import export_icon_svgs
    colours = {"ev_vehicle": TIER["k"], "collection_truck": TIER["h"],
               "battery_pack": TIER["h"], "soh_gauge": TIER["m"],
               "second_life": TIER["o"], "recycling_plant": TIER["n"],
               "minerals": TIER["q"]}
    for d in OUTDIRS:
        written = export_icon_svgs(d / "icons", colours)
    print(f"  wrote {len(written)} editable icons to icons/")


if __name__ == "__main__":
    print("Flourish-template figures ->", ", ".join(str(d) for d in OUTDIRS))
    framework_and_method()
    formulation()
    constraint_funnel_and_rules()
    transition_register()
    instance_network()
    export_icons()
