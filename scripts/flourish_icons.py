"""Original filled vector icons for the reverse-logistics tiers.

These are drawn from scratch as matplotlib paths -- no stock artwork, no
traced third-party icons -- so the figures carry no licensing encumbrance and
every shape is editable. Each icon is drawn into the unit square of its own
square axes, which means it stays geometrically true whatever the aspect ratio
of the parent figure, and it can equally be written out on its own as an SVG
for editing in Illustrator, Inkscape or Figma.

Each icon takes a single base colour and derives its own tints and shades, so
an icon adopts the colour of the tier it labels without further tuning. Icons
carry no data: they name the kind of facility a tier contains.
"""
from __future__ import annotations

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, PathPatch, Polygon, Rectangle, Wedge
from matplotlib.path import Path as MPath

OUTLINE = "#233040"


# ----------------------------------------------------------------- colour
def tint(c, f):
    """Mix colour `c` towards white by fraction f (0 = c, 1 = white)."""
    r, g, b = mcolors.to_rgb(c)
    return (r + (1 - r) * f, g + (1 - g) * f, b + (1 - b) * f)


def shade(c, f):
    """Mix colour `c` towards black by fraction f."""
    r, g, b = mcolors.to_rgb(c)
    return (r * (1 - f), g * (1 - f), b * (1 - f))


# ----------------------------------------------------------------- helpers
def _poly(ax, pts, fc, ec=OUTLINE, lw=0.7, z=3, close=True):
    ax.add_patch(Polygon(pts, closed=close, facecolor=fc, edgecolor=ec,
                         linewidth=lw, joinstyle="round", zorder=z))


def _rect(ax, x, y, w, h, fc, ec=OUTLINE, lw=0.7, z=3):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec,
                           linewidth=lw, zorder=z))


def _circ(ax, x, y, r, fc, ec=OUTLINE, lw=0.7, z=3):
    ax.add_patch(Circle((x, y), r, facecolor=fc, edgecolor=ec, linewidth=lw,
                        zorder=z))


def _rounded(ax, x, y, w, h, r, fc, ec=OUTLINE, lw=0.7, z=3):
    r = min(r, w / 2, h / 2)
    v = [(x + r, y), (x + w - r, y), (x + w, y), (x + w, y + r),
         (x + w, y + h - r), (x + w, y + h), (x + w - r, y + h),
         (x + r, y + h), (x, y + h), (x, y + h - r),
         (x, y + r), (x, y), (x + r, y)]
    c = [MPath.MOVETO, MPath.LINETO, MPath.CURVE3, MPath.CURVE3,
         MPath.LINETO, MPath.CURVE3, MPath.CURVE3, MPath.LINETO,
         MPath.CURVE3, MPath.CURVE3, MPath.LINETO, MPath.CURVE3,
         MPath.CURVE3]
    ax.add_patch(PathPatch(MPath(v, c), facecolor=fc, edgecolor=ec,
                           linewidth=lw, zorder=z))


def _wheel(ax, x, y, r, base):
    _circ(ax, x, y, r, shade(base, 0.68), lw=0.6, z=5)
    _circ(ax, x, y, r * 0.42, "#f4f6f8", lw=0.5, z=6)


