#!/usr/bin/env python3
"""Collision audit for the code-drawn figures.

    python scripts/check_figures.py            # every figure
    python scripts/check_figures.py fig1 fig2  # selected

Nine classes of defect are reported, all measured on the rendered figure in
display points rather than by eye:

  OVERLAP   two pieces of text share space. Icons are drawn as glyphs, so an
            icon sitting on a label is an overlap between a one-character text
            and a multi-character one and is caught here too.

  OUTSIDE   a label whose centre lies inside a card extends past that card's
            edge, or a label that leaves the figure entirely.

  COLLIDE   a node shape running into a legend or panel card.

  CROSSED   an arrow or connector drawn through a label.

  HALFARROW an arrowhead whose outline carries the line style. matplotlib
            applies a dash pattern to the whole patch, so such a head prints
            with pieces missing -- half an arrow.

  STUB      an arrow so short that the head is all there is to see, judged
            against its own head size. An arrowhead that finishes a routed
            polyline is exempt.

  STRADDLE  an arrow that starts well inside one card and ends well inside
            another: a connector between two cards belongs in the gutter.

  DANGLE    a leader line joined to something at one end and to nothing at the
            other. A line joined at neither end is standalone furniture, such
            as a scale bar, and is left alone.

  HIDDEN    an arrowhead drawn on ink of its own colour -- inside a bar filled
            with it, or on a rule dashed in it -- where it cannot be seen.

Annotation arrows hang off the text artist rather than the axes, so they are
collected from both.

Single-character pairs are exempt: the arc labels of Figure 2 are set one
character at a time and are deliberately adjacent.

Exit status is non-zero when anything is reported, so this can gate a build.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import (Circle, Ellipse, FancyArrowPatch,
                                FancyBboxPatch, Polygon, Rectangle)
from matplotlib.lines import Line2D
from matplotlib.path import Path as MPath
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[0]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))

PAD = 1.0          # points of slack before an overlap is called
EDGE = 1.6         # points a label may sit proud of its card before it counts


def _boxes(fig):
    """Text extents. An annotation's own extent includes its leader arrow, so
    the arrow is detached for the measurement and put back."""
    rend = fig.canvas.get_renderer()
    out = []
    for ax in fig.axes:
        for tx in ax.texts:
            s = tx.get_text()
            if not s.strip():
                continue
            arrow = getattr(tx, "arrow_patch", None)
            if arrow is not None:
                tx.arrow_patch = None
            try:
                bb = tx.get_window_extent(renderer=rend)
            except Exception:
                continue
            finally:
                if arrow is not None:
                    tx.arrow_patch = arrow
            if bb.width <= 0 or bb.height <= 0:
                continue
            out.append((s, bb, tx))
    return out


def _cards(fig):
    out = []
    for ax in fig.axes:
        for p in ax.patches:
            if isinstance(p, (FancyBboxPatch, Rectangle)):
                try:
                    bb = p.get_window_extent()
                except Exception:
                    continue
                if bb.width > 20 and bb.height > 12:
                    out.append(bb)
    return out


def _bands(fig):
    """Wide, short polygons -- the chevron stage bars -- behave like cards."""
    out = []
    for ax in fig.axes:
        for p in ax.patches:
            if isinstance(p, Polygon):
                try:
                    bb = p.get_window_extent()
                except Exception:
                    continue
                if bb.width > 45 and 14 < bb.height < 120:
                    out.append(bb)
    return out


def _discs(fig):
    """Filled node shapes big enough that running into a panel is a defect."""
    out = []
    for ax in fig.axes:
        for p in ax.patches:
            if isinstance(p, (Circle, Ellipse)) and not isinstance(p, Rectangle):
                try:
                    bb = p.get_window_extent()
                except Exception:
                    continue
                if bb.width > 18 and bb.height > 18:
                    out.append(bb)
    return out


def _strokes(fig):
    """Dense points along every arrow and connector, in display coordinates.

    An arrow drawn through a label, or across a card it does not belong to,
    is as much a defect as two labels on top of each other, and nothing in the
    layout code prevents it. Curved arrows carry Bezier control points, so the
    vertices are densified by linear interpolation before testing.
    """
    def densify(v):
        v = np.asarray(v, float).reshape(-1, 2) if len(v) else np.empty((0, 2))
        v = v[np.isfinite(v).all(axis=1)]
        if len(v) < 2:
            return None
        d = np.r_[0.0, np.cumsum(np.hypot(*np.diff(v, axis=0).T))]
        if d[-1] <= 0:
            return None
        n = max(24, min(400, int(d[-1] / 1.5)))
        u = np.linspace(0, d[-1], n)
        return np.column_stack([np.interp(u, d, v[:, 0]),
                                np.interp(u, d, v[:, 1])])

    pts = []
    for ax in fig.axes:
        for p in ax.patches:
            if isinstance(p, FancyArrowPatch):
                try:
                    pth = p.get_path().transformed(p.get_transform())
                    pth = pth.cleaned(curves=False)   # flatten Beziers first
                except Exception:
                    continue
                # An arrow is several subpaths (shaft, head). Densify each on
                # its own; joining them would draw a line across the figure.
                run = []
                for v, code in pth.iter_segments(simplify=False):
                    if code == MPath.MOVETO:
                        seg = densify(run)
                        if seg is not None:
                            pts.append(seg)
                        run = [v[-2:]]
                    elif code == MPath.LINETO:
                        run.append(v[-2:])
                    elif code == MPath.CLOSEPOLY:
                        # CLOSEPOLY carries a dummy (0, 0); close on the
                        # subpath's own first point instead.
                        if run:
                            run.append(run[0])
                seg = densify(run)
                if seg is not None:
                    pts.append(seg)
        for ln in ax.lines:
            if not ln.get_visible() or ln.get_linestyle() == "None":
                continue
            if ln.get_marker() not in (None, "None", "") and len(ln.get_xydata()) < 3:
                continue                      # a plotted point, not a rule
            try:
                v = ln.get_transform().transform(ln.get_xydata())
            except Exception:
                continue
            seg = densify(v)
            if seg is not None:
                pts.append(seg)
    return np.vstack(pts) if pts else np.empty((0, 2))


def _arrows(fig):
    """Every arrow patch with its display-space points, grouped by the pair of
    endpoints it connects. A dashed arrow is drawn as two patches on one path
    -- dashed shaft, solid head -- so the pair has to be measured together."""
    groups = {}
    for ax in fig.axes:
        # an annotation's arrow hangs off the text artist, not off the axes,
        # so collecting only ax.patches missed every `annotate` arrow
        arrows = [p for p in ax.patches if isinstance(p, FancyArrowPatch)]
        arrows += [a for a in (getattr(t, "arrow_patch", None)
                               for t in ax.texts) if a is not None]
        for p in arrows:
            try:
                pth = p.get_path().transformed(p.get_transform())
                v = pth.cleaned(curves=False).vertices
                v = v[np.isfinite(v).all(axis=1)]
                v = v[(v != 0).any(axis=1)]          # drop CLOSEPOLY dummies
            except Exception:
                continue
            if not len(v):
                continue
            a, b = p._posA_posB if p._posA_posB else ((0, 0), (0, 0))
            key = (round(a[0], 3), round(a[1], 3), round(b[0], 3), round(b[1], 3))
            groups.setdefault(key, []).append((p, v))
    return groups


def _is_dashed(p):
    ls = p.get_linestyle()
    if isinstance(ls, str):
        return ls not in ("-", "solid", "None", "none", " ", "")
    off, seq = ls
    return seq is not None and len(seq) > 0


# An arrow is a stub when the head has nothing left to sit on. The head of
# "-|>" is about 0.4 * mutation_scale long, so anything under roughly twice
# that is head and little else; the floor catches a degenerate arrow drawn at
# a small mutation scale. A deliberately small symbol, such as a map's north
# arrow, is sized with its head and passes.
def _stub_pt(members):
    ms = max((p.get_mutation_scale() or 0) for p, _ in members)
    return max(6.0, 0.8 * ms)


def _line_ends(fig):
    """Display-space vertices of every plotted connector. A short arrow whose
    tail sits on one of these is the head of a routed polyline, which is a
    drawing idiom here, not a stub."""
    out = []
    for ax in fig.axes:
        for ln in ax.lines:
            if not ln.get_visible() or ln.get_linestyle() == "None":
                continue
            try:
                out.append(ln.get_transform().transform(ln.get_xydata()))
            except Exception:
                continue
    return np.vstack(out) if out else np.empty((0, 2))


def _arrow_hits(fig):
    """Two defects that live in the arrows themselves rather than in the
    layout: a head whose outline is dashed (matplotlib applies the line style
    to the whole patch, so the head prints as half an arrow), and an arrow so
    short that the head is all there is to see."""
    hits = []
    ends = _line_ends(fig)
    tol = 6.0 * fig.dpi / 72.0
    for key, members in _arrows(fig).items():
        for p, _ in members:
            style = type(p.get_arrowstyle()).__name__
            if style != "Curve" and _is_dashed(p):
                hits.append(("HALFARROW", f"arrow at {key[:2]}",
                             "dashed head outline"))
        pts = np.vstack([v for _, v in members])
        dpt = float(np.hypot(np.ptp(pts[:, 0]),
                             np.ptp(pts[:, 1]))) * 72.0 / fig.dpi
        if dpt >= _stub_pt(members) or not any(
                type(p.get_arrowstyle()).__name__ != "Curve"
                for p, _ in members):
            continue
        if len(ends):                     # the tip of a routed polyline
            d = np.hypot(ends[:, 0] - pts[0, 0], ends[:, 1] - pts[0, 1])
            if d.min() < tol:
                continue
        hits.append(("STUB", f"arrow at {key[:2]}",
                     f"{dpt:.1f} pt end to end"))
    return hits


def _inside(p, bb, slack):
    return (bb.x0 + slack < p[0] < bb.x1 - slack and
            bb.y0 + slack < p[1] < bb.y1 - slack)


def _straddle_hits(fig, cards):
    """An arrow that starts well inside one card and ends well inside another.

    A connector between two cards belongs in the gutter between them; one that
    starts and ends inside the cards has overrun both, which is how the step
    arrows of Figure 1 and the tier arrows of Figure 6 came to sit half in one
    box and half in the next. A pointer with one end inside its target and the
    other in open space is the legitimate case and is not reported.
    """
    ends = []
    for key, members in _arrows(fig).items():
        pts = np.vstack([v for _, v in members])
        ends.append((key[:2], pts[0], pts[-1]))
    ends += _chevron_ends(fig)
    hits = []
    for key, a, b in ends:
        ca = [i for i, c in enumerate(cards) if _inside(a, c, 2.0)]
        cb = [i for i, c in enumerate(cards) if _inside(b, c, 2.0)]
        if ca and cb and set(ca) != set(cb):
            hits.append(("STRADDLE", f"arrow at {key}",
                         "starts in one card and ends in another"))
    return hits


def _rgb(c):
    from matplotlib.colors import to_rgb
    try:
        return np.array(to_rgb(c), float)
    except Exception:
        return None


def _hidden_hits(fig):
    """An arrowhead drawn on ink of its own colour, where it cannot be seen.

    Two ways this happened: the head landed inside a bar filled with the same
    red as the arrow, and a head landed on the crossing of two dashed rules of
    the same red. Both printed as a smudge rather than an arrow.
    """
    tol = 3.0 * fig.dpi / 72.0
    fills, dashes = [], []
    for ax in fig.axes:
        for q in ax.patches:
            if isinstance(q, FancyArrowPatch):
                continue
            col = _rgb(q.get_facecolor())
            try:
                bb = q.get_window_extent()
            except Exception:
                continue
            if col is not None and q.get_fill() and bb.width > 2 and bb.height > 2:
                fills.append((q, col))
        for ln in ax.lines:
            if not ln.get_visible() or ln.get_linestyle() in ("None", "-", "solid"):
                continue
            col = _rgb(ln.get_color())
            try:
                v = ln.get_transform().transform(ln.get_xydata())
            except Exception:
                continue
            if col is not None and len(v) > 1:
                dashes.append((v, col))

    hits = []
    for key, members in _arrows(fig).items():
        pts = np.vstack([v for _, v in members])
        head = max(members, key=lambda m: len(m[1]))[1]
        tip = head[np.argmax(np.hypot(*(head - pts[0]).T))]
        col = _rgb(members[0][0].get_edgecolor())
        if col is None:
            continue
        # the head is a triangle behind the tip, so the whole of it has to
        # clear the fill, not just the point
        near = pts[np.hypot(*(pts - tip).T) < 12.0 * fig.dpi / 72.0]
        if not len(near):
            near = tip.reshape(1, 2)
        for q, fc in fills:
            if np.abs(fc - col).max() >= 0.10:
                continue
            # contains_point, not the bounding box: a wedge's box is mostly
            # empty and would report a tip that is nowhere near its ink
            if any(q.contains_point(pt) for pt in near):
                hits.append(("HIDDEN", f"arrow at {key[:2]}",
                             "head lands in fill of its own colour"))
                break
        else:
            for v, lc in dashes:
                if np.abs(lc - col).max() >= 0.10:
                    continue
                if np.hypot(*(v - tip).T).min() < tol:
                    hits.append(("HIDDEN", f"arrow at {key[:2]}",
                                 "head lands on a rule of its own colour"))
                    break
    return hits


def _chevron_ends(fig):
    """Block arrows are polygons, not arrow patches, so they need finding on
    their own. `ae_figures.chev` draws a seven-point shape; its two ends are
    the extremes of its bounding box along the longer axis."""
    out = []
    for ax in fig.axes:
        for p in ax.patches:
            if not isinstance(p, Polygon):
                continue
            # `ae_figures.chev` is seven points, eight once closed. The wide
            # stage chevrons of Figure 13 are six, and are bands, not arrows.
            if len(p.get_xy()) != 8:
                continue
            try:
                bb = p.get_window_extent()
            except Exception:
                continue
            if max(bb.width, bb.height) * 72.0 / fig.dpi > 60.0:
                continue                       # too big to be a step arrow
            cx, cy = 0.5 * (bb.x0 + bb.x1), 0.5 * (bb.y0 + bb.y1)
            if bb.width >= bb.height:
                a, b = np.array([bb.x0, cy]), np.array([bb.x1, cy])
            else:
                a, b = np.array([cx, bb.y0]), np.array([cx, bb.y1])
            out.append((f"block arrow at ({cx:.0f}, {cy:.0f}) pt", a, b))
    return out


def _dangle_hits(fig, boxes, cards):
    """A leader line with an end that reaches neither a label nor a mark.

    The Sankey labels are pushed off their nodes and joined back by a short
    rule; drawn to the wrong side it touched the node at neither end and the
    label at neither end, and read as a stray stroke.
    """
    tol = 3.5 * fig.dpi / 72.0
    marks = [bb for _, bb, _ in boxes] + list(cards)
    for ax in fig.axes:
        for p in ax.patches:
            try:
                bb = p.get_window_extent()
            except Exception:
                continue
            if bb.width > 0.4 and bb.height > 0.4:
                marks.append(bb)
    hits = []
    for ax in fig.axes:
        for ln in ax.lines:
            if not ln.get_visible() or ln.get_linestyle() == "None":
                continue
            try:
                v = ln.get_transform().transform(ln.get_xydata())
            except Exception:
                continue
            if len(v) != 2:
                continue                       # a routed path, not a leader
            if np.hypot(*(v[1] - v[0])) > 60.0 * fig.dpi / 72.0:
                continue                       # a rule or an axis, not a leader
            # a line joined to exactly one thing is a leader that lost its
            # other end; one joined to nothing is standalone furniture, such
            # as a scale bar, and is left alone
            n = sum(any(m.x0 - tol <= e[0] <= m.x1 + tol and
                        m.y0 - tol <= e[1] <= m.y1 + tol for m in marks)
                    for e in (v[0], v[1]))
            if n == 1:
                hits.append(("DANGLE", "leader line",
                             "one end touches nothing"))
    return hits


# A matplotlib text box carries generous ascent and descent padding, so
# only the middle of it is ink. A stroke must cross that, not the padding.
INK_X, INK_Y = 0.94, 0.58


def audit(fig, stem, quiet=False):
    fig.canvas.draw()
    boxes, cards, hits = _boxes(fig), _cards(fig), []
    bands = _bands(fig)

    # a node that runs into a panel or legend card
    for d in _discs(fig):
        for c in cards:
            dx = min(d.x1, c.x1) - max(d.x0, c.x0)
            dy = min(d.y1, c.y1) - max(d.y0, c.y0)
            if dx > PAD and dy > PAD and not (
                    c.x0 <= d.x0 and d.x1 <= c.x1 and
                    c.y0 <= d.y0 and d.y1 <= c.y1):
                hits.append(("COLLIDE", "node runs into a card",
                             f"{dx:.1f}x{dy:.1f} pt"))

    for i in range(len(boxes)):
        si, bi, ti = boxes[i]
        for j in range(i + 1, len(boxes)):
            sj, bj, tj = boxes[j]
            if len(si.strip()) <= 1 and len(sj.strip()) <= 1:
                continue                      # Figure 2's per-character arcs
            if abs(ti.get_rotation()) > 1 and abs(tj.get_rotation()) > 1:
                continue      # two turned labels: the axis-aligned box lies
            dx = min(bi.x1, bj.x1) - max(bi.x0, bj.x0)
            dy = min(bi.y1, bj.y1) - max(bi.y0, bj.y0)
            if dx > PAD and dy > PAD:
                hits.append(("OVERLAP", f"{si[:34]!r} x {sj[:34]!r}",
                             f"{dx:.1f}x{dy:.1f} pt"))

    fb = fig.bbox
    for s, bb, _ in boxes:
        if bb.x0 < fb.x0 - 1 or bb.x1 > fb.x1 + 1 or \
           bb.y0 < fb.y0 - 1 or bb.y1 > fb.y1 + 1:
            hits.append(("OUTSIDE", f"{s[:40]!r}", "leaves the figure"))
            continue
        cx, cy = 0.5 * (bb.x0 + bb.x1), 0.5 * (bb.y0 + bb.y1)
        for bnd in bands:
            if bnd.x0 <= cx <= bnd.x1 and bnd.y0 <= cy <= bnd.y1:
                spill = max(bnd.x0 - bb.x0, bb.x1 - bnd.x1)
                if spill > EDGE:
                    hits.append(("OUTSIDE", f"{s[:40]!r}",
                                 f"{spill:.1f} pt past its band"))
                break
        best = None
        for c in cards:
            if c.x0 <= cx <= c.x1 and c.y0 <= cy <= c.y1:
                if best is None or (c.width * c.height) < (best.width * best.height):
                    best = c
        if best is None:
            continue
        over = max(best.x0 - bb.x0, bb.x1 - best.x1,
                   best.y0 - bb.y0, bb.y1 - best.y1)
        if over > EDGE:
            hits.append(("OUTSIDE", f"{s[:40]!r}", f"{over:.1f} pt past its card"))

    hits += _arrow_hits(fig)
    hits += _straddle_hits(fig, cards + bands)
    hits += _hidden_hits(fig)
    hits += _dangle_hits(fig, boxes, cards + bands)

    strokes = _strokes(fig)
    if len(strokes):
        for s_, bb, tx in boxes:
            if len(s_.strip()) <= 1:
                continue                     # glyphs sit on rules by design
            if tx.get_bbox_patch() is not None:
                continue                     # an opaque label masks the rule
            cx, cy = 0.5 * (bb.x0 + bb.x1), 0.5 * (bb.y0 + bb.y1)
            hw, hh_ = bb.width * INK_X / 2, bb.height * INK_Y / 2
            inside = (np.abs(strokes[:, 0] - cx) < hw) & \
                     (np.abs(strokes[:, 1] - cy) < hh_)
            if inside.sum() >= 3:
                hits.append(("CROSSED", f"{s_[:40]!r}",
                             "an arrow or connector runs through it"))

    lines = [f"    {kind:8s} {what}  [{how}]" for kind, what, how in hits]
    if quiet:
        return len(hits), lines
    if hits:
        print(f"  {stem}: {len(hits)} issue(s)")
        for line in lines:
            print(line)
    else:
        print(f"  {stem}: clean")
    return len(hits)


def main(which):
    import ae_figures as A

    results = {}
    real_emit = A.emit

    def emit_and_audit(fig, stem):
        results[stem] = audit(fig, stem, quiet=True)
        real_emit(fig, stem)

    def wrap_module(mod_name, emit_name, run):
        """Audit every figure a module writes, then let it write normally."""
        mod = __import__(mod_name)
        real = getattr(mod, emit_name)

        def hooked(fig, stem, *a, **k):
            results[stem] = audit(fig, stem, quiet=True)
            return real(fig, stem, *a, **k)

        setattr(mod, emit_name, hooked)
        try:
            run(mod)
        finally:
            setattr(mod, emit_name, real)

    def _make(m):
        import fig_extra
        m.fig3(); m.fig7(); m.fig8(); m.fig9()
        fig_extra.robustness(m.save)
        fig_extra.casestudy(m.save)
        fig_extra.policy2040(m.save)
        fig_extra.impact(m.save)

    # Makefile order: ae_figures runs last and supersedes the earlier drafts,
    # so its verdict is the one that counts for a stem written twice.
    if not which:
        wrap_module("make_figures", "save", _make)
        wrap_module("redesign_data_network_map", "emit",
                    lambda m: m.supply_and_availability())
        wrap_module("flourish_figures", "emit",
                    lambda m: m.transition_register())

    A.emit = emit_and_audit
    for key in (which or list(A.FIGS)):
        if key in A.FIGS:
            A.FIGS[key]()
    A.emit = real_emit

    # the PowerPoint figures carry their own audit of text fit and overlap
    if not which or "pptx" in which:
        import pptx_figures
        for f in pptx_figures.build()[1]:
            bad = f.audit()
            results[f.stem] = (len(bad), [f"    {b}" for b in bad])

    total = 0
    for stem in sorted(results):
        n, lines = results[stem]
        total += n
        print(f"  {stem}: {'clean' if not n else f'{n} issue(s)'}")
        for line in lines:
            print(line)
    print(f"\n{total} issue(s) total")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
