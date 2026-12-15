"""Shared house style and vector drawing primitives for the redesigned figures.

Typography, line weights and the colour vocabulary are defined once here so that
Figures 1-7 and the case-study map share an academic identity while each figure
keeps the layout its own scientific purpose requires. Nothing in this module
holds data.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon

ROOT = Path(__file__).resolve().parents[1]

# ---------------------------------------------------------------- typography
# Matches scripts/make_figures.py so redesigned and untouched figures agree.
import bundled_fonts  # noqa: E402,F401  vendored TeX Gyre Termes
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
    "ps.fonttype": 42,
})

# ------------------------------------------------------------------ palette
# Restrained, print-safe, and semantically assigned: one hue per role, reused
# across figures so a reader learns the vocabulary once.
ENV = "#dbe7f3"       # environment-determined / deterministic
ENV_E = "#5b7fa6"
DEC = "#e6dff0"       # decision layer
DEC_E = "#7a6a9c"
SOLVE = "#d8ecdc"     # embedded flow programme
SOLVE_E = "#5c8f69"
GATE = "#f4e3c3"      # eligibility / R5 gate
GATE_E = "#b98b3c"
WARN = "#b03a2e"      # withdrawal, violation, omission
NEUTRAL = "#eef1f4"
NEUTRAL_E = "#94a2b3"

INK = "#1d2733"       # primary text
MUTED = "#5d6b7a"     # secondary text
RULE = "#48566a"      # box outlines
ARW = "#41505f"       # arrows

TIER = {              # network tiers, used by the network figure and the map
    "k": "#8fa9c4",
    "h": "#8e7cb8",
    "m": "#7fa8bf",
    "o": "#e0b96a",
    "n": "#7fae8c",
    "q": "#b8a06a",
}


# ------------------------------------------------------------- canvas helper
def canvas(ax, xlim=(0, 100), ylim=(0, 100)):
    """Turn an axes into a blank drawing surface in figure-local units."""
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_axis_off()
    ax.grid(False)
    return ax


# ---------------------------------------------------------------- primitives
def rbox(ax, x, y, w, h, fc="#ffffff", ec=RULE, lw=0.8, r=1.1, z=3, ls="-",
         alpha=1.0):
    """Rounded rectangle spanning exactly (x, y) to (x+w, y+h)."""
    r = min(r, w / 2.05, h / 2.05)
    p = FancyBboxPatch((x + r, y + r), w - 2 * r, h - 2 * r,
                       boxstyle=f"round,pad={r},rounding_size={r}",
                       facecolor=fc, edgecolor=ec, linewidth=lw,
                       linestyle=ls, zorder=z, alpha=alpha, mutation_aspect=1)
    ax.add_patch(p)
    return p


def txt(ax, x, y, s, fs=7.4, w="normal", c=INK, ha="center", va="center",
        style="normal", z=6, ls=1.35, rot=0):
    return ax.text(x, y, s, fontsize=fs, fontweight=w, color=c, ha=ha, va=va,
                   style=style, zorder=z, linespacing=ls, rotation=rot)


def arr(ax, p1, p2, c=ARW, lw=0.9, ls="-", z=4, ms=8.5, rad=0.0,
        style="-|>", sa=0, sb=0):
    a = FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=ms,
                        color=c, linewidth=lw, linestyle=ls, zorder=z,
                        shrinkA=sa, shrinkB=sb,
                        connectionstyle=f"arc3,rad={rad}")
    ax.add_patch(a)
    return a


def band(ax, x, y, w, h, title, sec, fc, ec, num=None, hh=5.6):
    """A titled horizontal band: light body with a tinted header strip."""
    rbox(ax, x, y, w, h, fc="#fbfcfd", ec=ec, lw=0.9, r=1.3, z=2)
    rbox(ax, x, y + h - hh, w, hh, fc=fc, ec=ec, lw=0.9, r=1.3, z=3)
    tx = x + 2.6
    if num is not None:
        ax.add_patch(plt.Circle((x + 3.4, y + h - hh / 2), 1.75, fc="#ffffff",
                                ec=ec, lw=0.9, zorder=5))
        txt(ax, x + 3.4, y + h - hh / 2, str(num), fs=6.6, w="bold", c=ec, z=6)
        tx = x + 6.6
    txt(ax, tx, y + h - hh / 2, title, fs=7.9, w="bold", c=INK, ha="left")
    txt(ax, x + w - 2.6, y + h - hh / 2, sec, fs=6.5, c=MUTED, ha="right",
        style="italic")


def zone(ax, x, y, w, h, label, fc, ec):
    """A dashed enclosure marking one half of the method pipeline."""
    rbox(ax, x, y, w, h, fc=fc, ec=ec, lw=0.85, r=1.4, z=1, ls=(0, (4, 2.6)),
         alpha=0.45)
    txt(ax, x + 2.4, y + h - 2.6, label, fs=7.2, w="bold", c=ec, ha="left")


def marker(ax, x, y, label, c=DEC_E, r=1.9, fs=6.4):
    """Small contribution marker (C1-C5)."""
    ax.add_patch(plt.Circle((x, y), r, fc="#ffffff", ec=c, lw=1.0, zorder=6))
    txt(ax, x, y, label, fs=fs, w="bold", c=c, z=7)


def funnel_tier(ax, cx, y, w, h, fc, ec, taper=0.0):
    """A funnel stage drawn as a symmetric trapezoid."""
    p = Polygon([(cx - w / 2, y + h), (cx + w / 2, y + h),
                 (cx + w / 2 - taper, y), (cx - w / 2 + taper, y)],
                closed=True, facecolor=fc, edgecolor=ec, linewidth=0.9,
                zorder=3)
    ax.add_patch(p)
    return p


def path(ax, pts, c=ARW, lw=1.0, ls="-", z=4, ms=9):
    """Orthogonal (elbow) connector through `pts`, arrowhead on the last leg.

    Used for the long returns -- rolling horizon, closed material loop -- that
    would otherwise be drawn as curves cutting across the diagram.
    """
    xs = [p[0] for p in pts[:-1]]
    ys = [p[1] for p in pts[:-1]]
    if len(xs) > 1:
        ax.plot(xs, ys, color=c, lw=lw, ls=ls, zorder=z,
                solid_capstyle="round", solid_joinstyle="round")
    arr(ax, pts[-2], pts[-1], c=c, lw=lw, ls=ls, z=z, ms=ms)


# ------------------------------------------------------------------- output
def save(fig, stem, outdirs):
    """Write a PNG to every requested directory."""
    written = []
    for d in outdirs:
        d = Path(d)
        d.mkdir(parents=True, exist_ok=True)
        fig.savefig(d / f"{stem}.png", dpi=400)
        written.append(d / f"{stem}.png")
    plt.close(fig)
    return written