# ================================================================== icons
def icon_ev_vehicle(ax, c):
    """Electric vehicle at end of life -- the demand-zone tier."""
    body = tint(c, 0.34)
    _poly(ax, [(0.04, 0.30), (0.05, 0.47), (0.20, 0.50), (0.33, 0.70),
               (0.70, 0.70), (0.82, 0.49), (0.96, 0.45), (0.96, 0.30)], body)
    # glasshouse
    _poly(ax, [(0.36, 0.67), (0.49, 0.67), (0.49, 0.52), (0.25, 0.52)],
          tint(c, 0.74), lw=0.55)
    _poly(ax, [(0.53, 0.67), (0.66, 0.67), (0.76, 0.52), (0.53, 0.52)],
          tint(c, 0.74), lw=0.55)
    # sill + lamp
    ax.plot([0.06, 0.94], [0.42, 0.42], color=shade(c, 0.35), lw=0.8, zorder=4)
    _rect(ax, 0.90, 0.36, 0.06, 0.05, "#ffd66b", lw=0.5, z=4)
    _wheel(ax, 0.26, 0.30, 0.115, c)
    _wheel(ax, 0.73, 0.30, 0.115, c)
    # charge flash
    _poly(ax, [(0.145, 0.63), (0.115, 0.545), (0.155, 0.545), (0.125, 0.455),
               (0.205, 0.565), (0.163, 0.565), (0.190, 0.63)],
          "#ffd66b", ec=shade(c, 0.4), lw=0.45, z=6)


def icon_collection_truck(ax, c):
    """Collection vehicle carrying spent packs -- the collection tier."""
    box = tint(c, 0.30)
    _rect(ax, 0.05, 0.30, 0.52, 0.42, box)                    # cargo box
    _poly(ax, [(0.57, 0.30), (0.57, 0.62), (0.72, 0.62), (0.86, 0.47),
               (0.86, 0.30)], tint(c, 0.58))                  # cab
    _poly(ax, [(0.60, 0.59), (0.71, 0.59), (0.81, 0.48), (0.60, 0.48)],
          "#dfe7ee", lw=0.5)                                  # windscreen
    ax.plot([0.03, 0.90], [0.30, 0.30], color=shade(c, 0.4), lw=0.8, zorder=4)
    # battery emblem on the box
    _rounded(ax, 0.16, 0.42, 0.28, 0.19, 0.03, "#ffffff", lw=0.55, z=5)
    _rect(ax, 0.44, 0.47, 0.03, 0.08, "#ffffff", lw=0.5, z=5)
    for i, x in enumerate((0.20, 0.27, 0.34)):
        _rect(ax, x, 0.45, 0.045, 0.13, tint(c, 0.15 + 0.2 * i), lw=0, z=6)
    _wheel(ax, 0.22, 0.24, 0.105, c)
    _wheel(ax, 0.70, 0.24, 0.105, c)


def icon_battery_pack(ax, c):
    """A stacked battery pack -- generic storage."""
    _rounded(ax, 0.08, 0.26, 0.72, 0.48, 0.06, tint(c, 0.80), lw=0.75)
    _rect(ax, 0.80, 0.41, 0.09, 0.18, shade(c, 0.15), lw=0.6)
    for i, x in enumerate((0.15, 0.34, 0.53)):
        _rect(ax, x, 0.33, 0.15, 0.34, tint(c, 0.42 - 0.18 * i), lw=0.5, z=4)
    _poly(ax, [(0.47, 0.66), (0.35, 0.47), (0.44, 0.47), (0.38, 0.30),
               (0.55, 0.52), (0.45, 0.52), (0.53, 0.66)],
          "#ffd66b", ec=shade(c, 0.4), lw=0.45, z=6)


def icon_soh_gauge(ax, c):
    """State-of-health assessment -- the evaluation tier."""
    cx, cy, R = 0.5, 0.30, 0.40
    # upper semicircle, red (low SOH) on the left through green on the right
    for a0, a1, col in ((120, 180, "#c0483a"), (60, 120, "#d99a2b"),
                        (0, 60, "#4f9d69")):
        ax.add_patch(Wedge((cx, cy), R, a0, a1, width=R * 0.36,
                           facecolor=col, edgecolor="white", linewidth=0.5,
                           zorder=3))
    ax.add_patch(Wedge((cx, cy), R, 0, 180, width=R * 0.36, facecolor="none",
                       edgecolor=OUTLINE, linewidth=0.7, zorder=5))
    # needle reading into the healthy band
    th = np.radians(38)
    ax.plot([cx, cx + 0.30 * np.cos(th)], [cy, cy + 0.30 * np.sin(th)],
            color=OUTLINE, lw=1.6, solid_capstyle="round", zorder=6)
    _circ(ax, cx, cy, 0.055, shade(c, 0.25), lw=0.6, z=7)
    # the pack under test
    _rounded(ax, 0.30, 0.04, 0.33, 0.15, 0.03, tint(c, 0.55), lw=0.6, z=4)
    _rect(ax, 0.63, 0.08, 0.045, 0.07, shade(c, 0.15), lw=0.5, z=4)
    for i, x in enumerate((0.34, 0.42, 0.50)):
        _rect(ax, x, 0.07, 0.055, 0.09, tint(c, 0.18 + 0.16 * i), lw=0, z=5)


