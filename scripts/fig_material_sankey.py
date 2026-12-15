#!/usr/bin/env python3
"""Material-flow Sankey for the case-study network in the second period.

    python scripts/fig_material_sankey.py [outdir ...]

Every node height and every ribbon width is read from
results/casestudy/flows_T2.csv, so the diagram is a picture of the solved
network rather than an illustration of it. Two quantities that the raw arc
table leaves implicit are made explicit, because without them the diagram does
not balance and a reader cannot see where the mass goes:

  * the second-life stock held from the first period. The o-tier emits 63,715 t
    to recycling while receiving only 15,025 t from evaluation in this period;
    the difference is stock accumulated in T1 and released when rule R5's
    minimum service period elapses. It is drawn as its own source, taken from
    results/casestudy/second_life_carryover.csv.

  * the non-target mass. 66,453 t enter recycling and 3,595 t leave as recovered
    minerals, an aggregate yield of 5.4% (results/casestudy/recovery_ratios.csv).
    The balance is casing, module hardware and process residue, and it is drawn
    rather than dropped.

Node labels carry the site name, the model's index and the tonnage, in the
convention of the transition register.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flourish_style import (DEC, ENV, GATE, INK, MUTED, NEUTRAL, SOLVE, WARN,
                            canvas, rbox, ribbon, txt)
from ae_figures import icon as fa_icon
from ae_figures import fit as _fit
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "results" / "casestudy"
OUTDIRS = [Path(a) for a in sys.argv[1:]] or [ROOT / "figures"]

TIER_COL = {"k": ENV, "h": DEC, "m": "#4f8fa8", "o": GATE, "n": SOLVE,
            "min": "#a05195", "loss": NEUTRAL, "stock": WARN}


def emit(fig, stem):
    for d in OUTDIRS:
        for sub in ("png",):
            (d / sub).mkdir(parents=True, exist_ok=True)
        fig.savefig(d / "png" / f"{stem}.png", dpi=600)
    plt.close(fig)
    print(f"  wrote png/{stem}.png")


def build():
    flows = pd.read_csv(CASE / "flows_T2.csv")
    nodes_meta = pd.read_csv(CASE / "nodes.csv").set_index("code")["site"].to_dict()
    carry = pd.read_csv(CASE / "second_life_carryover.csv")
    ratios = pd.read_csv(CASE / "recovery_ratios.csv").set_index("period").loc["T2"]

    agg = flows.groupby(["src", "dst", "src_tier", "dst_tier"],
                        dropna=False)["tonnes"].sum().reset_index()

    links = []                                   # (src_key, dst_key, tonnes)
    for _, r in agg.iterrows():
        st, dt = r.src_tier, r.dst_tier
        if dt == "g":
            continue                             # handled below, by element
        links.append((r.src, r.dst, float(r.tonnes)))

    # second-life stock released from T1
    stock = float(carry["T1_stock"].sum())
    for _, r in carry.iterrows():
        if r["T2_out"] > 0:
            links.append(("STOCK", r["node"], float(r["T2_out"])))

    # what the o-tier retains rather than releasing
    for _, r in carry.iterrows():
        if r["closing_stock"] > 0:
            links.append((r["node"], "RETAIN", float(r["closing_stock"])))
    o_in = agg[(agg.src_tier == "m") & (agg.dst_tier == "o")]
    for _, r in o_in.iterrows():
        pass
    # o1 receives modules and releases none: it is retained second life
    o_terminal = agg[(agg.dst == "o1")]["tonnes"].sum()
    if o_terminal:
        links.append(("o1", "RETAIN", float(o_terminal)))

    # modules going straight from evaluation to manufacturers
    m2g = agg[(agg.src_tier == "m") & (agg.dst_tier == "g")]
    for _, r in m2g.iterrows():
        links.append((r.src, "MODULES", float(r.tonnes)))

    # recovered minerals, aggregated across the three manufacturers
    mins = (flows[flows.dst_tier == "g"].dropna(subset=["mineral"])
            .groupby(["src", "mineral"])["tonnes"].sum().reset_index())
    for _, r in mins.iterrows():
        links.append((r.src, f"MIN_{r.mineral}", float(r.tonnes)))

    # non-target mass leaving recycling
    into_rec = float(ratios["into_recycling_t"])
    minerals_out = float(ratios["minerals_out_t"])
    residue = into_rec - minerals_out
    # Residue is assigned node by node as inflow minus that plant's own mineral
    # output, so every recycling node balances. (Allocating the aggregate yield
    # pro rata made n2 emit 279 t more than it received.)
    n_in, n_min = {}, {}
    for s, d, t in links:
        if d.startswith("n"):
            n_in[d] = n_in.get(d, 0) + t
        if s.startswith("n") and d.startswith("MIN_"):
            n_min[s] = n_min.get(s, 0) + t
    for nnode, tot in n_in.items():
        links.append((nnode, "RESIDUE", tot - n_min.get(nnode, 0.0)))
    assert abs(sum(n_in.values()) - into_rec) < 1.5
    assert abs(sum(n_in[n] - n_min.get(n, 0) for n in n_in) - residue) < 1.5

    return links, nodes_meta, stock, residue, ratios


def draw():
    links, site, stock, residue, ratios = build()

    # ---- the reference composition is landscape at the text width
    FW, FH, XL, YL = 6.5, 4.0, (-18.5, 121.5), (0.0, 100.0)
    U = (XL[1] - XL[0]) / (FW * 10.0)      # data units per canvas unit (x)

    COLX = {0: 1.0, 1: 19.6, 2: 38.2, 3: 56.8, 4: 75.4, 5: 94.0}
    BW = 2.3

    import re as _re

    def _mathify(lab):
        """Render a trailing node symbol, e.g. "(m5)", as maths italic."""
        return _re.sub(r"\(([a-z])(\d+)\)",
                       lambda m: f"($\\mathit{{{m.group(1)}}}_{{{m.group(2)}}}$)",
                       lab)

    col_of, colour_of, label_of = {}, {}, {}

    def reg(key, col, colour, label):
        label = _mathify(label)
        col_of[key] = col
        colour_of[key] = colour
        label_of[key] = label

    for k in sorted({s for s, d, t in links if s.startswith("k")}):
        reg(k, 0, TIER_COL["k"], f"{site[k]} ({k})")
    for h in sorted({d for s, d, t in links if d.startswith("h")}):
        reg(h, 1, TIER_COL["h"], f"{site[h]} ({h})")
    for m in sorted({s for s, d, t in links if s.startswith("m")}):
        reg(m, 2, TIER_COL["m"], f"{site[m]} ({m})")
    reg("STOCK", 2, TIER_COL["stock"], "second-life stock\nheld from $T_1$")
    for o in sorted({d for s, d, t in links if d.startswith("o")}
                    | {s for s, d, t in links if s.startswith("o")}):
        reg(o, 3, TIER_COL["o"], f"{site[o]} ({o})")
    reg("MODULES", 3, TIER_COL["m"], "reused modules")
    for n in sorted({d for s, d, t in links if d.startswith("n")}):
        reg(n, 4, TIER_COL["n"], f"{site[n]} ({n})")
    reg("RETAIN", 4, TIER_COL["o"], "retained in 2nd life")
    for el in ("Ni", "Co", "Mn", "Li", "Cu"):
        reg(f"MIN_{el}", 5, TIER_COL["min"], el)
    reg("RESIDUE", 5, TIER_COL["loss"], "non-target \u0026 residue")

    # node totals
    out_t, in_t = {}, {}
    for s_, d_, t_ in links:
        out_t[s_] = out_t.get(s_, 0) + t_
        in_t[d_] = in_t.get(d_, 0) + t_
    size = {k: max(out_t.get(k, 0), in_t.get(k, 0)) for k in col_of}

    cols = {}
    for k, c in col_of.items():
        cols.setdefault(c, []).append(k)
    cols[0].sort(key=lambda k: -size[k])

    TOP, BOT = 79.5, 10.0
    SCALE = (TOP - BOT - 8.0) / max(
        sum(size[k] for k in v) for v in cols.values())

    def place(keys):
        """Stack a column top-down and return {key: (y0, height)}."""
        tot = sum(size[k] for k in keys) * SCALE
        gap = ((TOP - BOT - tot) / max(len(keys) - 1, 1)) if len(keys) > 1 else 0
        gap = min(gap, 4.0)
        span = tot + gap * (len(keys) - 1)
        y = TOP - (TOP - BOT - span) / 2
        out = {}
        for k in keys:
            h = size[k] * SCALE
            out[k] = (y - h, h)
            y -= h + gap
        return out

    # Order each column by the barycentre of the nodes feeding it, the standard
    # Sankey heuristic: it cannot remove every crossing but it removes most.
    ypos = place(cols[0])
    for c in range(1, 6):
        keys = cols[c]

        def bary(k):
            num = den = 0.0
            for s_, d_, t_ in links:
                if d_ == k and s_ in ypos:
                    y0, h = ypos[s_]
                    num += (y0 + h / 2) * t_
                    den += t_
            return -(num / den) if den else 0.0

        keys.sort(key=bary)
        ypos.update(place(keys))

    fig = plt.figure(figsize=(FW, FH))
    ax = canvas(fig.add_subplot(111), xlim=XL, ylim=YL)
    fig.subplots_adjust(0, 0, 1, 1)

    cursor_out = {k: ypos[k][0] + ypos[k][1] for k in ypos}
    cursor_in = {k: ypos[k][0] + ypos[k][1] for k in ypos}
    for s_, d_, t_ in sorted(links, key=lambda r: -r[2]):
        w = t_ * SCALE
        x0 = COLX[col_of[s_]] + BW
        x1 = COLX[col_of[d_]]
        cursor_out[s_] -= w
        cursor_in[d_] -= w
        ribbon(ax, x0, cursor_out[s_] + w / 2, x1, cursor_in[d_] + w / 2, w,
               fc=colour_of[s_], alpha=0.34, z=2)

    # Label anchors: a two-line label needs room, so within each column the
    # anchors are spread apart top-down while staying near their node.
    LBL_MIN = 5.7
    ylab = {k: ypos[k][0] + ypos[k][1] / 2 for k in ypos}
    for c in range(6):
        keys = sorted(cols[c], key=lambda k: -ylab[k])
        for i in range(1, len(keys)):
            a, b = keys[i - 1], keys[i]
            if ylab[a] - ylab[b] < LBL_MIN:
                ylab[b] = ylab[a] - LBL_MIN
        for i in range(len(keys) - 2, -1, -1):        # keep inside the band
            a, b = keys[i], keys[i + 1]
            if ylab[a] - ylab[b] < LBL_MIN:
                ylab[a] = ylab[b] + LBL_MIN
        lo = min(ylab[k] for k in keys)
        if lo < BOT + 1.0:
            for k in keys:
                ylab[k] += BOT + 1.0 - lo

    import matplotlib.patheffects as pe
    n_before = len(ax.texts)
    for k, (y0, h) in ypos.items():
        x = COLX[col_of[k]]
        if not k.startswith("MIN_"):
            rbox(ax, x, y0, BW, h, fc=colour_of[k], r=0.3, z=5)
        lab = f"{label_of[k]}\n{size[k]:,.0f} t"
        yl = ylab[k]
        if k.startswith("MIN_"):
            ax.plot(x + BW / 2 + 1.0, y0 + h / 2, marker="o", markersize=4.6,
                    color=colour_of[k], zorder=7)
            txt(ax, x + BW + 3.4, y0 + h / 2, label_of[k], fs=7.0, ha="left",
                z=7)
            txt(ax, x + BW + 11.0, y0 + h / 2, f"{size[k]:,.0f} t", fs=7.0,
                ha="left", z=7)
            continue
        if abs(yl - (y0 + h / 2)) > 0.35:             # leader to its node
            # on the side the label is on, and touching both ends: drawn
            # always to the right it pointed away from a column-0 label and
            # reached neither the node nor the text.
            if col_of[k] == 0:
                xa, xb = x, x - 1.50
            else:
                xa, xb = x + BW, x + BW + 1.10
            ax.plot([xa, xb], [y0 + h / 2, yl], color=colour_of[k], lw=0.7,
                    zorder=6, solid_capstyle="round")
        if col_of[k] == 0:
            txt(ax, x - 1.5, yl, lab, fs=6.4, ha="right", z=6, ls=1.24)
        elif k == "STOCK":
            # Revision 1 (Reviewer 4): the stock source is the figure's point,
            # so it is labelled larger and in bold
            txt(ax, x + BW + 1.1, yl, lab, fs=7.6, w="bold", ha="left", z=6,
                ls=1.24, c=colour_of[k])
        else:
            txt(ax, x + BW + 1.1, yl, lab, fs=6.4, ha="left", z=6, ls=1.24)

    for tx in ax.texts[n_before:]:            # legible over ribbons
        tx.set_path_effects([pe.withStroke(linewidth=2.2, foreground="white")])

    def card(x, y, w, h, fc, ec, z=1, r=1.1):
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
            mutation_aspect=((YL[1] - YL[0]) / FH) / ((XL[1] - XL[0]) / FW),
            fc=fc, ec=ec, lw=0.9, zorder=z))

    # ---- column headers
    heads = [(0, "Demand zones", "($k$)", "car-side", TIER_COL["k"], "#e3eefa"),
             (1, "Collection", "($h$)", "truck", TIER_COL["h"], "#ece6f6"),
             (2, "Evaluation", "($m$)", "warehouse", TIER_COL["m"], "#e0eef3"),
             (3, "Second life", "($o$)", "battery-three-quarters", "#c7861b",
              "#fdf0dc"),
             (4, "Recycling", "($n$)", "recycle", TIER_COL["n"], "#e4f2e9"),
             (5, "Outputs", "", "chart-column", "#5d6d7e", "#eef1f4")]
    HW = 17.0
    for c, name, idx, ic, col, fc in heads:
        xc = COLX[c] + BW / 2
        card(xc - HW / 2, 86.5, HW, 12.0, fc, col + "66")
        fa_icon(ax, xc, 95.0, ic, fs=15, c=col)
        fs_h = _fit(name, 8.0, (HW - 2.2) / U, "bold")
        txt(ax, xc, 91.0, name, fs=fs_h, w="bold", c=col)
        if idx:
            txt(ax, xc, 88.3, idx, fs=7.2, c=col)

    # ---- recovered-minerals group
    mk = [k for k in ypos if k.startswith("MIN_")]
    y_lo = min(ypos[k][0] for k in mk) - 2.2
    y_hi = max(ypos[k][0] + ypos[k][1] for k in mk) + 5.2
    card(COLX[5] - 1.0, y_lo, 26.0, y_hi - y_lo, "#f7f9fb", "#c9d3de")
    fa_icon(ax, COLX[5] + 1.8, y_hi - 2.5, "mountain", fs=11, c="#6b7f96")
    txt(ax, COLX[5] + 4.2, y_hi - 2.5, "Recovered minerals", fs=7.4, w="bold",
        ha="left", c=INK)

    # ---- residue marker
    if "RESIDUE" in ypos:
        fa_icon(ax, COLX[5] + BW + 7.4, ylab["RESIDUE"] + 5.4, "mountain",
                fs=12, c="#6b7f96")

    # ---- footer
    card(XL[0] + 1.5, 0.8, (XL[1] - XL[0]) - 3.0, 5.6, "#eef3f9", "#c3d3e6")
    txt(ax, (XL[0] + XL[1]) / 2, 3.6,
        f"Aggregate ratio {float(ratios['aggregate_yield']):.1%}"
        f"   \u00b7   {float(ratios['into_recycling_t']):,.0f} t into recycling"
        f"   \u00b7   {float(ratios['minerals_out_t']):,.0f} t of minerals "
        f"recovered",
        fs=8.4, style="italic", c="#2b4a6f")

    emit(fig, "material_flow_sankey")


if __name__ == "__main__":
    print("material-flow Sankey ->", ", ".join(str(d) for d in OUTDIRS))
    draw()
