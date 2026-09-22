"""Figure 2 -- EV battery lifecycle, and where the formulation acts.

A two-ring diagram: manufacturing on the left, end-of-life on the right, joined
by first-life utilisation in one direction and by recovered minerals returning
to production in the other. State-of-health thresholds route each battery to
repair, second life or recycling.

Drawn on an equal-aspect axes so the rings stay circular, with every wedge, arc
label and callout placed through one polar helper, so a segment and its label
cannot drift apart. Imported and called by make_figures.py.
"""

from __future__ import annotations

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch

import icons

R_IN, R_OUT, R_HUB = 1.62, 2.16, 1.46
LC, RC = (3.85, 5.15), (12.40, 5.15)


def _pol(c, r, deg):
    t = np.deg2rad(deg)
    return c[0] + r * np.cos(t), c[1] + r * np.sin(t)


def _arc_text(ax, c, label, a_from, a_to, r, fs, col="white"):
    """Set `label` character by character along the arc, so the text follows
    the ring instead of running off the end of it as a straight string."""
    if not label:
        return
    # On the upper half, left-to-right reading means DECREASING angle; on the
    # lower half it means increasing angle. Swap the sweep for the upper half
    # so the characters are laid down in reading order either way.
    flip = 180 < ((a_from + a_to) / 2) % 360 < 360
    if not flip:
        a_from, a_to = a_to, a_from
    n = max(len(label) - 1, 1)
    # Set indices in italic. The label is written character by character, so
    # mathtext cannot be used; instead anything between parentheses -- the
    # set index, e.g. (q) -- is italicised as it is laid down.
    inside = False
    for i, ch in enumerate(label):
        if ch == "(":
            inside = True
        a = a_from + (a_to - a_from) * i / n
        rot = a + 90 if flip else a - 90
        ax.text(*_pol(c, r, a), ch, ha="center", va="center", rotation=rot,
                rotation_mode="anchor", fontsize=fs, color=col, weight="bold",
                style="italic" if (inside and ch.isalpha()) else "normal")
        if ch == ")":
            inside = False


def _segment(ax, c, a0, a1, col, label, head=9.0, fs=8.0, pad=5.0):
    """Annular wedge sweeping a0 -> a1 with a triangular head at a1, labelled
    along the arc so the text cannot overflow the segment."""
    base = a1 - head
    ax.add_patch(mpatches.Wedge(c, R_OUT, a0, base, width=R_OUT - R_IN,
                                fc=col, ec="none"))
    mid = (R_IN + R_OUT) / 2
    ax.add_patch(mpatches.Polygon(
        [_pol(c, R_OUT + .20, base), _pol(c, R_IN - .20, base),
         _pol(c, mid, a1)], closed=True, fc=col, ec="none"))
    # centre the label within the wedge, leaving `pad` degrees at each end
    span = (base - pad) - (a0 + pad)
    ctr = (a0 + base) / 2
    used = min(abs(span), len(label) * 5.4)
    _arc_text(ax, c, label, ctr - used / 2, ctr + used / 2, mid, fs, col="white")


def _callout(ax, cx, cy, text, anchor, col, fs=7.5):
    """Callout whose frame is sized by matplotlib from the text itself.

    Drawing the frame as a fixed-width patch and the text separately lets the
    two disagree, which is how text ends up outside its box. Using the text
    bbox guarantees the frame always contains the string.
    """
    ax.plot([anchor[0], cx], [anchor[1], cy], color=col, lw=.9,
            ls=(0, (2.5, 2)), zorder=0)
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs,
            color="#2b3440", linespacing=1.45, zorder=4,
            bbox=dict(boxstyle="round,pad=0.45", fc="white", ec=col, lw=1.0))


