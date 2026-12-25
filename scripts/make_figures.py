#!/usr/bin/env python3
"""Generate all eight manuscript figures as vector PDF (plus PNG previews).

    python scripts/make_figures.py

Data figures (5-8) are drawn from data/reported/*.csv, which hold the tables
exactly as they appear in the manuscript, so figure and table can never
disagree. scripts/verify.py separately compares those reported values against
the independently recomputed results in results/.

Schematic figures (1-4) are drawn programmatically so the whole paper builds
from source with no binary assets.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fig_lifecycle  # noqa: E402
import fig_extra  # noqa: E402
import icons  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REPORTED = ROOT / "data" / "reported"
RESULTS = ROOT / "results"
FIGS = ROOT / "figures"

# ---- house style -----------------------------------------------------------
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["TeX Gyre Termes", "Nimbus Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "font.size": 8.5,
    "axes.titlesize": 9,
    "axes.labelsize": 8.5,
    "legend.fontsize": 7.5,
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linewidth": 0.5,
    "figure.dpi": 150,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02,
    "pdf.fonttype": 42,
    # keep SVG text as real text, so the figures stay editable in
    # Figma / Illustrator / Inkscape rather than arriving as outlined paths
    "svg.fonttype": "none",
})

ENV = "#dbe7f3"      # environment-determined / deterministic
DEC = "#e6dff0"      # decision
SOLVE = "#d8ecdc"    # embedded programme
ACC = "#f5e6cc"      # accent / evaluation
GREY = "#4a4a4a"
C_ORACLE, C_REF, C_GREEDY = "#6b6b6b", "#2f6fb5", "#d98032"


def save(fig, name: str) -> None:
    """Write the figure as a 600 dpi PNG."""
    for sub in ("png",):
        (FIGS / sub).mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGS / "png" / f"{name}.png", dpi=600)
    plt.close(fig)
    print(f"  wrote png/{name}.png")


def box(ax, x, y, w, h, text, fc, fs=8, weight="normal", ec=GREY, z=2):
    # pad is deliberately small: FancyBboxPatch grows the drawn box by `pad`
    # on every side, so a large pad silently eats the gap between stacked
    # boxes and leaves the connector between them as an unreadable stub.
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.004,rounding_size=0.018",
                                fc=fc, ec=ec, lw=0.8, zorder=z))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, weight=weight, linespacing=1.35, zorder=z + 1)


def arrow(ax, p, q, style="-|>", lw=1.1, ls="-", color=GREY, rad=0.0,
          scale=13):
    """Connector. `scale` sets the head size; tuned so a connector spanning a
    ~0.04 axes-unit gap is still legible at print size."""
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=scale,
                                 lw=lw, ls=ls, color=color,
                                 connectionstyle=f"arc3,rad={rad}",
                                 shrinkA=0, shrinkB=0))


def blank(figsize):
    fig, ax = plt.subplots(figsize=figsize)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off"); ax.grid(False)
    return fig, ax


# ===========================================================================
# Figure 1 -- method overview
# ===========================================================================
def fig1():
    """Method overview. Boxes are sized to their longest line, vertical gaps are
    uniform, and the band captions sit clear of the band borders."""
    fig, ax = blank((6.9, 4.9))
    ax.set_ylim(-.075, 1.0)

    ax.add_patch(mpatches.Rectangle((0.015, .530), .905, .455, fc="#f7f9fc",
                                    ec="#c3cfdd", lw=.7, ls=(0, (4, 3))))
    ax.add_patch(mpatches.Rectangle((0.015, .028), .905, .452, fc="#faf7fc",
                                    ec="#cfc3dd", lw=.7, ls=(0, (4, 3))))
    ax.text(.033, .962, "ENVIRONMENT — deterministic, auditable",
            fontsize=7.0, color="#5a6b80", weight="bold", va="center")
    ax.text(.033, .458, "DECISION — structure, then flow",
            fontsize=7.0, color="#6b5a80", weight="bold", va="center")

    X, W = .105, .800
    rows = [
        (.862, .066, "Forecast $\\hat{\\mathcal{B}}_t$  ·  licensing calendar "
                     "$L_w$  ·  tabulated attributes", ENV, 7.8),
        (.726, .092, "Rules R1–R6 determine $\\Delta_t^{\\mathrm{activate}}$, "
                     "$\\Delta_t^{\\mathrm{deactivate}}$\n"
                     "$\\Rightarrow$ AVAILABILITY", ENV, 7.8),
        (.572, .110, "Active-set state $\\mathcal{S}_t$ — active set "
                     "$A_t$\nfacility, capacity, technology and market tuples\n"
                     "$|A_t|$ varies with $t$", ENV, 7.4),
        (.336, .086, "Select configuration $\\mathcal{G}_t \\subseteq A_t$\n"
                     "$\\Rightarrow$ SELECTION", DEC, 7.8),
        (.192, .098, "Embedded flow programme solves $Q_t^{*}$\ncapacity, "
                     "conservation and mandate\nfeasible by construction",
         SOLVE, 7.4),
        (.062, .082, "Evaluate five objectives\nBPV/WPV normalise · Chebyshev "
                     "scalarise", ACC, 7.4),
    ]
    AR1 = 6.9 / 4.9                      # axes is 0..1 but not equal-aspect
    GLYPH = [icons.chart, icons.rules, icons.warehouse,
             icons.zone, icons.gear, icons.target]
    for (y, h, txt, fc, fs), g in zip(rows, GLYPH):
        box(ax, X, y, W, h, txt, fc, fs)
        g(ax, X + .050, y + h / 2, .040, "#44515e", ar=AR1)
    for (y0, h0, *_), (y1, h1, *_) in zip(rows, rows[1:]):
        arrow(ax, (.5, y0), (.5, y1 + h1))

    rx = X + W + .050
    ax.plot([X + W, rx], [.103, .103], color=GREY, lw=1.0)
    ax.plot([rx, rx], [.103, .772], color=GREY, lw=1.0)
    arrow(ax, (rx, .772), (X + W + .002, .772), ls=(0, (3, 2)))
    ax.text(rx + .024, .44, "next period $t\\!+\\!1$", rotation=90,
            fontsize=7, va="center", color=GREY)

    for lbl, y in [("C2", .776), ("C1", .630), ("C3", .242), ("C4", .102)]:
        ax.text(.062, y, lbl, fontsize=7.2, color="#b03a2e", weight="bold",
                va="center")
    ax.text(.5, -.048, "C5 — the transition register (Sec. 5) reads membership "
            "directly off the selection", ha="center", va="center",
            fontsize=6.8, style="italic", color="#6b5a80")
    save(fig, "fig1_methodology")


# ===========================================================================
# Figure 3 -- formulation, one period
# ===========================================================================
def fig3():
    fig, ax = blank((6.9, 4.3))
    ax.set_xlim(-.01, 1.01)
    box(ax, .10, .875, .82, .075,
        "Forecast $\\hat{\\mathcal{B}}_t$ and fuzzy parameter draw $\\theta_t$",
        ENV, 8)
    box(ax, .10, .735, .82, .095,
        "Rules R1–R6  $\\Rightarrow$  active set $A_t$  (availability)\n"
        "$|A_t|$ = 12, 15, 17, 11 on the worked instance", ENV, 7.6)

    AR3 = 6.9 / 4.3
    tiers = [("Collection\n(BCC)", .105, icons.truck),
             ("Evaluation\n(BEC)", .312, icons.gauge),
             ("Recycling\n(BRP)", .519, icons.recycle),
             ("Market\n(service level)", .726, icons.minerals)]
    for name, x, g in tiers:
        box(ax, x, .505, .194, .125, name, DEC, 7.4, "bold")
        g(ax, x + .097, .657, .030, "#5b4a80", ar=AR3)
    tiers = [(n, x) for n, x, _ in tiers]
    ax.text(.5, .706, "Structural decision: one categorical level per site",
            ha="center", va="center", fontsize=8, color="#6b5a80",
            bbox=dict(fc="white", ec="none", pad=1.5))

    box(ax, .10, .335, .82, .105,
        "Embedded flow programme, Eq. (8)  $\\rightarrow$  $Q_t^{*}$\n"
        "feasible for every configuration via import and $\\mathrm{ULC}$",
        SOLVE, 8)
    box(ax, .10, .195, .82, .085,
        "Five objectives · BPV/WPV normalisation, Eq. (9)", ACC, 8)
    box(ax, .10, .065, .82, .085,
        "Augmented Chebyshev scalarisation, Eq. (10)  $\\rightarrow$  "
        "$R_t(\\lambda)$", ACC, 8)

    arrow(ax, (.5, .875), (.5, .832))
    arrow(ax, (.5, .735), (.5, .632))
    for _, x in tiers:
        arrow(ax, (x + .097, .505), (x + .097, .442))
    arrow(ax, (.5, .335), (.5, .282))
    arrow(ax, (.5, .195), (.5, .152))
    # preference vector: conditions both the structural decision and the reward
    box(ax, .008, .530, .056, .075, "$\\lambda$", "#fff4d6", 8.5, "bold")
    arrow(ax, (.064, .5675), (.103, .5675), color="#b8860b")
    ax.plot([.036, .036], [.530, .1075], color="#b8860b", lw=.9, ls=(0, (3, 2)))
    arrow(ax, (.036, .1075), (.098, .1075), color="#b8860b")
    # state transition to the next period
    arrow(ax, (.920, .1075), (.962, .1075))
    ax.plot([.962, .962], [.1075, .7825], color=GREY, lw=.9)
    arrow(ax, (.962, .7825), (.922, .7825), ls=(0, (3, 2)))
    ax.text(.985, .445, "next period $t\\!+\\!1$", rotation=90, fontsize=7,
            va="center", color=GREY)
    save(fig, "formulation")


# ===========================================================================
# Figure 3 -- constraint funnel and rule order
# ===========================================================================
def fig4():
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 4.0))
    for ax in axes:
        ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off"); ax.grid(False)
    a, b = axes

    AR4 = (6.9 / 2) / 4.0
    a.set_title("(a) Four-tier constraint funnel", loc="left", weight="bold")
    icons.funnel(a, .915, .972, .070, "#7a8794", ar=AR4)
    box(a, .04, .845, .92, .085, "DEVB-RSC constraint set", "#eeeeee", 8)
    rows = [("Tier 1 — categorical structure\nat-most-one capacity/technology",
             "#dbe7f3", "infeasible by\nconstruction"),
            ("Tier 2 — active-set exclusion\ntuple absent from $A_t$",
             "#f7edd6", "action does\nnot exist"),
            ("Tier 3 — absorbed by the programme\ncapacity, conservation, mandate",
             "#d8ecdc", "penalised by cost,\nnever infeasible"),
            ("Tier 4 — evaluated post hoc\nnode criticality on realised flow",
             "#f6dcdc", "no big-$M$;\nnot excludable")]
    y = .655
    for txt, col, note in rows:
        box(a, .04, y, .62, .13, txt, col, 7.4)
        a.text(.70, y + .065, note, fontsize=6.8, style="italic", color="#666",
               va="center", linespacing=1.3)
        y -= .175
    for yy in [.845, .655, .480, .305]:
        arrow(a, (.35, yy), (.35, yy - .045))
    a.annotate("", xy=(.015, .13), xytext=(.015, .78),
               arrowprops=dict(arrowstyle="-|>", lw=1.0, color="#b03a2e"))
    a.text(.005, .45, "guarantee weakens", rotation=90, fontsize=6.8,
           color="#b03a2e", va="center", ha="right")

    b.set_title("(b) Rule order at the start of period $t$", loc="left",
                weight="bold")
    icons.rules(b, .915, .972, .058, "#7a8794", ar=AR4)
    box(b, .05, .868, .90, .072,
        "Forecast $\\hat{\\mathcal{B}}_t$, licensing calendar $L_w$", "#eeeeee", 7.4)
    seq = [("R1  collection-site relevance\ngreedy on $C^{fac}/\\mathrm{Cap}$", ENV),
           ("R2  all capacity tiers of a\nrelevant site become available", ENV),
           ("R4  evaluation relevance vs\ncollected volume", ENV),
           ("R5  second-life viability\n+ legal eligibility", SOLVE),
           ("R6  recycling relevance +\nlicensed technologies", SOLVE),
           ("R3  hysteresis deactivation\n(tonnes vs tonnes, $\\tau_{hold}$)", ACC)]
    y = .742
    for txt, col in seq:
        box(b, .05, y, .088, txt if False else txt, col, 7.2) if False else None
        box(b, .05, y, .90, .088, txt, col, 7.2)
        y -= .123
    # connectors span the whole 0.035 gap, not a 0.020 stub
    for yy in [.868, .742, .619, .496, .373, .250, .127]:
        arrow(b, (.5, yy), (.5, yy - .035))
    box(b, .05, .010, .90, .072,
        "$A_t=(A_{t-1}\\cup\\Delta_t^{act})\\setminus\\Delta_t^{deact}$"
        "  $\\Rightarrow$  select", "#eeeeee", 7.4)
    fig.tight_layout()
    save(fig, "fig5_constraint_funnel_and_rules")


# ===========================================================================
# Figure 4 -- transition register
# ===========================================================================
def fig5():
    df = pd.read_csv(REPORTED / "table_register_classes.csv")
    fig = plt.figure(figsize=(6.9, 3.5))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.05, 1.0], wspace=0.30)
    ax1, ax2 = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])

    order = ["structural", "eligibility", "routing", "flow"]
    df = df.set_index("change_class").loc[order].reset_index()
    y = np.arange(len(df))[::-1]
    cols = {"activated": "#2f6fb5", "deactivated": "#d98032", "retained": "#7fa87f"}
    left = np.zeros(len(df))
    for k, c in cols.items():
        ax1.barh(y, df[k], left=left, color=c, height=.6,
                 label=k.capitalize(), edgecolor="white", lw=.6)
        for yi, (v, l) in enumerate(zip(df[k], left)):
            if v > 0:
                ax1.text(l + v / 2, y[yi], int(v), ha="center", va="center",
                         fontsize=7.5, color="white", weight="bold")
        left = left + df[k].to_numpy()
    ax1.set_yticks(y)
    ax1.set_yticklabels([s.upper() for s in df.change_class], fontsize=7.5)
    ax1.set_xlabel("register entries", labelpad=2)
    ax1.set_xlim(0, 31)
    ax1.set_title("(a) Transition classes, $T_1 \\rightarrow T_2$",
                  loc="left", weight="bold")
    ax1.legend(loc="upper center", bbox_to_anchor=(.62, -.14), frameon=False,
               ncol=3, columnspacing=1.2, handlelength=1.3)
    ax1.grid(axis="y", visible=False)

    ax2.set_title("(b) What a raw arc difference reports", loc="left",
                  weight="bold")
    icons.ledger(ax2, .045, .982, .052, "#7a8794", ar=(6.9 * .47) / 3.5)
    ax2.set_xlim(0, 1); ax2.set_ylim(0, 1); ax2.axis("off"); ax2.grid(False)
    box(ax2, .015, .805, .970, .140,
        "Raw solution difference\n11 activations   ·   7 deactivations",
        "#eeeeee", 7.8)
    # The four classes are a partition of the difference, so a single leader
    # into the block is correct; two arrows reaching only the upper row
    # implied the lower two were unconnected.
    ax2.add_patch(FancyBboxPatch((.005, .318), .990, .430,
                                 boxstyle="round,pad=0.006,rounding_size=0.016",
                                 fc="none", ec="#c3cbd4", lw=.9,
                                 ls=(0, (3, 2)), zorder=0))
    arrow(ax2, (.5, .800), (.5, .756), scale=11, lw=1.2)
    ax2.text(.53, .778, "partitions into", fontsize=6.2, style="italic",
             color="#7b8794", va="center")
    box(ax2, .015, .555, .455, .175,
        "STRUCTURAL   5\na facility opened\nunder R1 / R4 / R6", "#dbe7f3", 6.2)
    box(ax2, .530, .555, .455, .175,
        "ELIGIBILITY   4\nR5 period elapsed\n$\\bf{no\\ facility\\ opened}$",
        "#f7edd6", 6.2)
    box(ax2, .015, .335, .455, .175,
        "ROUTING   2\nendpoints active;\nflow reallocated",
        "#f6dcdc", 6.2)
    box(ax2, .530, .335, .455, .175,
        "FLOW   29 retained\n4 identical tonnage\n(binding Li demand)",
        "#d8ecdc", 6.2)
    ax2.text(.5, .235, "$o_2\\!\\to\\!n_3$, $o_3\\!\\to\\!n_2$, "
             "$o_3\\!\\to\\!n_3$, $o_4\\!\\to\\!n_4$", ha="center", fontsize=7.0)
    ax2.text(.5, .155, "600 · 34,348 · 945 · 27,822 t reclassified",
             ha="center", fontsize=7.0, style="italic", color="#8a6d1f")
    ax2.text(.5, .045, "Totals agree with the diff; the classification does not.",
             ha="center", fontsize=7.0, color="#b03a2e")
    save(fig, "fig6_transition_register")


# ===========================================================================
# Figure 5 -- instance network
# ===========================================================================
def fig6():
    """Instance network, drawn as a staged process with chevron flow bands.

    Style note. Drawing all eighteen arcs individually -- as diagonals, as
    curves, or as per-edge orthogonal routes -- fails the same way in each
    case: eighteen thin lines through four narrow gutters cannot be made
    legible, and near-parallel lines merge visually into one. The figure is
    therefore drawn in the style used for staged processes rather than for
    general graphs. Each adjacent tier pair in this
    instance is COMPLETELY connected, so a single chevron band between two
    columns states the topology exactly -- everything on the left flows to
    everything on the right -- and there are no thin connectors left to
    collide. The only arc that is not part of a complete band, the R5-gated
    return from second life to recycling, is drawn explicitly and dashed, so
    the exception is now the one thing that stands out.
    """
    fig, ax = blank((7.4, 4.2))
    ax.set_ylim(-.26, 1.03)

    # Columns are sized so that all four gutters are 0.075 wide, which is what
    # a chevron needs to read as a band rather than a sliver.
    COL = {"k": (.010, .130), "h": (.215, .165), "m": (.455, .105),
           "o": (.635, .150), "n": (.635, .150), "q": (.860, .130)}
    N = {
        "k1": ("k", .600, .105, "$k_1$ urban"),
        "k2": ("k", .150, .105, "$k_2$ suburban"),
        "h1": ("h", .570, .140, "$h_1$\n$e_1$: 60 t    $e_2$: 100 t"),
        "h2": ("h", .120, .140, "$h_2$\n$e_1$: 60 t    $e_2$: 100 t"),
        "m1": ("m", .570, .140, "$m_1$\n100 t"),
        "m2": ("m", .120, .140, "$m_2$\n80 t"),
        "o1": ("o", .845, .120, "$o_1$  second-life\n50 t"),
        "n1": ("n", .490, .140, "$n_1$   $w_1/w_2$\n120 t"),
        "n2": ("n", .045, .140, "$n_2$   $w_1/w_2$\n100 t"),
        "q1": ("q", .560, .150, "$q_1$\n$\\vartheta\\in\\{.7,.8,.9\\}$"),
        "q2": ("q", .075, .150, "$q_2$\n$\\vartheta\\in\\{.7,.8,.9\\}$"),
    }
    FC = {"k": "#eeeeee", "h": ENV, "m": ENV, "o": ACC, "n": SOLVE, "q": "#fdf0d5"}

    def band(src, dst, lo=.070, hi=.700, fc="#dde5ec", ec="#b7c4d0"):
        """A right-pointing chevron filling the gutter between two columns."""
        xa = COL[src][0] + COL[src][1] + .008
        xb = COL[dst][0] - .008
        tip, neck = xb, xb - (xb - xa) * .42
        y0, y1 = lo, hi
        ym, inset = (y0 + y1) / 2, (y1 - y0) * .17
        ax.add_patch(mpatches.Polygon(
            [(xa, y0 + inset), (neck, y0 + inset), (neck, y0),
             (tip, ym), (neck, y1), (neck, y1 - inset), (xa, y1 - inset)],
            closed=True, fc=fc, ec=ec, lw=.9, zorder=1))

    band("k", "h")
    band("h", "m")
    band("m", "o", lo=.045, hi=.965, fc="#dcebe0", ec="#a8c4ae")
    band("n", "q")
    # the one thing the bands do not say, set in the empty middle of the
    # second-life and recycling column
    ax.text(.710, .330, "the evaluation tier routes\nby state of health",
            ha="center", va="center", fontsize=6.3, style="italic",
            color="#7b8794", linespacing=1.4)

    # the one arc that is not part of a complete band
    ox, ow = COL["o"]; oy = N["o1"][1]
    nx, nw = COL["n"]; ny, nh = N["n1"][1], N["n1"][2]
    arrow(ax, (ox + ow * .34, oy), (nx + nw * .34, ny + nh + .010),
          lw=1.4, color="#b8860b", ls=(0, (3, 2)), scale=13)
    ax.text(ox + ow * .40, (oy + ny + nh) / 2, "  R5 gate", fontsize=7.2,
            color="#b8860b", va="center", ha="left")

    for k, (col, y, h, lbl) in N.items():
        x, w = COL[col]
        box(ax, x, y, w, h, lbl, FC[col], 6.7, z=4)

    AR6 = 7.4 / 4.2
    for col, lbl, g, gc in [("k", "demand zones", icons.zone, "#7a8794"),
                            ("h", "collection", icons.truck, "#4a6f9c"),
                            ("m", "evaluation", icons.gauge, "#4a6f9c"),
                            ("n", "second-life\nand recycling", icons.recycle,
                             "#4a8c5f"),
                            ("q", "mineral markets", icons.minerals, "#b8860b")]:
        x, w = COL[col]
        g(ax, x + w / 2, -.075, .030, gc, ar=AR6)
        ax.text(x + w / 2, -.135, lbl, ha="center", va="top", fontsize=7.2,
                style="italic", color="#5a6b80", linespacing=1.3)

    ax.add_patch(mpatches.Rectangle((.012, .995), .030, .018, fc="#dde5ec",
                                    ec="#b7c4d0", lw=.8))
    ax.text(.050, 1.004, "material flows from every source to every target in "
            "the next tier", fontsize=6.8, va="center", color="#5a6b80")
    ax.plot([.620, .662], [1.004, 1.004], color="#b8860b", lw=1.3,
            ls=(0, (3, 2)))
    ax.text(.670, 1.004, "R5-gated return (absent from $A_{t_1}$)",
            fontsize=6.8, va="center", color="#5a6b80")
    save(fig, "fig7_instance_network")


# ===========================================================================
# Figure 7 -- period comparison
# ===========================================================================
def fig7():
    # Sourced from results/ rather than from a transcription of the
    # manuscript's table, so the figure cannot drift from the computation.
    df = pd.read_csv(RESULTS / "selectors.csv")
    # Revision 1 (Reviewer 4): panel (c), which carries the result, is widened
    fig, axes = plt.subplots(1, 3, figsize=(6.9, 2.7),
                             gridspec_kw={"width_ratios": [1, 1, 1.55]})
    sels = [("oracle", "Unrestricted oracle", C_ORACLE),
            ("reference", "Objective-optimal reference", C_REF),
            ("greedy", "Greedy rule", C_GREEDY)]
    w, xs = 0.26, np.arange(4)
    panels = [("cost", "(a) Period cost", "\\$ thousands", 1e-3),
              ("ghg", "(b) Period emissions", "t CO$_2$e", 1e-3),
              ("mu_bar", "(c) Multi-objective attainment", "mean attainment $\\bar{\\mu}$", 1)]
    for ax, (col, title, ylab, scale) in zip(axes, panels):
        for i, (s, lbl, c) in enumerate(sels):
            v = df[df.selector == s].sort_values("period")[col] * scale
            ax.bar(xs + (i - 1) * w, v, w, label=lbl, color=c,
                   edgecolor="white", lw=.5)
        ax.set_xticks(xs); ax.set_xticklabels([f"$t_{i+1}$" for i in range(4)])
        ax.set_title(title, loc="left", weight="bold", fontsize=8.5)
        ax.set_ylabel(ylab)
        ax.grid(axis="x", visible=False)
    axes[2].set_ylim(0, 1.0)
    axes[2].legend(loc="upper left", frameon=False, fontsize=6.6)
    fig.tight_layout()
    save(fig, "period_comparison")


# ===========================================================================
# Figure 7 -- scalarisation
# ===========================================================================
def fig8():
    """Both panels are generated from results/, so neither is transcribed from
    the manuscript's tables. Panel (b) shows coverage against the exact
    supported / non-supported partition."""
    tab = pd.read_csv(RESULTS / "scalarisation.csv")
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.9, 3.1))

    mu_path = RESULTS / "scalarisation_mu.npy"
    det_path = RESULTS / "scalarisation_detail.json"
    if mu_path.exists() and det_path.exists():
        import json
        Mu = np.load(mu_path)
        det = json.load(open(det_path))
        pf = np.array(det["pareto_idx"], dtype=int)
        lin = np.array(sorted(set(det["reached_linear"])), dtype=int)
        che = np.array(sorted(set(det["reached_cheb"])), dtype=int)
        grid = np.array(sorted(set(det["reached_grid"])), dtype=int)
        cost, ghg = Mu[:, 0], Mu[:, 1]

        a.scatter(cost, ghg, s=7, c="#d3d9df", edgecolors="none",
                  label=f"configurations ({len(Mu)}; markers coincide\n"
                        "where only the service commitment differs)", zorder=1)
        a.scatter(cost[pf], ghg[pf], s=40, facecolors="none",
                  edgecolors="#b03a2e", lw=.9,
                  label=f"Pareto-optimal ({len(pf)})", zorder=3)
        a.scatter(cost[che], ghg[che], s=26, marker="^", c="#2e7d32",
                  label=f"reached by Chebyshev ({len(che)})", zorder=4)
        a.scatter(cost[lin], ghg[lin], s=14, marker="o", c="#2f6fb5",
                  label=f"reached by dense linear ({len(lin)})", zorder=5)
        a.scatter(cost[grid], ghg[grid], s=58, marker="s", facecolors="none",
                  edgecolors="#1a3f66", lw=1.0,
                  label=f"reached by 15 weightings ({len(grid)})", zorder=6)
        nsup = np.array(det.get("nonsupported_idx", []), dtype=int)
        if len(nsup):
            a.scatter(cost[nsup], ghg[nsup], s=95, marker="D",
                      facecolors="none", edgecolors="#7d3c98", lw=1.1,
                      label=f"non-supported ({len(nsup)})", zorder=2)
        a.set_title("(a) Reachability at $t_3$: "
                    f"{det.get('n_supported', 0)} of {len(pf)} efficient "
                    "solutions\nare supported; a dense linear sweep reaches "
                    f"{len(lin)}",
                    loc="left", weight="bold", fontsize=7.4)
    else:
        a.text(.5, .5, "run scripts/run_all.py first", transform=a.transAxes,
               ha="center", fontsize=8, color="#888")

    a.set_xlabel("$\\mu_{\\mathrm{cost}}$")
    a.set_ylabel("$\\mu_{\\mathrm{GHG}}$")
    a.legend(loc="center right", frameon=False, fontsize=5.9)

    import json as _json
    det2 = _json.load(open(RESULTS / "scalarisation_detail.json"))
    n_pf = det2["n_pareto"]; n_sup = det2["n_supported"]
    xs = np.arange(len(tab))
    cols = ["#2f6fb5", "#2f6fb5", "#8fa8bf", "#2e7d32", "#d98032"]
    b.bar(xs, tab.pareto_reached, .55, color=cols[:len(tab)], edgecolor="white")
    for i, v in enumerate(tab.pareto_reached):
        b.text(i, v + .4, int(v), ha="center", fontsize=8, weight="bold")
    b.axhline(n_pf, color="#b03a2e", ls=(0, (4, 3)), lw=1)
    b.text(-0.45, n_pf + .5, f"all {n_pf} efficient", fontsize=6.6,
           color="#b03a2e", ha="left")
    b.axhline(n_sup, color="#7d3c98", ls=(0, (1, 2)), lw=1)
    b.text(-0.45, n_sup + .5, f"{n_sup} supported", fontsize=6.6,
           color="#7d3c98", ha="left")
    b.set_xticks(xs)
    b.set_xticklabels(["15-pt\nlinear", "dense\nlinear",
                       "Cheb.\n$z^{ref}$=0", "Cheb.\nutopian",
                       "$\\epsilon$-con-\nstraint"][:len(tab)], fontsize=6.6)
    b.set_ylabel("efficient solutions reached")
    b.set_ylim(0, n_pf + 4)
    b.grid(axis="x", visible=False)
    b.set_title("(b) Coverage against the exact partition", loc="left",
                weight="bold", fontsize=8.5)
    fig.tight_layout()
    save(fig, "scalarisation")


# ===========================================================================
# Figure 8 -- sensitivity
# ===========================================================================
_SYMBOL = {"ULC": "ULC", "PHI_SL": r"$\phi^{\mathrm{SL}}$",
           "R_MARGIN": r"$r_{\mathrm{margin}}$", "O_MIN": r"$o_{\min}$",
           "Upsilon_h": r"$\Upsilon_h$", "Upsilon_m": r"$\Upsilon_m$",
           "Upsilon_n": r"$\Upsilon_n$"}


def _setting_label(s):
    """Write a sensitivity setting with the symbol used in the paper."""
    name, val = [p.strip() for p in s.split("=")]
    v = float(val)
    unit = {"ULC": " $/t", "O_MIN": " t"}.get(name, " t" if "Ups" in name else "")
    unit = unit.replace("$", r"\$")
    return f"{_SYMBOL[name]} = {v:,g}{unit}"


def fig9():
    # Sourced from results/ rather than from a transcription (see fig7).
    df = pd.read_csv(RESULTS / "sensitivity.csv")
    df = df.rename(columns={"nres_total": "crit_pts"})
    base = df.iloc[0]
    d = df.iloc[1:].copy()
    d["dcost"] = (d.horizon_cost - base.horizon_cost) / base.horizon_cost * 100
    d["dcrit"] = d.crit_pts - base.crit_pts
    d["changed"] = (d.A_t_path != base.A_t_path)

    fig, (a, b) = plt.subplots(1, 2, figsize=(6.9, 4.0), sharey=True)
    y = np.arange(len(d))[::-1]
    a.barh(y, d.dcost, .62,
           color=["#b03a2e" if c else "#c9d1d9" for c in d.changed],
           edgecolor="white", lw=.5)
    for yi, (v, c) in enumerate(zip(d.dcost, d.changed)):
        if abs(v) < 1e-9:
            a.text(.04, y[yi], "no change", fontsize=6.4, va="center",
                   color="#888", style="italic")
    a.set_yticks(y); a.set_yticklabels([_setting_label(s) for s in d.setting], fontsize=7.0)
    a.set_xlabel("change in horizon cost (%)")
    a.set_title("(a) Cost sensitivity", loc="left", weight="bold", fontsize=8.5)
    a.axvline(0, color=GREY, lw=.7); a.grid(axis="y", visible=False)

    b.barh(y, d.dcrit, .62,
           color=["#2f6fb5" if v else "#c9d1d9" for v in d.dcrit],
           edgecolor="white", lw=.5)
    for yi, v in enumerate(d.dcrit):
        if v == 0:
            b.text(20, y[yi], "no change", fontsize=6.4, va="center",
                   color="#888", style="italic")
    b.set_xlabel("change in criticality points")
    b.set_title("(b) Criticality sensitivity", loc="left", weight="bold", fontsize=8.5)
    b.axvline(0, color=GREY, lw=.7); b.grid(axis="y", visible=False)
    if d.changed.any():
        a.text(.98, .02, "red: rule-firing pattern changes", transform=a.transAxes,
               ha="right", fontsize=6.6, color="#b03a2e", style="italic")
    fig.tight_layout()
    save(fig, "sensitivity")


if __name__ == "__main__":
    # Six figures (framework_and_method, constraint_funnel_and_rules,
    # transition_register, supply_and_availability, instance_network and
    # korea_network_map) are produced by scripts/redesign_schematics.py and
    # scripts/redesign_data_network_map.py. The generators for their
    # superseded versions are retained below for provenance but are no longer
    # invoked; running them would overwrite the redesigned files.
    print("Generating the nine figures carried over unchanged ...")
    for f in (lambda: fig_lifecycle.draw(save),
              fig3,
              fig7,
              fig8,
              lambda: fig_extra.robustness(save),
              fig9,
              lambda: fig_extra.casestudy(save),
              lambda: fig_extra.policy2040(save),
              lambda: fig_extra.impact(save)):
        f()
    print(f"\n9 figures written to {FIGS}")
    print("Run scripts/redesign_schematics.py and "
          "scripts/redesign_data_network_map.py for the other six.")
