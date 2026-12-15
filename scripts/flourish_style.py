"""Flourish-style chart vocabulary for Figures 1, 5, 6, 7 and 12.

Flourish templates share a small set of visual conventions: a bold left-aligned
title over a lighter subtitle, direct labelling in place of legends wherever a
label will fit, flat saturated fills, no chart frame, horizontal gridlines only,
and a small grey source note under the plot. This module supplies those
conventions plus the primitives the five figures need (ribbons, waffles,
funnels, waterfall connectors, curved network links).

Typography stays with the manuscript's serif family so that the redesigned
figures sit alongside the seven untouched ones without a visible font change;
everything else follows the Flourish register. Nothing here holds data.
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, PathPatch, Polygon
from matplotlib.path import Path as MPath

# ---------------------------------------------------------------- typography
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
    "axes.spines.left": False,
    "axes.grid": False,
    "figure.dpi": 150,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02,
    "pdf.fonttype": 42,
    "svg.fonttype": "none",
    "ps.fonttype": 42,
})

# ------------------------------------------------------------------ palette
# Same semantic hues as the untouched figures, restated at Flourish's flatter
# and more saturated level so a reader carries one colour vocabulary across
# the whole paper.
ENV = "#3d7ab8"        # environment-determined / deterministic
DEC = "#7b62a8"        # decision layer
SOLVE = "#4f9d69"      # embedded flow programme
GATE = "#d99a2b"       # eligibility / R5 gate
WARN = "#c0483a"       # withdrawal, violation, omission
NEUTRAL = "#9aa7b4"

# tint ladder, for fills under text
TINT = {ENV: "#e3edf7", DEC: "#ece6f4", SOLVE: "#e2f0e7",
        GATE: "#faeed6", WARN: "#f7e2df", NEUTRAL: "#eef1f4"}

INK = "#1d2733"
MUTED = "#5d6b7a"
FAINT = "#93a1b0"
GRID = "#dfe4ea"

TIER = {"k": "#6f93bd", "h": "#7b62a8", "m": "#4f8fa8",
        "o": "#d99a2b", "n": "#4f9d69", "q": "#9b8449"}


# ------------------------------------------------------------ chart framing
def titled(ax, title, subtitle=None, y=1.0, dy=0.055, fs=8.6, sub_fs=7.0):
    """Flourish header: bold title, lighter subtitle, both flush left."""
    ax.text(0, y, title, transform=ax.transAxes, fontsize=fs, weight="bold",
            color=INK, ha="left", va="bottom")
    if subtitle:
        ax.text(0, y - dy, subtitle, transform=ax.transAxes, fontsize=sub_fs,
                color=MUTED, ha="left", va="top")


def source_note(fig, text, x=0.005, y=0.004, fs=5.9):
    """The small grey provenance line Flourish puts under every chart."""
    fig.text(x, y, text, fontsize=fs, color=FAINT, ha="left", va="bottom")


def xgrid(ax, color=GRID, lw=0.6):
    ax.grid(axis="x", color=color, linewidth=lw, zorder=0)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)


def ygrid(ax, color=GRID, lw=0.6):
    ax.grid(axis="y", color=color, linewidth=lw, zorder=0)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)


def canvas(ax, xlim=(0, 100), ylim=(0, 100)):
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_axis_off()
    ax.grid(False)
    return ax


# ---------------------------------------------------------------- primitives
def txt(ax, x, y, s, fs=7.0, w="normal", c=INK, ha="center", va="center",
        style="normal", z=6, ls=1.35, rot=0):
    return ax.text(x, y, s, fontsize=fs, fontweight=w, color=c, ha=ha, va=va,
                   style=style, zorder=z, linespacing=ls, rotation=rot)


def rbox(ax, x, y, w, h, fc="#ffffff", ec=None, lw=0.9, r=1.0, z=3, ls="-",
         alpha=1.0):
    r = min(r, w / 2.05, h / 2.05)
    p = FancyBboxPatch((x + r, y + r), w - 2 * r, h - 2 * r,
                       boxstyle=f"round,pad={r},rounding_size={r}",
                       facecolor=fc, edgecolor=ec or "none",
                       linewidth=lw if ec else 0, linestyle=ls, zorder=z,
                       alpha=alpha, mutation_aspect=1)
    ax.add_patch(p)
    return p


def arr(ax, p1, p2, c=None, lw=1.0, ls="-", z=4, ms=8.5, rad=0.0,
        style="-|>", sa=0, sb=0):
    a = FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=ms,
                        color=c or MUTED, linewidth=lw, linestyle=ls, zorder=z,
                        shrinkA=sa, shrinkB=sb,
                        connectionstyle=f"arc3,rad={rad}")
    ax.add_patch(a)
    return a


def ribbon(ax, x0, y0, x1, y1, w0, w1=None, fc=NEUTRAL, alpha=0.42, z=2):
    """A Sankey/alluvial ribbon: cubic Bezier band from (x0,y0) to (x1,y1).

    y0 and y1 are the ribbon's vertical CENTRE at each end; w0/w1 its
    thickness there.
    """
    w1 = w0 if w1 is None else w1
    mx = (x0 + x1) / 2
    top = [(x0, y0 + w0 / 2), (mx, y0 + w0 / 2), (mx, y1 + w1 / 2),
           (x1, y1 + w1 / 2)]
    bot = [(x1, y1 - w1 / 2), (mx, y1 - w1 / 2), (mx, y0 - w0 / 2),
           (x0, y0 - w0 / 2)]
    verts = [top[0]] + top[1:] + [bot[0]] + bot[1:] + [top[0]]
    codes = ([MPath.MOVETO] + [MPath.CURVE4] * 3 + [MPath.LINETO]
             + [MPath.CURVE4] * 3 + [MPath.CLOSEPOLY])
    ax.add_patch(PathPatch(MPath(verts, codes), facecolor=fc, edgecolor="none",
                           alpha=alpha, zorder=z))


def link(ax, x0, y0, x1, y1, c=NEUTRAL, lw=0.7, alpha=0.5, z=2, sag=0.0):
    """A curved network link, Flourish network-graph style."""
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2 - sag
    verts = [(x0, y0), (mx, my), (x1, y1)]
    codes = [MPath.MOVETO, MPath.CURVE3, MPath.CURVE3]
    ax.add_patch(PathPatch(MPath(verts, codes), facecolor="none",
                           edgecolor=c, linewidth=lw, alpha=alpha, zorder=z))


def funnel_stage(ax, cx, y, w_top, w_bot, h, fc, z=3):
    """One funnel band, tapering from w_top to w_bot."""
    p = Polygon([(cx - w_top / 2, y + h), (cx + w_top / 2, y + h),
                 (cx + w_bot / 2, y), (cx - w_bot / 2, y)],
                closed=True, facecolor=fc, edgecolor="white", linewidth=1.2,
                zorder=z)
    ax.add_patch(p)
    return p


def waffle(ax, x0, y0, counts, colors, per_row, cell=1.0, gap=0.18,
           edge="#ffffff"):
    """Unit chart: one square per entry, filled left-to-right, top-to-bottom.

    Returns the centre of each drawn cell so callers can annotate individual
    units.
    """
    centres, i = [], 0
    for n, c in zip(counts, colors):
        for _ in range(int(n)):
            r, col = divmod(i, per_row)
            x = x0 + col * (cell + gap)
            y = y0 - r * (cell + gap)
            ax.add_patch(plt.Rectangle((x, y), cell, cell, facecolor=c,
                                       edgecolor=edge, linewidth=0.55,
                                       zorder=3))
            centres.append((x + cell / 2, y + cell / 2))
            i += 1
    return centres


def value_label(ax, x, y, s, c=INK, fs=6.6, ha="left", va="center", w="bold"):
    """Direct value label -- Flourish prefers these to axis lookups."""
    return ax.text(x, y, s, fontsize=fs, color=c, ha=ha, va=va,
                   fontweight=w, zorder=7)


# ------------------------------------------------------------------- glyphs
# Small line-art pictograms for the physical tiers of the network. They are
# drawn in their own square inset axes so that they stay geometrically true
# whatever the parent axes' aspect ratio, and they carry no data: each one
# simply names the kind of facility its tier contains.
def glyph_axes(fig, ax, cx, cy, size_in):
    """A square inset axes centred on data point (cx, cy) of `ax`."""
    trans = ax.transData + fig.transFigure.inverted()
    fx, fy = trans.transform((cx, cy))
    W, H = fig.get_size_inches()
    w, h = size_in / W, size_in / H
    g = fig.add_axes([fx - w / 2, fy - h / 2, w, h], zorder=8)
    g.set_axis_off()
    g.set_xlim(0, 1)
    g.set_ylim(0, 1)
    g.set_aspect("equal")
    g.patch.set_alpha(0)
    return g


def _stroke(g, pts, c, lw=1.0, close=False, fill=None):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    if close:
        xs, ys = xs + [xs[0]], ys + [ys[0]]
    if fill is not None:
        g.fill(xs, ys, facecolor=fill, edgecolor="none", zorder=2)
    g.plot(xs, ys, color=c, lw=lw, solid_capstyle="round",
           solid_joinstyle="round", zorder=3)


def draw_glyph(g, kind, c, lw=1.05):
    """Line-art pictogram in the unit square of inset axes `g`."""
    if kind == "vehicle":                      # end-of-life vehicle
        _stroke(g, [(0.06, 0.34), (0.06, 0.50), (0.24, 0.52), (0.36, 0.70),
                    (0.70, 0.70), (0.78, 0.52), (0.94, 0.48), (0.94, 0.34)],
                c, lw, close=True)
        for x in (0.28, 0.74):
            g.add_patch(plt.Circle((x, 0.30), 0.095, facecolor="white",
                                   edgecolor=c, lw=lw, zorder=4))
        _stroke(g, [(0.40, 0.68), (0.40, 0.54), (0.66, 0.54), (0.66, 0.68)],
                c, lw * 0.8)

    elif kind == "battery":                    # collection of spent packs
        _stroke(g, [(0.10, 0.24), (0.10, 0.74), (0.82, 0.74), (0.82, 0.24)],
                c, lw, close=True)
        _stroke(g, [(0.82, 0.40), (0.92, 0.40), (0.92, 0.58), (0.82, 0.58)],
                c, lw)
        for x in (0.26, 0.44, 0.62):
            _stroke(g, [(x, 0.32), (x, 0.66)], c, lw * 0.95)

    elif kind == "inspect":                    # state-of-health evaluation
        g.add_patch(plt.Circle((0.44, 0.58), 0.27, facecolor="white",
                               edgecolor=c, lw=lw, zorder=3))
        _stroke(g, [(0.64, 0.38), (0.88, 0.14)], c, lw * 1.35)
        _stroke(g, [(0.31, 0.58), (0.41, 0.48), (0.58, 0.70)], c, lw * 1.1)

    elif kind == "recycle":                    # three chasing arrows
        import numpy as _np
        R, r = 0.33, 0.085
        for k in range(3):
            a0 = _np.radians(90 + k * 120 + 12)
            a1 = _np.radians(90 + k * 120 + 96)
            th = _np.linspace(a0, a1, 24)
            xs = 0.5 + R * _np.cos(th)
            ys = 0.52 + R * _np.sin(th)
            g.plot(xs, ys, color=c, lw=lw * 1.25, solid_capstyle="round",
                   zorder=3)
            hx, hy = xs[-1], ys[-1]
            d = _np.array([xs[-1] - xs[-4], ys[-1] - ys[-4]])
            d = d / _np.hypot(*d)
            n = _np.array([-d[1], d[0]])
            tri = [(hx + d[0] * r * 1.5, hy + d[1] * r * 1.5),
                   (hx + n[0] * r - d[0] * r * 0.3,
                    hy + n[1] * r - d[1] * r * 0.3),
                   (hx - n[0] * r - d[0] * r * 0.3,
                    hy - n[1] * r - d[1] * r * 0.3)]
            g.add_patch(plt.Polygon(tri, closed=True, facecolor=c,
                                    edgecolor="none", zorder=4))

    elif kind == "secondlife":                 # stationary storage re-use
        _stroke(g, [(0.14, 0.20), (0.14, 0.58), (0.50, 0.84), (0.86, 0.58),
                    (0.86, 0.20)], c, lw, close=True)
        _stroke(g, [(0.38, 0.20), (0.38, 0.50), (0.62, 0.50), (0.62, 0.20)],
                c, lw * 0.9)

    elif kind == "market":                     # refined mineral output
        for i, (x0, x1, y) in enumerate([(0.10, 0.90, 0.16),
                                         (0.20, 0.80, 0.42),
                                         (0.30, 0.70, 0.68)]):
            _stroke(g, [(x0, y), (x1, y), (x1 - 0.07, y + 0.22),
                        (x0 + 0.07, y + 0.22)], c, lw, close=True)
