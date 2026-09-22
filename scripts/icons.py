"""icons.py -- a small library of vector pictograms.

Every icon is drawn from matplotlib primitives, so the figures carry no binary
assets and rebuild from source on any machine. The purpose is legibility rather
than decoration: a reader skimming the paper should be able to see what each
stage of the study is *about* without reading the caption first.

Each function takes (ax, x, y, s, col) where `s` is a size in x-data units, and
an optional `ar` aspect-correction factor. On an equal-aspect axes leave ar=1.
On a 0..1 axes whose aspect is not equal, pass ar = fig_width / fig_height so
the icon is drawn round rather than elliptical.
"""

from __future__ import annotations

import matplotlib.patches as mpatches
import numpy as np


# Icons sit on top of whatever they annotate. Patches default to zorder 1 and
# lines to zorder 2, which is BELOW the boxes drawn by make_figures.box(); left
# unset, an icon's outlines would show while its filled shapes vanished.
Z = 6


def _e(ax, xy, w, h, ar, **kw):
    kw.setdefault("zorder", Z)
    ax.add_patch(mpatches.Ellipse(xy, w, h * ar, **kw))


def _r(ax, xy, w, h, ar, **kw):
    kw.setdefault("zorder", Z)
    ax.add_patch(mpatches.Rectangle((xy[0], xy[1]), w, h * ar, **kw))


def _p(ax, pts, ar, y0, **kw):
    kw.setdefault("zorder", Z)
    q = [(px, y0 + (py - y0) * ar) for px, py in pts]
    ax.add_patch(mpatches.Polygon(q, closed=True, **kw))


def _l(ax, xs, ys, ar, y0, **kw):
    kw.setdefault("zorder", Z)
    ax.plot(xs, [y0 + (y - y0) * ar for y in ys], **kw)


# ---------------------------------------------------------------------------
def ev_car(ax, x, y, s, col, ar=1.0):
    """Side view of an EV with a battery pack under the floor."""
    _p(ax, [(x - s, y - .18 * s), (x - s, y + .10 * s), (x - .45 * s, y + .10 * s),
            (x - .18 * s, y + .48 * s), (x + .42 * s, y + .48 * s),
            (x + .62 * s, y + .10 * s), (x + s, y + .10 * s),
            (x + s, y - .18 * s)], ar, y, fc="none", ec=col, lw=1.1,
       joinstyle="round")
    _r(ax, (x - .62 * s, y - .10 * s), 1.2 * s, .16 * s, ar, fc=col, ec="none",
       alpha=.85)
    for dx in (-.55, .55):
        _e(ax, (x + dx * s, y - .20 * s), .32 * s, .32 * s, ar, fc="white",
           ec=col, lw=1.0)


def factory(ax, x, y, s, col, ar=1.0):
    """Plant with saw-tooth roof and a stack."""
    _r(ax, (x - s, y - .45 * s), 1.35 * s, .78 * s, ar, fc="none", ec=col, lw=1.1)
    for i in range(3):
        _p(ax, [(x - s + i * .45 * s, y + .33 * s),
                (x - s + (i + .5) * .45 * s, y + .62 * s),
                (x - s + (i + 1) * .45 * s, y + .33 * s)], ar, y,
           fc=col, ec="none", alpha=.75)
    _r(ax, (x + .48 * s, y - .45 * s), .30 * s, 1.05 * s, ar, fc="none",
       ec=col, lw=1.1)
    for i in range(2):
        _r(ax, (x - .78 * s + i * .42 * s, y - .22 * s), .24 * s, .24 * s, ar,
           fc=col, ec="none", alpha=.5)


def battery(ax, x, y, s, col, ar=1.0):
    """Battery pack with cells and a terminal."""
    _r(ax, (x - .85 * s, y - .40 * s), 1.6 * s, .80 * s, ar, fc="none", ec=col,
       lw=1.2)
    _r(ax, (x + .75 * s, y - .14 * s), .16 * s, .28 * s, ar, fc=col, ec="none")
    for i in range(3):
        _r(ax, (x - .66 * s + i * .46 * s, y - .24 * s), .30 * s, .48 * s, ar,
           fc=col, ec="none", alpha=.65)


