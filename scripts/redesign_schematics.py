#!/usr/bin/env python3
"""Redesigned schematic figures 1-4.

    python scripts/redesign_schematics.py [outdir ...]

Figure 1  framework_and_method   (merges the former Figures 1 and 2)
Figure 2  evb_lifecycle (NOT emitted -- previous artwork retained)
Figure 3  formulation   (NOT emitted -- previous artwork retained)
Figure 4  constraint_funnel_and_rules

Every label is carried over verbatim from the figures these replace; no claim,
symbol or quantity is added or dropped. Each figure uses the layout its own
content requires -- a two-panel argument map, a closed material loop, a linear
pipeline and a funnel-plus-sequence pair -- rather than one shared template.
All output is vector PDF.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from redesign_style import (ARW, DEC, DEC_E, ENV, ENV_E, GATE, GATE_E, INK,
                            MUTED, NEUTRAL, NEUTRAL_E, RULE, SOLVE, SOLVE_E,
                            TIER, WARN, arr, band, canvas, funnel_tier, marker,
                            path, rbox, txt, zone)

OUTDIRS = [Path(a) for a in sys.argv[1:]] or \
          [Path(__file__).resolve().parents[1] / "figures"]


def emit(fig, stem):
    """PDF for the manuscript, PNG preview, and SVG as the editable source.

    The SVG opens directly in Figma, Adobe Illustrator and Inkscape.
    """
    for d in OUTDIRS:
        for sub in ("pdf", "png", "svg"):
            (d / sub).mkdir(parents=True, exist_ok=True)
        fig.savefig(d / "pdf" / f"{stem}.pdf")
        fig.savefig(d / "png" / f"{stem}.png", dpi=600)
        fig.savefig(d / "svg" / f"{stem}.svg")
    plt.close(fig)
    print(f"  wrote pdf/{stem}.pdf, png/{stem}.png and svg/{stem}.svg")


# ===========================================================================
# Figure 1 -- the study, and one planning period within it
# (merges the former Fig. 1 methodology and Fig. 2 research framework)
# ===========================================================================
def framework_and_method():
    fig = plt.figure(figsize=(7.0, 8.15))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.02, 1.0], hspace=0.085)
    a = canvas(fig.add_subplot(gs[0]), ylim=(0, 104))
    b = canvas(fig.add_subplot(gs[1]), ylim=(-9, 102))

    # ---------------- panel (a): problem -> gap -> formulation -> evidence
    txt(a, 0, 102.5, "(a) The study: from the problem to the evidence reported for it",
        fs=8.3, w="bold", ha="left", va="center")

    BH, GAP = 19.4, 6.6
    tops = [97.5 - i * (BH + GAP) for i in range(4)]
    spec = [
        (1, "THE PROBLEM", "Sec. 1", "#d9e2ec", "#5b7fa6",
         ["Multi-period reverse\nlogistics network design",
          "Facilities open, close and\nbecome legally eligible",
          "An operator must explain\nwhy structure changed"],
         "Existing formulations carry every structural option in every period, "
         "constrained to zero when unused", "leaves"),
        (2, "THE GAP", "Sec. 2.2", "#f0dfdc", "#a8695c",
         ["G1  the decision-variable\nset cannot change",
          "G2  where a formalism exists,\nwhat drives it does not",
          "G3  structural change is not\nseparable from flow"],
         "so the only account of what changed is a difference of two solutions",
         "answered by"),
        (3, "THE FORMULATION", "Sec. 3\u20135", "#e2ddef", "#7a6a9c",
         ["Dynamic hypersoft\nstate $A_t$   (G1)",
          "Deterministic rules\nR1\u2013R6   (G2)",
          "Embedded flow\nprogramme, Eq. (8)",
          "Transition register\n$\\Delta\\mu_t(e)$   (G3)"],
         "availability  \u2192  selection  \u2192  flow  \u2192  a register in which every "
         "change carries its rule", "evidenced by"),
        (4, "THE EVIDENCE", "Sec. 6\u20137", "#d9e8e3", "#4f8579",
         ["324 configurations\nenumerated exactly",
          "15 of 16 constraints\nadmit the published solution",
          "4 of 11 openings are\neligibility, not structural"],
         "verified by enumeration, then applied to a network solved by others",
         None),
    ]

    for (num, title, sec, fc, ec, boxes, note, link), top in zip(spec, tops):
        y0 = top - BH
        band(a, 0, y0, 100, BH, title, sec, fc, ec, num=num)
        n = len(boxes)
        pad, gapx = 3.2, 2.4
        w = (100 - 2 * pad - (n - 1) * gapx) / n
        for i, s in enumerate(boxes):
            x = pad + i * (w + gapx)
            rbox(a, x, y0 + 5.8, w, 7.6, fc="#ffffff", ec=ec, lw=0.8, r=1.0)
            txt(a, x + w / 2, y0 + 9.6, s, fs=6.6, c=INK)
        txt(a, 50, y0 + 3.0, note, fs=6.4, style="italic", c=MUTED)
        if link:
            arr(a, (50, y0 - 0.7), (50, y0 - GAP + 0.9), c=ec, lw=1.1, ms=9)
            txt(a, 52.4, y0 - GAP / 2 + 0.1, link, fs=6.3, style="italic",
                c=ec, ha="left")

    # ---------------- panel (b): one planning period, expanded
    txt(b, 0, 100.5,
        "(b) One planning period, expanding the formulation band of (a)",
        fs=8.3, w="bold", ha="left", va="center")

    zone(b, 0, 54.0, 100, 42.0, "ENVIRONMENT \u2014 deterministic, auditable",
         ENV, ENV_E)
    zone(b, 0, 1.0, 100, 46.0, "DECISION \u2014 structure, then flow", DEC, DEC_E)

    BX, BW = 15.0, 66.0
    cx = BX + BW / 2

    # environment band
    rbox(b, BX, 81.5, BW, 7.4, fc="#ffffff", ec=ENV_E, lw=0.85)
    txt(b, cx, 85.2,
        "Forecast $\\hat{B}_t$   \u00b7   licensing calendar $L_w$   \u00b7   "
        "tabulated attributes", fs=6.9)

    rbox(b, BX, 68.5, BW, 9.8, fc=ENV, ec=ENV_E, lw=0.85)
    txt(b, cx, 75.2, "Rules R1\u2013R6 determine  "
        "$\\Delta_t^{\\mathrm{activate}}$,  $\\Delta_t^{\\mathrm{deactivate}}$",
        fs=7.0)
    txt(b, cx, 71.2, "AVAILABILITY", fs=6.8, w="bold", c=ENV_E)
    marker(b, 6.4, 73.4, "C2", c=ENV_E)

    rbox(b, BX, 55.8, BW, 11.4, fc="#ffffff", ec=ENV_E, lw=0.85)
    txt(b, cx, 64.2, "Dynamic hypersoft state $\\mathcal{S}_t$  $\\rightarrow$  "
        "active set $A_t$", fs=7.0)
    txt(b, cx, 60.7, "facility, capacity, technology and market tuples",
        fs=6.4, c=MUTED)
    txt(b, cx, 57.9, "$|A_t|$ varies with $t$", fs=6.4, c=MUTED)
    marker(b, 6.4, 60.4, "C1", c=ENV_E)

    # the pivot
    b.plot([0, 100], [50.4, 50.4], lw=0.9, ls=(0, (5, 3)), color=MUTED,
           zorder=2)
    txt(b, 86.5, 52.3, "the pivot of the design (Sec. 3.1)", fs=6.2,
        style="italic", c=MUTED, ha="right")

    # decision band
    rbox(b, BX, 33.0, BW, 9.2, fc=DEC, ec=DEC_E, lw=0.85)
    txt(b, cx, 39.0, "Select configuration $\\mathcal{G}_t \\subseteq A_t$",
        fs=7.0)
    txt(b, cx, 35.5, "SELECTION", fs=6.8, w="bold", c=DEC_E)

    rbox(b, BX, 17.5, BW, 11.2, fc=SOLVE, ec=SOLVE_E, lw=0.85)
    txt(b, cx, 25.6, "Embedded flow programme solves $Q^{*}_t$", fs=7.0)
    txt(b, cx, 22.3, "capacity, conservation and mandate", fs=6.4, c=MUTED)
    txt(b, cx, 19.6, "feasible by construction", fs=6.4, c=MUTED)
    marker(b, 6.4, 23.1, "C3", c=SOLVE_E)

    rbox(b, BX, 4.0, BW, 9.6, fc="#ffffff", ec=DEC_E, lw=0.85)
    txt(b, cx, 10.5, "Evaluate five objectives", fs=7.0)
    txt(b, cx, 6.9, "BPV/WPV normalise   \u00b7   Chebyshev scalarise", fs=6.4,
        c=MUTED)
    marker(b, 6.4, 8.8, "C4", c=DEC_E)

    for y1, y2 in [(81.5, 78.6), (68.5, 66.1), (55.8, 42.5), (33.0, 29.0),
                   (17.5, 13.9)]:
        arr(b, (cx, y1), (cx, y2), c=ARW, lw=1.0, ms=9)

    # rolling horizon, routed clear of the pipeline
    path(b, [(BX + BW, 8.8), (90.0, 8.8), (90.0, 85.2), (BX + BW + 0.6, 85.2)],
         c=MUTED, lw=0.9, ms=8)
    txt(b, 94.4, 47.0, "next period $t{+}1$", fs=6.3, style="italic", c=MUTED,
        rot=90)

    # C5 footer
    rbox(b, 0, -7.8, 100, 6.0, fc=NEUTRAL, ec=NEUTRAL_E, lw=0.8)
    marker(b, 6.4, -4.8, "C5", c=DEC_E, r=1.9)
    txt(b, 11.5, -4.8, "the transition register (Sec. 5) reads membership "
        "directly off the selection", fs=6.6, ha="left")

    emit(fig, "framework_and_method")


# ===========================================================================
# Figure 2 -- the EV battery lifecycle and where the formulation acts
# ===========================================================================
def evb_lifecycle():
    fig = plt.figure(figsize=(6.1, 6.2))
    ax = canvas(fig.add_subplot(111), ylim=(0, 100))

    CX, CW = 27.0, 46.0          # central chain
    cc = CX + CW / 2

    chain = [
        (87.0, 11.0, TIER["q"] + "55", "#8a7638",
         "EVB manufacturing   $g$", "assembly from virgin + recovered minerals"),
        (71.5, 11.0, TIER["k"] + "55", "#4f6c8a",
         "First life \u2014 in vehicles", "demand zones $k$ generate end-of-life volume"),
        (56.5, 10.0, TIER["h"] + "55", "#5f5182",
         "Collection centres $h$", "consolidate returned packs"),
        (41.0, 11.0, TIER["m"] + "55", "#4d7b91",
         "Evaluation centres $m$", "assess state of health, route each battery"),
    ]
    for y, h, fc, ec, t1, t2 in chain:
        rbox(ax, CX, y, CW, h, fc=fc, ec=ec, lw=1.0)
        txt(ax, cc, y + h * 0.63, t1, fs=7.3, w="bold")
        txt(ax, cc, y + h * 0.26, t2, fs=6.1, c=MUTED)
    for y1, y2 in [(87.0, 82.9), (71.5, 66.9), (56.5, 52.4)]:
        arr(ax, (cc, y1), (cc, y2), c=ARW, lw=1.1, ms=9)

    txt(ax, cc, 37.5, "sorted by state of health", fs=6.3, style="italic",
        c=MUTED)

    # --- the two end-of-life routes the model carries
    rbox(ax, 15.0, 22.0, 28.0, 11.0, fc=TIER["o"] + "66", ec=GATE_E, lw=1.0)
    txt(ax, 29.0, 29.0, "Second-life market $o$", fs=7.1, w="bold")
    txt(ax, 29.0, 25.0, "held for a minimum\nservice period", fs=6.0, c=MUTED)

    rbox(ax, 50.0, 22.0, 28.0, 11.0, fc=TIER["n"] + "66", ec="#4c7d5c", lw=1.0)
    txt(ax, 64.0, 29.0, "Recycling plants $n$", fs=7.1, w="bold")
    txt(ax, 64.0, 25.0, "technology $w$ per plant", fs=6.0, c=MUTED)

    arr(ax, (44.0, 41.0), (32.0, 33.4), c=GATE_E, lw=1.0, ms=8.5)
    txt(ax, 31.0, 38.9, "60\u201380%", fs=6.2, w="bold", c=GATE_E, ha="right")
    arr(ax, (56.0, 41.0), (60.0, 33.4), c="#4c7d5c", lw=1.0, ms=8.5)
    txt(ax, 63.5, 38.6, "SOH $<$ 60%", fs=6.2, w="bold", c="#4c7d5c",
        ha="left")

    # R5-gated return, the one arc that is not a plain tier transfer
    arr(ax, (43.4, 27.5), (49.6, 27.5), c=GATE_E, lw=1.2, ms=9,
        ls=(0, (3.2, 2.0)))
    txt(ax, 46.5, 29.9, "R5", fs=6.4, w="bold", c=GATE_E)

    # --- repair route, returning to first life
    rbox(ax, 80.0, 37.0, 19.0, 14.0, fc="#ffffff", ec="#4f6c8a", lw=1.0)
    txt(ax, 89.5, 46.8, "Cell / module", fs=6.7, w="bold")
    txt(ax, 89.5, 43.8, "repair", fs=6.7, w="bold")
    txt(ax, 89.5, 40.0, "returns to\nfirst life", fs=6.0, c=MUTED)
    arr(ax, (73.4, 44.5), (79.6, 44.5), c="#4f6c8a", lw=1.0, ms=8.5)
    txt(ax, 89.5, 53.2, "SOH $>$ 80%", fs=6.2, w="bold", c="#4f6c8a")
    path(ax, [(89.5, 56.4), (89.5, 77.0), (73.4, 77.0)], c="#4f6c8a", lw=1.0,
         ms=8.5, ls=(0, (3.2, 2.0)))

    # --- recovered minerals close the loop
    rbox(ax, 27.0, 5.5, 46.0, 9.6, fc="#ffffff", ec="#8a7638", lw=1.0)
    txt(ax, 50.0, 11.6, "Recovered minerals  Ni, Co, Mn, Cu, Li", fs=6.9,
        w="bold")
    txt(ax, 50.0, 7.9, "delivered to mineral markets $q$", fs=6.1, c=MUTED)
    arr(ax, (64.0, 21.6), (58.0, 15.4), c=ARW, lw=1.0, ms=8.5)

    rbox(ax, 80.0, 5.5, 19.0, 9.6, fc=NEUTRAL, ec=NEUTRAL_E, lw=0.9)
    txt(ax, 89.5, 11.6, "Disposal sites $p$", fs=6.5, w="bold")
    txt(ax, 89.5, 7.9, "residue", fs=6.0, c=MUTED)
    arr(ax, (76.5, 21.6), (85.0, 15.4), c=NEUTRAL_E, lw=0.9, ms=8)

    path(ax, [(27.0, 10.3), (7.0, 10.3), (7.0, 92.5), (26.6, 92.5)],
         c="#8a7638", lw=1.1, ms=9)
    txt(ax, 4.4, 51.0, "recovered minerals close the loop", fs=6.2,
        style="italic", c="#8a7638", rot=90)

    emit(fig, "evb_lifecycle")


# ===========================================================================
# Figure 3 -- the formulation, read top to bottom as one planning period
# ===========================================================================
def formulation():
    fig = plt.figure(figsize=(5.85, 5.5))
    ax = canvas(fig.add_subplot(111), ylim=(0, 100))

    LX, LW = 13.0, 74.0
    cx = LX + LW / 2

    rbox(ax, LX, 90.0, LW, 8.0, fc=ENV, ec=ENV_E, lw=0.9)
    txt(ax, cx, 94.0,
        "Forecast $\\hat{B}_t$  and fuzzy parameter draw $\\theta_t$", fs=7.2)

    rbox(ax, LX, 75.5, LW, 10.6, fc=ENV, ec=ENV_E, lw=0.9)
    txt(ax, cx, 82.4,
        "Rules R1\u2013R6  $\\Rightarrow$  active set $A_t$  (availability)",
        fs=7.2)
    txt(ax, cx, 78.4, "$|A_t| = 12,\\ 15,\\ 17,\\ 11$  on the worked instance",
        fs=6.5, c=MUTED)

    rbox(ax, LX, 65.0, LW, 6.2, fc=DEC, ec=DEC_E, lw=0.9)
    txt(ax, cx, 68.1, "Structural decision: one categorical level per site",
        fs=7.0, w="bold", c=DEC_E)

    tiers = [("Collection", "(BCC)", "capacity level $e$", TIER["h"]),
             ("Evaluation", "(BEC)", "open / closed", TIER["m"]),
             ("Recycling", "(BRP)", "site + tech. $w$", TIER["n"]),
             ("Market", "(service level)", "$\\vartheta_q$ per market",
              TIER["q"])]
    n = len(tiers)
    gapx = 2.0
    w = (LW - (n - 1) * gapx) / n
    for i, (name, code, sub, col) in enumerate(tiers):
        x = LX + i * (w + gapx)
        rbox(ax, x, 49.5, w, 12.0, fc=col + "55", ec=RULE, lw=0.8)
        txt(ax, x + w / 2, 58.2, name, fs=6.9, w="bold")
        txt(ax, x + w / 2, 55.0, code, fs=6.1, c=MUTED)
        txt(ax, x + w / 2, 51.6, sub, fs=5.9, c=MUTED)
        arr(ax, (x + w / 2, 64.6), (x + w / 2, 61.9), c=ARW, lw=0.85, ms=7.5)
        arr(ax, (x + w / 2, 49.1), (x + w / 2, 44.9), c=ARW, lw=0.85, ms=7.5)

    rbox(ax, LX, 32.5, LW, 11.8, fc=SOLVE, ec=SOLVE_E, lw=0.9)
    txt(ax, cx, 40.6,
        "Embedded flow programme, Eq. (8)  $\\Rightarrow$  $Q^{*}_t$", fs=7.2)
    txt(ax, cx, 36.4, "feasible for every configuration via import and ULC",
        fs=6.5, c=MUTED)

    rbox(ax, LX, 21.0, LW, 7.8, fc="#ffffff", ec=DEC_E, lw=0.9)
    txt(ax, cx, 24.9,
        "Five objectives  \u00b7  BPV/WPV normalisation, Eq. (9)", fs=7.0)

    rbox(ax, LX, 8.5, LW, 8.8, fc=DEC, ec=DEC_E, lw=0.9)
    txt(ax, cx, 12.9, "Augmented Chebyshev scalarisation, Eq. (10)  "
        "$\\Rightarrow$  $R_t(\\lambda)$", fs=7.0)

    for y1, y2 in [(90.0, 86.4), (75.5, 71.6), (32.5, 29.2), (21.0, 17.7)]:
        arr(ax, (cx, y1), (cx, y2), c=ARW, lw=1.0, ms=9)

    # preference vector enters the scalarisation
    ax.add_patch(plt.Circle((5.0, 12.9), 3.1, fc=DEC, ec=DEC_E, lw=1.0,
                            zorder=5))
    txt(ax, 5.0, 12.9, "$\\lambda$", fs=7.6, w="bold", c=DEC_E, z=6)
    arr(ax, (8.3, 12.9), (LX - 0.6, 12.9), c=DEC_E, lw=1.0, ms=8.5)

    # rolling horizon
    path(ax, [(LX + LW, 12.9), (93.0, 12.9), (93.0, 94.0), (LX + LW + 0.6, 94.0)],
         c=MUTED, lw=0.9, ms=8)
    txt(ax, 96.6, 53.0, "next period $t{+}1$", fs=6.3, style="italic",
        c=MUTED, rot=90)

    txt(ax, 50, 2.6, "the upper band is environment-determined; "
        "the lower band is the decision", fs=6.2, style="italic", c=MUTED)

    emit(fig, "formulation")


# ===========================================================================
# Figure 4 -- constraint funnel and rule order
# ===========================================================================
def constraint_funnel_and_rules():
    fig = plt.figure(figsize=(7.0, 3.95))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.22, 1.0], wspace=0.05)
    a = canvas(fig.add_subplot(gs[0]), xlim=(-4, 100), ylim=(0, 100))
    b = canvas(fig.add_subplot(gs[1]), ylim=(0, 100))

    # ---------------- (a) four-tier funnel
    txt(a, -4, 97.5, "(a) Four-tier constraint funnel", fs=8.0, w="bold",
        ha="left", va="center")

    rbox(a, 4, 82.0, 68, 8.2, fc=NEUTRAL, ec=NEUTRAL_E, lw=0.9)
    txt(a, 38, 86.1, "DEVB-RSC constraint set", fs=7.2, w="bold")

    stages = [
        (68.0, "#e8eef5", "#5b7fa6", "Tier 1 \u2014 categorical structure",
         "at-most-one capacity/technology", "infeasible by\nconstruction"),
        (51.5, DEC, DEC_E, "Tier 2 \u2014 DHSS exclusion",
         "tuple absent from $A_t$", "action does\nnot exist"),
        (35.0, SOLVE, SOLVE_E, "Tier 3 \u2014 absorbed by the programme",
         "capacity, conservation, mandate", "penalised by cost,\nnever infeasible"),
        (18.5, GATE, GATE_E, "Tier 4 \u2014 evaluated post hoc",
         "node criticality on realised flow", "no big-$M$;\nnot excludable"),
    ]
    widths = [70, 65, 60, 55]
    for (y, fc, ec, t1, t2, note), w in zip(stages, widths):
        funnel_tier(a, 38, y, w, 12.0, fc, ec, taper=2.4)
        txt(a, 38, y + 7.6, t1, fs=6.3, w="bold")
        txt(a, 38, y + 3.6, t2, fs=5.9, c=MUTED)
        txt(a, 74.5, y + 6.0, note, fs=5.8, style="italic", c=ec, ha="left")

    for y in [82.0, 68.0, 51.5, 35.0]:
        arr(a, (38, y - 0.2), (38, y - 4.3), c=ARW, lw=0.95, ms=8)

    arr(a, (1.2, 78.0), (1.2, 20.0), c=MUTED, lw=1.0, ms=9)
    txt(a, -1.4, 49.0, "guarantee weakens", fs=6.2, style="italic", c=MUTED,
        rot=90)

    # ---------------- (b) rule order
    txt(b, 2, 97.5, "(b) Rule order at the start of period $t$", fs=8.0,
        w="bold", ha="left", va="center")

    rbox(b, 6, 84.5, 88, 7.6, fc=ENV, ec=ENV_E, lw=0.9)
    txt(b, 50, 88.3, "Forecast $\\hat{B}_t$,  licensing calendar $L_w$",
        fs=7.0)

    rules = [
        ("R1", "collection-site relevance", "greedy on $C^{\\mathrm{fac}}/\\mathrm{Cap}$", "#e8eef5", "#5b7fa6"),
        ("R2", "all capacity tiers of a", "relevant site become available", "#e8eef5", "#5b7fa6"),
        ("R4", "evaluation relevance vs", "collected volume", "#e8eef5", "#5b7fa6"),
        ("R5", "second-life viability", "+ legal eligibility", GATE, GATE_E),
        ("R6", "recycling relevance +", "licensed technologies", SOLVE, SOLVE_E),
        ("R3", "hysteresis deactivation", "(tonnes vs tonnes, hold)", "#f2e0dd", "#a8695c"),
    ]
    y = 72.0
    H, G = 10.0, 1.9
    for tag, l1, l2, fc, ec in rules:
        rbox(b, 6, y, 88, H, fc=fc, ec=ec, lw=0.85)
        txt(b, 11.5, y + H / 2, tag, fs=7.3, w="bold", c=ec)
        txt(b, 54, y + H / 2 + 2.1, l1, fs=6.5)
        txt(b, 54, y + H / 2 - 2.1, l2, fs=6.2, c=MUTED)
        y -= (H + G)

    arr(b, (50, 84.1), (50, 82.4), c=ARW, lw=0.95, ms=8)
    rbox(b, 6, 1.5, 88, 8.2, fc=DEC, ec=DEC_E, lw=0.9)
    txt(b, 50, 5.6, "$A_t = \\left(A_{t-1} \\cup "
        "\\Delta_t^{\\mathrm{activate}}\\right) \\setminus "
        "\\Delta_t^{\\mathrm{deactivate}}$   $\\rightarrow$   select",
        fs=7.0)
    arr(b, (50, y + H + G - 0.4), (50, 10.1), c=ARW, lw=0.95, ms=8)

    emit(fig, "constraint_funnel_and_rules")


if __name__ == "__main__":
    print("schematics -> nothing to emit;", ", ".join(str(d) for d in OUTDIRS))
    # Every figure defined in this module is now emitted elsewhere and the
    # definitions are retained only for provenance. framework_and_method,
    # formulation and constraint_funnel_and_rules are drawn on Flourish
    # templates by scripts/flourish_figures.py; evb_lifecycle is drawn by
    # fig_lifecycle.py. Calling anything here would overwrite those files.