def icon_second_life(ax, c):
    """Stationary re-use: solar array, turbine and a storage pack."""
    # wind turbine
    mx, my = 0.76, 0.30
    ax.plot([mx, mx], [my, 0.74], color=shade(c, 0.30), lw=1.5,
            solid_capstyle="round", zorder=4)
    for a in (90, 210, 330):
        th = np.radians(a)
        ax.plot([mx, mx + 0.20 * np.cos(th)], [0.74, 0.74 + 0.20 * np.sin(th)],
                color=tint(c, 0.25), lw=1.9, solid_capstyle="round", zorder=5)
    _circ(ax, mx, 0.74, 0.033, "#ffffff", lw=0.6, z=6)
    # solar array
    _poly(ax, [(0.05, 0.44), (0.44, 0.44), (0.52, 0.70), (0.13, 0.70)],
          tint(c, 0.30), lw=0.65)
    for f in (0.25, 0.5, 0.75):
        ax.plot([0.05 + 0.39 * f, 0.13 + 0.39 * f], [0.44, 0.70],
                color="#ffffff", lw=0.5, zorder=5)
    ax.plot([0.20, 0.37], [0.57, 0.57], color="#ffffff", lw=0.5, zorder=5)
    ax.plot([0.28, 0.28], [0.44, 0.30], color=shade(c, 0.30), lw=1.2, zorder=4)
    # storage pack
    _rounded(ax, 0.06, 0.06, 0.36, 0.17, 0.035, tint(c, 0.62), lw=0.6, z=4)
    _poly(ax, [(0.245, 0.205), (0.185, 0.135), (0.225, 0.135), (0.195, 0.065),
               (0.275, 0.145), (0.230, 0.145), (0.265, 0.205)],
          "#ffd66b", ec=shade(c, 0.4), lw=0.4, z=6)
    ax.plot([0.06, 0.94], [0.30, 0.30], color=shade(c, 0.35), lw=0.8, zorder=3)


def icon_recycling_plant(ax, c):
    """Recycling facility: plant with chasing-arrow mark."""
    # building
    _rect(ax, 0.06, 0.10, 0.56, 0.34, tint(c, 0.45))
    _poly(ax, [(0.62, 0.10), (0.62, 0.44), (0.94, 0.44), (0.94, 0.10)],
          tint(c, 0.62))
    # sawtooth roof
    for i in range(3):
        x0 = 0.06 + i * 0.187
        _poly(ax, [(x0, 0.44), (x0 + 0.093, 0.55), (x0 + 0.187, 0.44)],
              tint(c, 0.25), lw=0.6, z=4)
    # chimney
    _rect(ax, 0.80, 0.44, 0.10, 0.20, shade(c, 0.20), lw=0.6, z=4)
    for i, x in enumerate((0.14, 0.30, 0.46)):
        _rect(ax, x, 0.20, 0.09, 0.13, "#eef2f6", lw=0.45, z=5)
    # chasing arrows above
    R, r = 0.155, 0.045
    for k in range(3):
        a0 = np.radians(90 + k * 120 + 14)
        a1 = np.radians(90 + k * 120 + 92)
        th = np.linspace(a0, a1, 22)
        xs, ys = 0.36 + R * np.cos(th), 0.78 + R * np.sin(th)
        ax.plot(xs, ys, color=tint(c, 0.1), lw=1.5, solid_capstyle="round",
                zorder=6)
        d = np.array([xs[-1] - xs[-4], ys[-1] - ys[-4]])
        d /= np.hypot(*d)
        n = np.array([-d[1], d[0]])
        _poly(ax, [(xs[-1] + d[0] * r * 1.5, ys[-1] + d[1] * r * 1.5),
                   (xs[-1] + n[0] * r, ys[-1] + n[1] * r),
                   (xs[-1] - n[0] * r, ys[-1] - n[1] * r)],
              tint(c, 0.1), ec="none", lw=0, z=7)


