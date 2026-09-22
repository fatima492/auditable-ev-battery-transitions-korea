#!/usr/bin/env python3
"""Redesigned data figures, the instance network, and the case-study map.

    python scripts/redesign_data_network_map.py [outdir ...]

Figure 5  transition_register        (bar panel + partition panel)
Figure 6  supply_and_availability    (EOL series + active set by tier)
Figure 7  instance_network           (complete tier couplings drawn explicitly)
Figure 12 korea_network_map          (new: geography of the case study)

Figures 5 and 6 read the same CSVs the manuscript tables are typeset from, so
figure and table cannot disagree. Figure 7 draws every arc the flow programme
of Eq. (8) carries, rather than summarising a complete coupling as one arrow.
The map uses KOSTAT administrative boundaries and places facilities at the
centroid of the host city named in the published data; no site-level
coordinate is invented, and none is implied.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parent))
from redesign_style import (ARW, DEC, DEC_E, ENV, ENV_E, GATE, GATE_E, INK,
                            MUTED, NEUTRAL, NEUTRAL_E, RULE, SOLVE, SOLVE_E,
                            TIER, WARN, arr, canvas, path, rbox, txt)

ROOT = Path(__file__).resolve().parents[1]
REPORTED = ROOT / "data" / "reported"
RESULTS = ROOT / "results"
GEO = ROOT / "data" / "geo" / "skorea_provinces_2018.geojson"

OUTDIRS = [Path(a) for a in sys.argv[1:]] or [ROOT / "figures"]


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
# Figure 5 -- the transition register
# ===========================================================================
def transition_register():
    rc = pd.read_csv(REPORTED / "table_register_classes.csv")
    order = ["structural", "eligibility", "routing", "flow"]
    rc = rc.set_index("change_class").loc[order].reset_index()

    fig = plt.figure(figsize=(7.0, 3.15))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.22], wspace=0.16)
    a = fig.add_subplot(gs[0])
    b = canvas(fig.add_subplot(gs[1]), ylim=(0, 100))

    # ---------------- (a) counts by class and disposition
    y = np.arange(len(rc))[::-1]
    hh = 0.24
    series = [("activated", "#2f6fb5", "Activated"),
              ("deactivated", "#d9a13b", "Deactivated"),
              ("retained", "#7fae8c", "Retained")]
    for i, (col, c, lbl) in enumerate(series):
        off = (1 - i) * hh
        a.barh(y + off, rc[col], hh, color=c, label=lbl, edgecolor="white",
               linewidth=0.5)
        for yi, v in zip(y + off, rc[col]):
            if v:
                a.text(v + 0.45, yi, str(int(v)), va="center", ha="left",
                       fontsize=6.4, color="#2b3440")
    a.set_yticks(y)
    a.set_yticklabels([c.upper() for c in rc.change_class], fontsize=6.8)
    a.set_xlabel("register entries", fontsize=7.2)
    a.set_xlim(0, 33)
    a.tick_params(axis="x", labelsize=6.8)
    a.grid(axis="y", visible=False)
    a.set_title("(a) Transition classes, $T_1 \\rightarrow T_2$", loc="left",
                weight="bold", fontsize=8.0)
    a.legend(frameon=False, fontsize=6.4, ncol=3, loc="lower center",
             bbox_to_anchor=(0.5, -0.26), columnspacing=1.1, handlelength=1.0)

    # ---------------- (b) what a raw difference cannot say
    txt(b, 0, 97.5, "(b) What a raw arc difference reports", fs=8.0, w="bold",
        ha="left", va="center")

    rbox(b, 8, 82.0, 84, 10.0, fc=NEUTRAL, ec=NEUTRAL_E, lw=0.9)
    txt(b, 50, 88.6, "Raw solution difference", fs=7.1, w="bold")
    txt(b, 50, 84.9, "11 activations   \u00b7   7 deactivations", fs=6.5,
        c=MUTED)
    arr(b, (50, 81.6), (50, 76.0), c=ARW, lw=1.0, ms=8.5)
    txt(b, 52.5, 78.8, "partitions into", fs=6.2, style="italic", c=MUTED,
        ha="left")

    cards = [
        (2.0, 58.5, "#dbe7f3", "#2f6fb5", "STRUCTURAL", "5",
         "a facility opened\nunder R1 / R4 / R6"),
        (51.0, 58.5, GATE, GATE_E, "ELIGIBILITY", "4",
         "R5 period elapsed;\nno facility opened"),
        (2.0, 39.0, DEC, DEC_E, "ROUTING", "2",
         "endpoints active;\nflow reallocated"),
        (51.0, 39.0, SOLVE, SOLVE_E, "FLOW", "29 retained",
         "4 at identical tonnage\n(binding Li demand)"),
    ]
    for x, yc, fc, ec, name, cnt, sub in cards:
        rbox(b, x, yc, 47.0, 16.5, fc=fc, ec=ec, lw=0.9)
        txt(b, x + 3.0, yc + 12.4, name, fs=6.9, w="bold", c=ec, ha="left")
        txt(b, x + 44.0, yc + 12.4, cnt, fs=6.9, w="bold", c=INK, ha="right")
        txt(b, x + 3.0, yc + 5.6, sub, fs=6.1, c=MUTED, ha="left")

    rbox(b, 2.0, 18.0, 96.0, 16.0, fc="#ffffff", ec=WARN, lw=0.9)
    txt(b, 50, 29.6, "the four arcs the difference misreports", fs=6.3,
        style="italic", c=WARN)
    txt(b, 50, 25.4, "$o_2\\!\\rightarrow\\! n_3$,   $o_3\\!\\rightarrow\\! n_2$,"
        "   $o_3\\!\\rightarrow\\! n_3$,   $o_4\\!\\rightarrow\\! n_4$", fs=6.8)
    txt(b, 50, 21.0, "600  \u00b7  34,348  \u00b7  945  \u00b7  27,822 t "
        "reclassified", fs=6.4, c=INK)

    txt(b, 50, 10.0, "Totals agree with the difference;", fs=6.9, w="bold",
        c=INK)
    txt(b, 50, 5.0, "the classification does not.", fs=6.9, w="bold", c=WARN)

    fig.tight_layout()
    emit(fig, "transition_register")


# ===========================================================================
# Figure 6 -- supply, and the availability the rules derive from it
# ===========================================================================
def _tier_counts():
    """|A_t| by tier, recomputed from the rule engine (not from a table)."""
    sys.path.insert(0, str(ROOT / "src"))
    from devbrsc import rules as R
    rows = []
    for a in R.run_rules():
        c = {"BCC": 0, "BEC": 0, "BRP": 0, "SL": 0, "MKT": 0}
        for tup in a.tuples:
            c[tup[0]] += 1
        c["period"], c["total"] = a.period, a.size()
        rows.append(c)
    return pd.DataFrame(rows)


def supply_and_availability():
    fig = plt.figure(figsize=(7.0, 3.05))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.14, 1.0], wspace=0.24)
    a, b = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])

    # ---------------- (a) end-of-life supply
    f = pd.read_csv(RESULTS / "casestudy" / "eol_forecast.csv")
    f = f[f.year.between(2018, 2036)]
    obs, proj = f[f.observed_inflow], f[~f.observed_inflow]
    a.bar(obs.year, obs.eol_tonnes_total / 1e3, 0.78, color="#2f6fb5",
          label="observed cohorts, retired to 2025")
    a.bar(proj.year, proj.eol_tonnes_total / 1e3, 0.78, color="#a9c4e0",
          label="observed cohorts, later retirements")
    cut = obs.year.max() + 0.5
    a.axvline(cut, color=WARN, lw=1.0, ls=(0, (4, 3)))
    a.annotate("registration series ends here;\nno post-2025 sales included",
               xy=(cut - 0.15, 15.5), xytext=(2018.2, 24.0), fontsize=6.0,
               color=WARN, ha="left", va="center",
               arrowprops=dict(arrowstyle="-|>", color=WARN, lw=0.9,
                               mutation_scale=9))
    a.set_xticks(range(2018, 2037, 3))
    a.set_xlabel("year", fontsize=7.2)
    a.set_ylabel("end-of-life batteries (kt)", fontsize=7.2)
    a.tick_params(labelsize=6.8)
    a.set_title("(a) Supply derived from the registration series", loc="left",
                weight="bold", fontsize=8.0)
    a.legend(frameon=False, fontsize=6.2, loc="upper left")
    a.grid(axis="x", visible=False)
    a.text(0.985, 0.03, "cohort\u2013survival model, Eq. (14)",
           transform=a.transAxes, ha="right", fontsize=6.0, style="italic",
           color=MUTED)

    # ---------------- (b) the active set by tier
    tc = _tier_counts()
    x = np.arange(len(tc))
    tiers = [("MKT", "market", "#c9d1d9"), ("SL", "second life", "#f0d3a0"),
             ("BRP", "recycling", "#a8cdb0"), ("BEC", "evaluation", "#b9c9dd"),
             ("BCC", "collection", "#8e7cb8")]
    bottom = np.zeros(len(tc))
    for key, lbl, col in tiers:
        b.bar(x, tc[key], 0.60, bottom=bottom, label=lbl, color=col,
              edgecolor="white", lw=0.6)
        for xi, (v, bo) in enumerate(zip(tc[key], bottom)):
            if v:
                b.text(xi, bo + v / 2, str(int(v)), ha="center", va="center",
                       fontsize=6.0, color="#2b3440")
        bottom = bottom + tc[key].to_numpy()
    for xi, tot in zip(x, tc.total):
        b.annotate(f"$|A_t|={tot}$", (xi, tot), textcoords="offset points",
                   xytext=(0, 4.5), ha="center", fontsize=6.8, weight="bold",
                   color="#4a3a70")
    for xi in range(1, len(tc)):
        d = int(tc.total.iloc[xi] - tc.total.iloc[xi - 1])
        col = "#2e7d32" if d > 0 else WARN
        b.annotate(f"{d:+d}", ((xi - 0.5), 2.7), ha="center", va="center",
                   fontsize=6.4, weight="bold", color=col)
        # the bars are 0.60 wide, so the gap runs from xi-0.70 to xi-0.30
        b.annotate("", xy=(xi - 0.34, 2.0), xytext=(xi - 0.66, 2.0),
                   arrowprops=dict(arrowstyle="-|>", color=col, lw=0.9,
                                   mutation_scale=8))
    # the note and its arrow are set separately: `annotate` would have hung
    # the arrow off the middle of the text block, which put it down the middle
    # of the bar. It runs down the right margin and turns in below the |A_t|
    # label, and ends on the bar rather than beside it.
    b.text(3.62, 21.2, "R3 withdraws three sites,\nR5 withdraws second life",
           fontsize=6.0, color=WARN, ha="right", va="bottom")
    b.annotate("", xy=(3.32, 9.30), xytext=(3.56, 20.5),
               arrowprops=dict(arrowstyle="-|>", color=WARN, lw=0.95,
                               mutation_scale=9, shrinkA=0, shrinkB=0,
                               connectionstyle="angle,angleA=-90,angleB=180,"
                                               "rad=2.5"))
    b.set_xlim(-0.55, 3.70)
    b.set_ylim(0, 25.5)
    b.set_xticks(x)
    b.set_xticklabels([f"$t_{i+1}$" for i in x])
    b.set_ylabel("tuples available", fontsize=7.2)
    b.tick_params(labelsize=6.8)
    b.set_title("(b) The active set $A_t$, by tier", loc="left",
                weight="bold", fontsize=8.0)
    b.legend(frameon=False, fontsize=6.1, ncol=3, loc="lower center",
             bbox_to_anchor=(0.5, -0.30), columnspacing=1.0, handlelength=1.1)
    b.grid(axis="x", visible=False)

    fig.tight_layout()
    emit(fig, "supply_and_availability")


# ===========================================================================
# Figure 7 -- the instance network, every tier coupling drawn
# ===========================================================================
def instance_network():
    fig = plt.figure(figsize=(6.9, 4.15))
    ax = canvas(fig.add_subplot(111), xlim=(0, 100), ylim=(-14, 100))

    NW, NH = 15.0, 12.5          # node box
    COLS = {"k": 5.0, "h": 25.0, "m": 45.0, "on": 63.5, "q": 84.0}

    # node registry: key -> (x, y, tier, title, detail)
    N = {
        "k1": (COLS["k"], 55.0, "k", "$k_1$  urban", None),
        "k2": (COLS["k"], 22.0, "k", "$k_2$  suburban", None),
        "h1": (COLS["h"], 55.0, "h", "$h_1$", "$e_1$: 60 t   $e_2$: 100 t"),
        "h2": (COLS["h"], 22.0, "h", "$h_2$", "$e_1$: 60 t   $e_2$: 100 t"),
        "m1": (COLS["m"], 55.0, "m", "$m_1$", "100 t"),
        "m2": (COLS["m"], 22.0, "m", "$m_2$", "80 t"),
        "o1": (COLS["on"], 80.0, "o", "$o_1$  second-life", "50 t"),
        "n1": (COLS["on"], 52.0, "n", "$n_1$", "$w_1/w_2$   120 t"),
        "n2": (COLS["on"], 22.0, "n", "$n_2$", "$w_1/w_2$   100 t"),
        "q1": (COLS["q"], 55.0, "q", "$q_1$",
               "$\\vartheta \\in \\{.7,.8,.9\\}$"),
        "q2": (COLS["q"], 22.0, "q", "$q_2$",
               "$\\vartheta \\in \\{.7,.8,.9\\}$"),
    }
    W = {"h1": 19.0, "h2": 19.0, "o1": 18.0, "n1": 17.0, "n2": 17.0,
         "q1": 16.0, "q2": 16.0}

    def geom(k):
        x, y, *_ = N[k]
        w = W.get(k, NW)
        return x, y, w, NH

    # ---- complete couplings between adjacent tiers, drawn arc by arc
    couplings = [(["k1", "k2"], ["h1", "h2"]),
                 (["h1", "h2"], ["m1", "m2"]),
                 (["m1", "m2"], ["o1", "n1", "n2"]),
                 (["n1", "n2"], ["q1", "q2"])]
    for srcs, dsts in couplings:
        for s in srcs:
            xs, ys, ws, hs = geom(s)
            for d in dsts:
                xd, yd, wd, hd = geom(d)
                arr(ax, (xs + ws, ys + hs / 2), (xd, yd + hd / 2),
                    c="#9aa7b4", lw=0.65, ms=6.0, z=2)

    # ---- the one arc that is not part of a complete coupling
    xo, yo, wo, ho = geom("o1")
    for d, fx, rad in (("n1", 0.36, 0.0), ("n2", 0.64, -0.18)):
        xd, yd, wd, hd = geom(d)
        arr(ax, (xo + wo * fx, yo), (xd + wd * 0.5, yd + hd),
            c=GATE_E, lw=1.15, ms=8.0, ls=(0, (3.0, 2.0)), z=3, rad=rad)
    txt(ax, COLS["on"] - 1.5, 69.0, "R5 gate", fs=6.4, w="bold", c=GATE_E,
        ha="right")

    # ---- nodes
    for k, (x, y, tier, title, detail) in N.items():
        w = W.get(k, NW)
        rbox(ax, x, y, w, NH, fc=TIER[tier] + "55", ec=RULE, lw=0.9, z=5)
        if detail:
            txt(ax, x + w / 2, y + NH * 0.66, title, fs=7.0, w="bold", z=6)
            txt(ax, x + w / 2, y + NH * 0.27, detail, fs=5.9, c=MUTED, z=6)
        else:
            txt(ax, x + w / 2, y + NH / 2, title, fs=7.0, w="bold", z=6)

    txt(ax, COLS["m"] + NW / 2, 12.5,
        "the evaluation tier routes by state of health", fs=6.0,
        style="italic", c=MUTED)

    # ---- tier legend along the foot
    foot = [(COLS["k"] + NW / 2, "demand zones", "volume source"),
            (COLS["h"] + 19.0 / 2, "collection", "capacity level $e$"),
            (COLS["m"] + NW / 2, "evaluation", "open / closed"),
            (COLS["on"] + 18.0 / 2, "second-life\nand recycling",
             "site + technology $w$"),
            (COLS["q"] + 16.0 / 2, "mineral markets",
             "service level $\\vartheta$")]
    ax.plot([2, 98], [2.0, 2.0], color=NEUTRAL_E, lw=0.7, zorder=1)
    for cx, name, dec in foot:
        txt(ax, cx, -2.0, name, fs=6.6, w="bold")
        txt(ax, cx, -8.6 if "\n" in name else -6.4, dec, fs=5.8,
            style="italic", c=MUTED)

    # ---- legend
    ax.legend(handles=[
        Line2D([], [], color="#9aa7b4", lw=0.8,
               label="every source reaches every target in the next tier"),
        Line2D([], [], color=GATE_E, lw=1.2, ls=(0, (3, 2)),
               label="R5-gated return, absent from $A_{t_1}$")],
        frameon=False, fontsize=6.2, loc="upper left",
        bbox_to_anchor=(-0.015, 1.045), handlelength=2.2, ncol=2,
        columnspacing=1.4)

    emit(fig, "instance_network")


# ===========================================================================
# Figure 12 -- geography of the case-study network
# ===========================================================================
ZONE_TO_REGIONS = {
    "k1": ["Seoul", "Incheon"], "k2": ["Gyeonggi"], "k3": ["Gangwon"],
    "k4": ["Chungnam"], "k5": ["Chungbuk"], "k6": ["Gyeongsangbuk"],
    "k7": ["Gyeongsangnam"], "k8": ["Jeollanam"], "k9": ["Jeollabuk"],
    "k10": ["Busan", "Ulsan"],
}
ENG2REG = {
    "Seoul": "Seoul", "Busan": "Busan", "Daegu": "Daegu", "Incheon": "Incheon",
    "Gwangju": "Gwangju", "Daejeon": "Daejeon", "Ulsan": "Ulsan",
    "Sejongsi": "Sejong", "Gyeonggi-do": "Gyeonggi", "Gangwon-do": "Gangwon",
    "Chungcheongbuk-do": "Chungbuk", "Chungcheongnam-do": "Chungnam",
    "Jeollabuk-do": "Jeollabuk", "Jeollanam-do": "Jeollanam",
    "Gyeongsangbuk-do": "Gyeongsangbuk", "Gyeongsangnam-do": "Gyeongsangnam",
    "Jeju-do": "Jeju",
}
# Host cities named in the published data. Coordinates are the city centroid,
# not a site address: the archive records host cities only.
CITY = {
    "Seoul": (126.9780, 37.5665), "Incheon": (126.7052, 37.4563),
    "Suwon": (127.0286, 37.2636), "Sejong": (127.2890, 36.4800),
    "Daejeon": (127.3845, 36.3504), "Chuncheon": (127.7300, 37.8813),
    "Daegu": (128.6014, 35.8714), "Jeonju": (127.1480, 35.8242),
    "Gwangju": (126.8526, 35.1595), "Changwon": (128.6811, 35.2280),
    "Busan": (129.0756, 35.1796),
}
HOSTS = {           # city -> (tier, code) pairs, from results/casestudy/nodes.csv
    "Suwon": [("h", "$h_1$")],
    "Sejong": [("h", "$h_2$"), ("m", "$m_2$")],
    "Daegu": [("h", "$h_3$"), ("m", "$m_5$"), ("o", "$o_4$"), ("n", "$n_4$")],
    "Jeonju": [("h", "$h_4$")],
    "Gwangju": [("h", "$h_5$")],
    "Changwon": [("h", "$h_6$"), ("m", "$m_4$"), ("n", "$n_3$")],
    "Seoul": [("m", "$m_1$"), ("o", "$o_1$")],
    "Chuncheon": [("m", "$m_3$"), ("n", "$n_1$")],
    "Daejeon": [("o", "$o_3$"), ("n", "$n_2$")],
    "Busan": [("o", "$o_2$")],
}
LABEL_OFFSET = {    # hand-set so labels never sit on a marker or a boundary
    "Seoul": (-1.75, 0.40, "right"), "Suwon": (-1.60, -0.55, "right"),
    "Chuncheon": (1.05, 0.50, "left"), "Sejong": (-1.35, 0.05, "right"),
    "Daejeon": (-1.15, -0.05, "right"), "Jeonju": (-1.25, -0.15, "right"),
    "Gwangju": (-1.45, -0.40, "right"), "Daegu": (1.15, 0.55, "left"),
    "Changwon": (-0.35, -1.45, "center"), "Busan": (1.05, -0.30, "left"),
}
LABEL_SCALE = 42_000.0    # metres per unit of LABEL_OFFSET (EPSG:5179)
# Sejong and Daejeon lie ~16 km apart, so their marker rows would overlap.
# Each row is displaced for legibility and tied back to the true city
# location (small dot) by a thin connector; geography is not altered.
MARKER_SHIFT = {"Sejong": (0.0, 0.34), "Daejeon": (0.10, -0.36)}


def korea_map():
    import geopandas as gpd

    g = gpd.read_file(GEO)
    g["region"] = g.name_eng.map(ENG2REG)
    cov = pd.read_csv(RESULTS / "casestudy" / "demand_zone_coverage.csv")

    reg2zone, reg2share = {}, {}
    for _, r in cov[cov.mapped].iterrows():
        for reg in ZONE_TO_REGIONS[r.zone]:
            reg2zone[reg] = r.zone
            reg2share[reg] = r.share_pct
    g["zone"] = g.region.map(reg2zone)
    g["share"] = g.region.map(reg2share)
    g["mapped"] = g.zone.notna()

    g = g.to_crs(epsg=5179)
    # 200 m tolerance: invisible at journal print scale, keeps the file light
    g["geometry"] = g.geometry.simplify(200)
    zones = g[g.mapped].dissolve(by="zone",
                                 aggfunc={"share": "first"}).reset_index()
    miss = g[~g.mapped]
    missing_names = list(cov[~cov.mapped].site)

    cities = gpd.GeoDataFrame(
        {"city": list(CITY)},
        geometry=gpd.points_from_xy([CITY[c][0] for c in CITY],
                                    [CITY[c][1] for c in CITY]),
        crs="EPSG:4326").to_crs(epsg=5179)
    cxy = {r.city: (r.geometry.x, r.geometry.y) for _, r in cities.iterrows()}

    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 5.2),
                               gridspec_kw={"wspace": 0.04})

    # ---------------- (a) demand-zone coverage
    cmap = plt.get_cmap("Blues")
    vmax = float(zones.share.max())
    # white zone boundaries keep adjacent dark zones (k1, k2) distinguishable
    zones.plot(ax=a, column="share", cmap=cmap, vmin=0, vmax=vmax,
               edgecolor="white", linewidth=0.9)
    miss.plot(ax=a, facecolor="#f2d5d0", edgecolor=WARN, linewidth=0.7,
              hatch="////")
    g.dissolve().boundary.plot(ax=a, color="#33414f", linewidth=0.7)

    # small or crowded zones are labelled in the sea with a leader line
    K_OFF = {"k1": (-2.05, 1.05), "k10": (1.35, -0.55)}
    K_NUDGE = {"k2": (0.25, 0.10)}
    for _, r in zones.iterrows():
        p = r.geometry.representative_point()
        lab = f"$k_{{{r.zone[1:]}}}$"
        if r.zone in K_OFF:
            dx, dy = K_OFF[r.zone]
            a.annotate(lab, (p.x, p.y), xytext=(p.x + dx * LABEL_SCALE,
                                                p.y + dy * LABEL_SCALE),
                       ha="center", va="center", fontsize=7.6, weight="bold",
                       color="#12314f",
                       arrowprops=dict(arrowstyle="-", lw=0.6, color="#33414f",
                                       shrinkA=0, shrinkB=1.5,
                                       path_effects=[pe.withStroke(
                                           linewidth=1.8, foreground="white")]))
            a.plot(p.x, p.y, marker="o", markersize=2.6, markerfacecolor="white",
                   markeredgecolor="#12314f", markeredgewidth=0.6, zorder=6)
        else:
            dx, dy = K_NUDGE.get(r.zone, (0.0, 0.0))
            a.text(p.x + dx * LABEL_SCALE, p.y + dy * LABEL_SCALE, lab,
                   ha="center", va="center", fontsize=7.6, weight="bold",
                   color="white" if r.share > 0.55 * vmax else "#12314f")

    a.set_title("(a) Demand-zone coverage of the EV fleet",
                loc="left", weight="bold", fontsize=9.0)

    cax = a.inset_axes([0.60, 0.17, 0.34, 0.03])
    sm = plt.cm.ScalarMappable(cmap=cmap,
                               norm=plt.Normalize(vmin=0, vmax=vmax))
    cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
    cax.set_title("share of national EV fleet (%)", fontsize=6.6, pad=3)
    cb.ax.tick_params(labelsize=5.3, length=2, width=0.4)
    cb.outline.set_linewidth(0.4)

    a.legend(handles=[Rectangle((0, 0), 1, 1, facecolor="#f2d5d0",
                                edgecolor=WARN, hatch="////", linewidth=0.7,
                                label="outside the source model's zones:\n"
                                      + ", ".join(missing_names)
                                      + "\n(17.5% of the national fleet)")],
             frameon=False, fontsize=6.6, loc="upper center",
             bbox_to_anchor=(0.5, 0.02), handlelength=1.6, handleheight=1.6)

    # ---------------- (b) candidate facility host cities
    g.plot(ax=b, facecolor="#f4f6f8", edgecolor="#9aa7b4", linewidth=0.4)
    g.dissolve().boundary.plot(ax=b, color="#33414f", linewidth=0.7)

    tier_lbl = {"h": "collection (BCC)", "m": "evaluation (BEC)",
                "o": "second-life market", "n": "recycling plant (BRP)"}
    mk = {"h": "s", "m": "^", "o": "D", "n": "o"}
    for city, entries in HOSTS.items():
        x, y = cxy[city]
        n = len(entries)
        span = 13_000.0
        sx, sy = MARKER_SHIFT.get(city, (0.0, 0.0))
        mx, my = x + sx * LABEL_SCALE, y + sy * LABEL_SCALE
        if (sx, sy) != (0.0, 0.0):
            b.plot([x, mx], [y, my], color="#5b6b7a", lw=0.45, zorder=4)
            b.plot(x, y, marker="o", markersize=1.8, color=INK, zorder=6)
        for i, (tier, code) in enumerate(entries):
            b.plot(mx + (i - (n - 1) / 2) * span, my, marker=mk[tier],
                   markersize=5.6, markerfacecolor=TIER[tier],
                   markeredgecolor="#33414f", markeredgewidth=0.45,
                   linestyle="none", zorder=5)
        dx, dy, ha = LABEL_OFFSET[city]
        codes = " ".join(c for _, c in entries)
        b.annotate(f"{city}\n{codes}", (mx, my),
                   xytext=(mx + dx * LABEL_SCALE, my + dy * LABEL_SCALE),
                   ha=ha, va="center", fontsize=6.5, color=INK,
                   linespacing=1.3, zorder=6,
                   arrowprops=dict(arrowstyle="-", lw=0.45, color="#5b6b7a",
                                   shrinkA=1.5, shrinkB=5.0),
                   bbox=dict(facecolor="white", alpha=0.92, edgecolor="none",
                             boxstyle="round,pad=0.18"))

    b.set_title("(b) Candidate facility host cities", loc="left",
                weight="bold", fontsize=9.0)
    b.legend(handles=[Line2D([], [], marker=mk[t], linestyle="none",
                             markerfacecolor=TIER[t],
                             markeredgecolor="#33414f", markeredgewidth=0.45,
                             markersize=5.6, label=tier_lbl[t])
                      for t in "hmon"],
             frameon=False, fontsize=6.8, loc="upper center",
             bbox_to_anchor=(0.5, 0.02), ncol=2, handlelength=1.0,
             columnspacing=1.2, labelspacing=0.3)

    for axx in (a, b):
        axx.set_axis_off()
        axx.set_aspect("equal")
        axx.margins(0.02)

    # ---------------- map furniture, placed in the empty eastern sea
    x0, x1 = b.get_xlim()
    y0, y1 = b.get_ylim()
    ax_w, ax_h = x1 - x0, y1 - y0
    b.annotate("N", xy=(x0 + 0.93 * ax_w, y1 - 0.055 * ax_h),
               xytext=(x0 + 0.93 * ax_w, y1 - 0.150 * ax_h),
               ha="center", va="center", fontsize=7.4, weight="bold",
               color="#33414f",
               arrowprops=dict(arrowstyle="-|>", color="#33414f", lw=0.9,
                               mutation_scale=9))
    bar = 100_000.0                      # 100 km, EPSG:5179 is in metres
    bx = x0 + 0.93 * ax_w - bar / 2
    by = y0 + 0.245 * ax_h
    tick = 0.010 * ax_h
    b.plot([bx, bx + bar], [by, by], color="#33414f", lw=1.5,
           solid_capstyle="butt")
    for xt in (bx, bx + bar):
        b.plot([xt, xt], [by - tick, by + tick], color="#33414f", lw=0.9)
    b.text(bx + bar / 2, by + 0.020 * ax_h, "100 km", ha="center",
           fontsize=6.6, color="#33414f")
    b.text(bx + bar / 2, by - 0.045 * ax_h,
           "Korea 2000 /\nUnified CS\n(EPSG:5179)", ha="center", va="top",
           fontsize=6.0, color=MUTED, style="italic", linespacing=1.25)

    fig.subplots_adjust(left=0.01, right=0.99, top=0.945, bottom=0.115,
                        wspace=0.02)
    emit(fig, "korea_network_map")


if __name__ == "__main__":
    print("data/network/map ->", ", ".join(str(d) for d in OUTDIRS))
    # transition_register and instance_network are drawn on Flourish templates
    # by scripts/flourish_figures.py; the definitions above are retained for
    # provenance only and are not emitted here.
    supply_and_availability()
    korea_map()