def draw(save):
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    ax.set_xlim(-2.30, 19.10)
    ax.set_ylim(-1.55, 11.3)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.grid(False)

    # ---- manufacturing ring ---------------------------------------------
    _segment(ax, LC, 34, 150, "#5b6670", "minerals (q)")
    _segment(ax, LC, 150, 256, "#8e7cb8", "plants (g)")
    _segment(ax, LC, 254, 328, "#7fa87f", "assembly")

    # ---- end-of-life ring ------------------------------------------------
    _segment(ax, RC, 208, 332, "#e39a3c", "recycle (n)")
    _segment(ax, RC, 22, 154, "#4a90c4", "second life (o)")
    _segment(ax, RC, -26, 22, "#5aa469", "> 80%", fs=7.4)

    # SOH thresholds, set outside the ring so the arc labels can carry the set
    # name at a legible size
    for ang, rr, txt_, colr in ((122, .48, "60–80%", "#2c5f80"),
                                (248, .58, "SOH < 60%", "#a8681f")):
        ax.text(*_pol(RC, R_OUT + rr, ang), txt_, ha="center", va="center",
                fontsize=6.8, weight="bold", color=colr,
                rotation=(ang - 90 if ang < 180 else ang + 90),
                rotation_mode="anchor")

    # ---- hubs -------------------------------------------------------------
    for c, t1, t2, sub in (
            (LC, "EVB", "manufacturing", "virgin + recovered"),
            (RC, "EVB", "end-of-life", "sorted by SOH")):
        ax.add_patch(mpatches.Circle(c, R_HUB, fc="white", ec="#b8c2cc", lw=1.0))
        ax.text(c[0], c[1] + .82, t1, ha="center", va="center", fontsize=10.4,
                weight="bold", color="#22303f")
        ax.text(c[0], c[1] + .50, t2, ha="center", va="center", fontsize=10.4,
                weight="bold", color="#22303f")
        ax.text(c[0], c[1] - .68, sub, ha="center", va="center", fontsize=5.8,
                color="#5a6b80")
    icons.factory(ax, LC[0], LC[1] - .22, .80, "#5b6670")
    icons.battery(ax, RC[0], RC[1] - .20, .74, "#e39a3c")

    # ---- the two flows between the rings ---------------------------------
    gap = RC[0] - LC[0] - 2 * R_OUT
    ax.add_patch(mpatches.FancyArrow(LC[0] + R_OUT + .06, LC[1] + .48,
                                     gap - .12, 0, width=.32, head_width=.62,
                                     head_length=.44, length_includes_head=True,
                                     fc="#5aa469", ec="none"))
    ax.text((LC[0] + RC[0]) / 2, LC[1] + .90, "1st life in vehicles",
            ha="center", va="center", fontsize=7.6, weight="bold",
            color="#2e7d32")
    ax.add_patch(mpatches.FancyArrow(RC[0] - R_OUT - .06, RC[1] - .54,
                                     -(gap - .12), 0, width=.32, head_width=.62,
                                     head_length=.44, length_includes_head=True,
                                     fc="#3b7ea8", ec="none"))
    ax.text((LC[0] + RC[0]) / 2, RC[1] - .96, "recovered minerals",
            ha="center", va="center", fontsize=7.6, weight="bold",
            color="#2c5f80")

    # ---- repair loop, back to manufacturing ------------------------------
    # repair loop: over the top of both rings, clear of every wedge and hub
    ax.annotate("", xy=_pol(LC, R_OUT + .10, 62), xytext=_pol(RC, R_OUT + .10, 62),
                arrowprops=dict(arrowstyle="-|>", color="#5aa469", lw=1.3,
                                connectionstyle="arc3,rad=0.30",
                                shrinkA=0, shrinkB=0))
    # The R5-gated return from second life to recycling. The callout names it,
    # but until now no arrow carried it, so the one arc rule R5 governs was the
    # one arc the lifecycle diagram did not show.
    ax.annotate("", xy=_pol(RC, R_OUT + .34, 300), xytext=_pol(RC, R_OUT + .34, 52),
                arrowprops=dict(arrowstyle="-|>", color="#c0483a", lw=1.5,
                                linestyle=(0, (3.2, 2.0)),
                                connectionstyle="arc3,rad=-0.62",
                                shrinkA=0, shrinkB=0))
    ax.text(*_pol(RC, R_OUT + 1.42, 356), "R5 gate:\nsecond life\n$\\rightarrow$ recycling",
            ha="center", va="center", fontsize=6.9, weight="bold",
            color="#c0483a", linespacing=1.35,
            bbox=dict(boxstyle="round,pad=0.30", fc="white", ec="#c0483a",
                      lw=.9, alpha=.95))

    ax.text(8.12, 8.72, "SOH > 80%  $\\rightarrow$  cell / module repair",
            ha="center", va="center", fontsize=6.4, weight="bold",
            color="#2e7d32")

    # ---- callouts ---------------------------------------------------------
    icons.ev_car(ax, 8.12, 6.85, .84, "#5aa469")
    icons.minerals(ax, 8.12, 3.42, .80, "#3b7ea8")
    icons.zone(ax, -1.25, 9.85, .90, "#5b6670")
    icons.warehouse(ax, -1.25, 1.30, .88, "#8e7cb8")
    icons.home_storage(ax, 17.95, 9.85, .92, "#4a90c4")
    icons.recycle(ax, 17.95, 1.30, .92, "#e39a3c")
    _callout(ax, 1.95, 9.85, "Demand zones $(k)$ generate\nend-of-life volume;\n"
             "collection centres $(h)$ consolidate it",
             _pol(LC, R_OUT, 128), "#5b6670")
    _callout(ax, 1.95, 1.30, "Evaluation centres $(m)$ assess\nstate of health and route\n"
             "each battery to one tier",
             _pol(LC, R_OUT, 236), "#8e7cb8")
    _callout(ax, 14.30, 9.85, "Second-life market $(o)$:\nthe return to recycling\n"
             "is gated by rule R5",
             _pol(RC, R_OUT, 112), "#4a90c4")
    _callout(ax, 14.30, 1.30, "Recycling plants $(n)$ choose\na technology $(w)$;\n"
             "disposal sites $(p)$ take residue",
             _pol(RC, R_OUT, 256), "#e39a3c")

    # ---- what the formulation contributes ---------------------------------
    ax.text(8.12, -.55, "Rules R1–R6 fix which facility is $\\it{available}$ in "
            "each period; the decision fixes which is $\\it{selected}$;\n"
            "the embedded flow programme then resolves the material moving "
            "between them",
            ha="center", va="center", fontsize=7.8, color="#22303f",
            linespacing=1.5,
            bbox=dict(boxstyle="round,pad=0.55", fc="#f4f6f9", ec="#c8d2de",
                      lw=.9))

    save(fig, "evb_lifecycle")