def icon_minerals(ax, c):
    """Recovered mineral output -- the market tier."""
    ax.plot([0.02, 0.98], [0.16, 0.16], color=shade(c, 0.38), lw=0.9, zorder=6)
    # heap of ore nuggets
    _poly(ax, [(0.03, 0.16), (0.26, 0.52), (0.49, 0.16)], tint(c, 0.22), z=3)
    _poly(ax, [(0.26, 0.52), (0.37, 0.32), (0.49, 0.16)], tint(c, 0.48),
          lw=0.5, z=4)
    for x, y, r, f in ((0.13, 0.24, 0.052, 0.62), (0.24, 0.21, 0.045, 0.40),
                       (0.35, 0.245, 0.050, 0.70), (0.19, 0.345, 0.042, 0.30),
                       (0.29, 0.375, 0.038, 0.55)):
        _poly(ax, [(x - r, y), (x - r * 0.4, y + r), (x + r * 0.5, y + r * 0.8),
                   (x + r, y - r * 0.15), (x + r * 0.2, y - r)],
              tint(c, f), lw=0.4, z=5)
    # refined ingots, stacked
    for x0, x1, y, f in ((0.56, 0.97, 0.16, 0.14), (0.60, 0.93, 0.30, 0.34),
                         (0.645, 0.885, 0.44, 0.56)):
        _poly(ax, [(x0, y), (x1, y), (x1 - 0.035, y + 0.13),
                   (x0 + 0.035, y + 0.13)], tint(c, f), lw=0.55, z=5)
    ax.plot([0.665, 0.865], [0.555, 0.555], color=tint(c, 0.82), lw=0.8,
            zorder=6)


ICONS = {
    "ev_vehicle": icon_ev_vehicle,
    "collection_truck": icon_collection_truck,
    "battery_pack": icon_battery_pack,
    "soh_gauge": icon_soh_gauge,
    "second_life": icon_second_life,
    "recycling_plant": icon_recycling_plant,
    "minerals": icon_minerals,
}


def draw_icon(ax, name, colour):
    """Render icon `name` into the unit square of `ax`."""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_aspect("equal")
    ax.set_axis_off()
    ICONS[name](ax, colour)


def icon_axes(fig, host, cx, cy, size_in, z=8):
    """A square axes of side `size_in` inches centred on host data (cx, cy)."""
    trans = host.transData + fig.transFigure.inverted()
    fx, fy = trans.transform((cx, cy))
    W, H = fig.get_size_inches()
    g = fig.add_axes([fx - size_in / W / 2, fy - size_in / H / 2,
                      size_in / W, size_in / H], zorder=z)
    g.set_axis_off()
    g.patch.set_alpha(0)
    return g


def export_icon_svgs(outdir, colours=None, size_in=1.1):
    """Write every icon as a standalone, editable SVG."""
    from pathlib import Path
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    colours = colours or {k: "#3d7ab8" for k in ICONS}
    written = []
    for name in ICONS:
        fig = plt.figure(figsize=(size_in, size_in))
        ax = fig.add_axes([0, 0, 1, 1])
        draw_icon(ax, name, colours.get(name, "#3d7ab8"))
        p = outdir / f"icon_{name}.svg"
        fig.savefig(p, transparent=True)
        plt.close(fig)
        written.append(p)
    return written