def gauge(ax, x, y, s, col, ar=1.0):
    """State-of-health dial with a needle."""
    ax.add_patch(mpatches.Wedge((x, y - .18 * s), .85 * s, 20, 160,
                                width=.24 * s, fc=col, ec="none", alpha=.55,
                                zorder=Z))
    _l(ax, [x, x + .42 * s], [y - .18 * s, y + .40 * s], ar, y, color=col, lw=1.3,
       solid_capstyle="round")
    _e(ax, (x, y - .18 * s), .16 * s, .16 * s, ar, fc=col, ec="none")


def home_storage(ax, x, y, s, col, ar=1.0):
    """Second-life: a house with a wall battery and a sun."""
    _p(ax, [(x - .85 * s, y - .05 * s), (x, y + .55 * s), (x + .85 * s, y - .05 * s)],
       ar, y, fc="none", ec=col, lw=1.1)
    _r(ax, (x - .62 * s, y - .48 * s), 1.24 * s, .45 * s, ar, fc="none", ec=col,
       lw=1.1)
    _r(ax, (x - .40 * s, y - .40 * s), .30 * s, .30 * s, ar, fc=col, ec="none",
       alpha=.7)
    _e(ax, (x + .62 * s, y + .48 * s), .28 * s, .28 * s, ar, fc=col, ec="none",
       alpha=.6)


def recycle(ax, x, y, s, col, ar=1.0):
    """Three chasing chevrons."""
    for a in (90, 210, 330):
        t = np.deg2rad(a)
        cx, cy = x + .40 * s * np.cos(t), y + .40 * s * np.sin(t)
        pts = []
        for da in (0, 130, 250):
            u = np.deg2rad(a + da)
            pts.append((cx + .38 * s * np.cos(u), cy + .38 * s * np.sin(u)))
        _p(ax, pts, ar, y, fc=col, ec="none", alpha=.8)


def minerals(ax, x, y, s, col, ar=1.0):
    """A mound of recovered mineral with nuggets."""
    _p(ax, [(x - s, y - .38 * s), (x, y + .42 * s), (x + s, y - .38 * s)], ar, y,
       fc=col, ec="none", alpha=.35)
    for dx, dy, r in ((-.34, -.16, .17), (.02, .06, .19), (.36, -.18, .15)):
        _e(ax, (x + dx * s, y + dy * s), 2 * r * s, 2 * r * s, ar, fc=col,
           ec="none", alpha=.85)


def truck(ax, x, y, s, col, ar=1.0):
    """Collection vehicle."""
    _r(ax, (x - s, y - .12 * s), 1.05 * s, .60 * s, ar, fc="none", ec=col, lw=1.1)
    _p(ax, [(x + .08 * s, y - .12 * s), (x + .08 * s, y + .28 * s),
            (x + .62 * s, y + .28 * s), (x + .95 * s, y - .02 * s),
            (x + .95 * s, y - .12 * s)], ar, y, fc="none", ec=col, lw=1.1)
    for dx in (-.58, .62):
        _e(ax, (x + dx * s, y - .22 * s), .30 * s, .30 * s, ar, fc="white",
           ec=col, lw=1.0)


def chart(ax, x, y, s, col, ar=1.0):
    """Forecast: rising bars with a trend line."""
    for i, h in enumerate((.30, .52, .78)):
        _r(ax, (x - .72 * s + i * .48 * s, y - .40 * s), .32 * s, h * s, ar,
           fc=col, ec="none", alpha=.55 + .12 * i)
    _l(ax, [x - .78 * s, x - .10 * s, x + .68 * s],
       [y - .02 * s, y + .16 * s, y + .48 * s], ar, y, color=col, lw=1.2)


def rules(ax, x, y, s, col, ar=1.0):
    """A checklist: the deterministic rules."""
    _r(ax, (x - .68 * s, y - .55 * s), 1.36 * s, 1.10 * s, ar, fc="none", ec=col,
       lw=1.1)
    for i, dy in enumerate((.30, .02, -.26)):
        _l(ax, [x - .48 * s, x - .34 * s, x - .10 * s],
           [y + dy * s, y + (dy - .09) * s, y + (dy + .12) * s], ar, y,
           color=col, lw=1.1, solid_capstyle="round")
        _l(ax, [x + .04 * s, x + .50 * s], [y + dy * s, y + dy * s], ar, y,
           color=col, lw=.9, alpha=.6)


def gear(ax, x, y, s, col, ar=1.0):
    """Solver."""
    _e(ax, (x, y), 1.05 * s, 1.05 * s, ar, fc="none", ec=col, lw=1.1)
    _e(ax, (x, y), .42 * s, .42 * s, ar, fc="none", ec=col, lw=.9)
    for a in range(0, 360, 45):
        t = np.deg2rad(a)
        _l(ax, [x + .52 * s * np.cos(t), x + .76 * s * np.cos(t)],
           [y + .52 * s * np.sin(t), y + .76 * s * np.sin(t)], ar, y,
           color=col, lw=1.0)


def funnel(ax, x, y, s, col, ar=1.0):
    """Constraint funnel."""
    _p(ax, [(x - .82 * s, y + .50 * s), (x + .82 * s, y + .50 * s),
            (x + .18 * s, y - .12 * s), (x + .18 * s, y - .52 * s),
            (x - .18 * s, y - .52 * s), (x - .18 * s, y - .12 * s)], ar, y,
       fc=col, ec="none", alpha=.45)
    _l(ax, [x - .82 * s, x + .82 * s], [y + .50 * s, y + .50 * s], ar, y,
       color=col, lw=1.1)


def ledger(ax, x, y, s, col, ar=1.0):
    """The transition register."""
    _r(ax, (x - .70 * s, y - .58 * s), 1.40 * s, 1.16 * s, ar, fc="none", ec=col,
       lw=1.1)
    _l(ax, [x - .70 * s, x + .70 * s], [y + .28 * s, y + .28 * s], ar, y,
       color=col, lw=1.0)
    for dy in (.02, -.22, -.44):
        _l(ax, [x - .52 * s, x + .52 * s], [y + dy * s, y + dy * s], ar, y,
           color=col, lw=.85, alpha=.65)
    _l(ax, [x - .04 * s, x - .04 * s], [y + .28 * s, y - .52 * s], ar, y,
       color=col, lw=.85, alpha=.65)


def target(ax, x, y, s, col, ar=1.0):
    """Objectives."""
    # kept to roughly the same footprint as the other icons (~1.1 s tall)
    for r in (.55, .36):
        _e(ax, (x, y), r * s * 2, r * s * 2, ar, fc="none", ec=col, lw=1.0)
    _e(ax, (x, y), .30 * s, .30 * s, ar, fc=col, ec="none")


def zone(ax, x, y, s, col, ar=1.0):
    """A demand zone: map pin over a baseline."""
    _e(ax, (x, y + .22 * s), .70 * s, .70 * s, ar, fc="none", ec=col, lw=1.1)
    _e(ax, (x, y + .22 * s), .24 * s, .24 * s, ar, fc=col, ec="none")
    _p(ax, [(x - .26 * s, y + .04 * s), (x + .26 * s, y + .04 * s),
            (x, y - .52 * s)], ar, y, fc="none", ec=col, lw=1.1)


def warehouse(ax, x, y, s, col, ar=1.0):
    """Collection or evaluation centre."""
    _p(ax, [(x - .92 * s, y + .10 * s), (x, y + .55 * s), (x + .92 * s, y + .10 * s)],
       ar, y, fc=col, ec="none", alpha=.5)
    _r(ax, (x - .78 * s, y - .52 * s), 1.56 * s, .62 * s, ar, fc="none", ec=col,
       lw=1.1)
    _r(ax, (x - .22 * s, y - .52 * s), .44 * s, .40 * s, ar, fc=col, ec="none",
       alpha=.55)
