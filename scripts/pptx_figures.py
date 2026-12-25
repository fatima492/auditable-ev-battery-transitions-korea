#!/usr/bin/env python3
"""Figures 1, 4, 8 and 12 of the manuscript, built as editable PowerPoint.

    python scripts/pptx_figures.py            # deck, then PNGs
    python scripts/pptx_figures.py --deck     # deck only

Writes figures/editable_figures.pptx, one figure per slide, and renders each
slide to a 600 dpi PNG in figures/png/. Every element is a native PowerPoint
shape, connector or text box; no picture is inserted. Rendering needs
LibreOffice (`soffice`) and Poppler (`pdftoppm`); without them the deck is
still written and the shipped PNGs are left alone.

  framework_and_method   Figure 1
  formulation            Figure 4    |A_t| from results/trajectory.csv
  material_flow_sankey   Figure 8    every width from results/casestudy/
  instance_network       Figure 12   capacities from src/devbrsc/params.py

The four figures differ on purpose in layout, palette and typeface.

The small plots inside Figures 1, 4 and 12 are drawn from the package's data
(registrations, province boundaries, active sets, the period-2 reference
selection, the transition register). The pictograms are from Font Awesome Free
6.6.0, as in the other figures (CC BY 4.0, assets/FONTAWESOME_LICENSE.txt).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import pptx_kit as K  # noqa: E402

INK, GREY = "222222", "555555"
# Each figure has its own layout, palette and typeface.
# Figure 1: two columns with rules and a timeline; greens and ochre
FOREST, OCHRE, BRICK, STONE, CREAM = ("2F5D50", "C58B1B", "B5482A", "B9B3A2",
                                      "FAF6EA")
EARTH = {"k": "2F5D50", "h": "7D9A5F", "m": "C58B1B", "n": "8A5A3C",
         "o": "B5482A", "q": "5A5245"}
CLASS = {"STRUCTURAL": FOREST, "ELIGIBILITY": BRICK, "ROUTING": STONE}
# Figure 4: slate cards with one amber accent
ORANGE = "E07B00"
# Figure 8: one mid-tone per stage under an arrow band
PALE = "E8EEF5"
TIER = {"k": "4A7096", "h": "7A6A9B", "m": "3F8788", "o": "B9822A",
        "n": "5B8C5A", "q": "6B6257"}
ICON = {"k": "car-side", "h": "truck", "m": "gauge-high",
        "o": "battery-three-quarters", "n": "recycle", "q": "cubes"}
# Figure 12: tiers from top to bottom, soft fills with darker outlines
SOFT = {"k": "DAE8FC", "h": "FFE6CC", "m": "FFF2CC", "n": "D5E8D4",
        "q": "EDEDED", "o": "F8CECC"}
EDGE = {"k": "6C8EBF", "h": "D08A2E", "m": "C2A034", "n": "6F9E56",
        "q": "7A7A7A", "o": "B85450"}
CASE = ROOT / "results" / "casestudy"


# ------------------------------------------------------------ shared pieces
def active_sets():
    from devbrsc.rules import run_rules
    return run_rules()


def sites(a):
    """Sites holding at least one tuple in A_t (markets are always present)."""
    return {s for kind, s, _ in a.tuples if kind != "MKT"}


def reference(period=2):
    """The objective-optimal selection of one period and its five attainments,
    from results/selectors.csv and results/bounds.csv."""
    r = pd.read_csv(ROOT / "results" / "selectors.csv").query(
        "selector == 'oracle' and period == @period").iloc[0]
    b = pd.read_csv(ROOT / "results" / "bounds.csv").set_index("objective")
    from devbrsc.objectives import OBJECTIVES
    raw = dict(cost=r.cost, ghg=r.ghg, soc=r.jobs, nres=r.nres, resp=r.resp)
    mu = {j: (b.wpv[j] - raw[j]) / (b.wpv[j] - b.bpv[j]) for j in OBJECTIVES}
    chosen = {s[:2]: s[2:] for part in r.config.split("|")
              for s in part.split("+")}
    return chosen, mu, float(r.mu_bar)


def mininet(f, x, y, w, h, on, dashed=(), new=(), r=0.62, faint=True, q=True,
            pal=EARTH):
    """Small network with columns k, h, m, n (q); `on` nodes are filled."""
    tiers = "khmnq" if q else "khmn"
    pt = {f"{t}{i}": (x + r + j * (w - 2 * r) / (len(tiers) - 1),
                      y + h - r if i == 1 else y + r)
          for j, t in enumerate(tiers) for i in (1, 2)}
    for a, b in zip(tiers, tiers[1:]):
        for i in (1, 2):
            for j in (1, 2):
                p, s = f"{a}{i}", f"{b}{j}"
                live = p in on and s in on
                if live or faint:
                    f.arrow(pt[p], pt[s], c="6B6A60" if live else "DDD9CC",
                            lw=0.9 if live else 0.5, head=False)
    for k, (cx, cy) in pt.items():
        t = k[0]
        f.shape("OVAL", cx - r, cy - r, 2 * r, 2 * r,
                fc=BRICK if k in new else pal[t] if k in on else "FFFFFF",
                ec=BRICK if k in new else pal[t] if k in on else "C4BEAE",
                lw=0.8, dash="sysDash" if k in dashed else None,
                name=f"mini node {k}")
    return pt


def korea(f, x, y, h):
    """Province map; the ten demand zones are shaded by fleet share."""
    cov = pd.read_csv(CASE / "demand_zone_coverage.csv")
    share = {}
    for _, r in cov.iterrows():
        for reg in str(r.regions).split("+"):
            share[reg] = (r.share_pct, bool(r.mapped))
    geo = json.loads((ROOT / "data" / "geo" / "skorea_provinces_2018.geojson")
                     .read_text())
    LON, LAT = 125.9, (33.1, 38.65)
    k = h / (LAT[1] - LAT[0])
    kx = k * np.cos(np.radians(36))

    def simplify(p, tol):
        """Douglas-Peucker on an (n, 2) array."""
        if len(p) < 3:
            return p
        a, b = p[0], p[-1]
        d = b - a
        L = np.hypot(*d)
        q = p - a
        e = (np.abs(d[0] * q[:, 1] - d[1] * q[:, 0]) / L if L > 1e-9
             else np.hypot(q[:, 0], q[:, 1]))
        i = int(e.argmax())
        if e[i] <= tol:
            return np.array([a, b])
        return np.vstack([simplify(p[:i + 1], tol)[:-1],
                          simplify(p[i:], tol)])
    ramp = [("E3EADB", 5), ("A9C09A", 15), ("4F7F63", 99)]
    for ft in geo["features"]:
        nm = ft["properties"]["name_eng"].replace("-do", "")
        nm = {"Sejongsi": "Sejong", "Chungcheongbuk": "Chungbuk",
              "Chungcheongnam": "Chungnam"}.get(nm, nm)
        s, mapped = share[nm]
        fc = next(c for c, hi in ramp if s < hi) if mapped else "FFFFFF"
        g = ft["geometry"]
        polys = (g["coordinates"] if g["type"] == "MultiPolygon"
                 else [g["coordinates"]])
        cmds = []
        for poly in polys:
            p = np.array(poly[0])[:, :2]
            area = abs(np.dot(p[:-1, 0], p[1:, 1])
                       - np.dot(p[1:, 0], p[:-1, 1])) / 2
            if area < 0.012 or p[:, 0].max() > 130:
                continue
            q = simplify(p, 0.02)
            pts = [(x + (a - LON) * kx, y + (b - LAT[0]) * k) for a, b in q]
            cmds += [["M", pts[0]], *[["L", v] for v in pts[1:-1]], ["Z"]]
        if cmds:
            f.poly(cmds, fc=fc, ec="5C6B58", lw=0.35, name=f"province {nm}")


def spark(f, x, y, w, h):
    """National EV registrations, all months."""
    v = pd.read_csv(ROOT / "data" / "casestudy" / "registrations_clean.csv")[
        "National Total"].to_numpy(float)
    P = [(x + w * i / (len(v) - 1), y + h * a / v.max())
         for i, a in enumerate(v)]
    f.poly([["M", (x, y)], *[["L", p] for p in P], ["L", (x + w, y)], ["Z"]],
           fc=FOREST, alpha=0.25, name="registrations, area")
    f.poly([["M", P[0]], *[["L", p] for p in P[1:]]], ec=FOREST, lw=1.1,
           name="registrations, line")
    f.arrow((x, y), (x + w, y), lw=0.6, head=False)
    return len(v), v[-1]


def mask(f, x, y, cw, ch, sets, rows):
    """Site-by-period grid: filled where the site is in A_t."""
    for i, s in enumerate(rows):
        for j, a in enumerate(sets):
            on = s in sites(a)
            f.shape("RECTANGLE", x + j * cw + 0.08,
                    y + (len(rows) - 1 - i) * ch + 0.08, cw - 0.16, ch - 0.16,
                    fc=EARTH[s[0]] if on else "FFFFFF",
                    ec=EARTH[s[0]] if on else "C4BEAE", lw=0.5,
                    name=f"{s} in A_t{j + 1}: {'yes' if on else 'no'}")


# ------------------------------------------------------------------ Figure 1
def framework(prs):
    f = K.Fig(prs, "framework_and_method", 5.05,
              "Figure 1. The small plots are drawn from the study's data: "
              "registrations (data/casestudy), sites in A_t (rules R1-R6), the "
              "period-2 reference selection and its attainments "
              "(results/selectors.csv), and the transition register. The two "
              "networks under Problem and Gap are illustrations.")
    sets = active_sets()
    reg = pd.read_csv(CASE / "transition_register.csv")
    arcs = reg[(reg.entity_type != "facility") & (reg.delta_mu == 1)]
    counts = arcs.change_class.value_counts()

    def line(x0, y, x1, c=FOREST, lw=0.8):
        f.arrow((x0, y), (x1, y), c=c, lw=lw, head=False)

    def title(x, y, w, head, sec, fs=9.0):
        sw = K.width(sec, 7.1) * 1.05
        f.text(x, y, w - sw - 0.4, 1.8, head, fs=fs, b=True, c=FOREST)
        f.text(x + w - sw, y, sw, 1.6, sec, fs=7.1, c=GREY, al="r")

    # ------------------------------------------------- (a) four ruled entries
    f.text(0.4, 48.3, 31, 1.9, "(a)  Problem, gap, formulation, evidence",
           fs=9.4, b=True)
    entries = [
        ("Problem", "Section 1",
         "Multi-period reverse-logistics network design\n"
         "Facilities open, close and become legally eligible\n"
         "An operator must explain why the structure changed"),
        ("Gap", "Section 2.2",
         "**G1** The decision-variable set cannot change\n"
         "**G2** Where a formalism exists, its driver does not\n"
         "**G3** Structural change is not separable from flow"),
        ("Formulation", "Sections 3 and 4",
         "Rules R1\u2013R6 fix the active set *A*_{/t}\u00a0(4.1)\n"
         "Transition register \u0394*\u03bc*_{/t}(*e*)\u00a0(4.3)\n"
         "Capacity fade and recoverable value\u00a0(4.4)"),
        ("Evidence", "Section 5",
         "**27.7 kt** a year by 2030, central path\u00a0(5.1)\n"
         "**63,715 t** in stock, **7.1\u00a0TWh** over second life\u00a0(5.2)\n"
         "**4 of 11** activations fit eligibility gates\u00a0(5.4)"),
    ]
    RH, base = 11.7, []
    for i, (head, sec, body) in enumerate(entries):
        y1 = 47.6 - RH * i
        line(0.4, y1, 31.0, lw=1.2)
        title(0.4, y1 - 2.1, 30.6, head, sec)
        f.text(16.2, y1 - 10.9, 14.8, 8.5, body, fs=7.9, gap=2.0, an="m",
               name=f"text: {head}")
        base.append(y1 - 10.1)
    x = 0.4

    g0 = base[0]                                        # two periods
    for dx, on, new, off, lab in (
            (0.4, {"k1", "k2", "h1", "m1", "n1"}, (), ("h2", "m2", "n2"),
             "period *t*"),
            (8.4, {"k1", "k2", "h2", "m1", "n1", "n2"}, ("h2", "n2"),
             ("h1", "m2"), "period *t* + 1")):
        mininet(f, x + dx, g0 + 2.2, 5.9, 4.3, on, dashed=off, new=new, r=0.55,
                q=False)
        f.text(x + dx - 0.2, g0 + 0.3, 6.3, 1.4, lab, fs=7.2, al="c")
    f.arrow((x + 6.8, g0 + 4.35), (x + 8.0, g0 + 4.35), c=INK, lw=0.9)

    g0 = base[1]                                        # why?
    a = f.shape("OVAL", x + 0.7, g0 + 3.1, 1.6, 1.6, fc=EARTH["m"], ec=None,
                name="node")
    b = f.shape("OVAL", x + 5.2, g0 + 3.1, 1.6, 1.6, fc=EARTH["n"], ec=None,
                name="node")
    f.link(a, 6, b, 2, c=BRICK, lw=1.6)
    f.text(x, g0 + 5.1, 7.6, 1.5, "new arc: why?", fs=7.6, b=True, c=BRICK,
           al="c")
    for j, s in enumerate(("site opened?", "rule lifted?", "flow rerouted?")):
        yy = g0 + 5.9 - 2.0 * j
        f.text(x + 9.0, yy - 0.75, 6.7, 1.5, s, fs=7.2)
        f.arrow((x + 8.8, yy), (x + 7.1, g0 + 3.9), c=STONE, lw=0.8,
                head=False)
    f.text(x + 0.6, g0 + 0.3, 6.4, 2.4, "same raw\ndifference", fs=7.0,
           c=GREY, al="c")

    g0 = base[2]                                        # rules to A_t
    for j in range(6):
        xx, yy = x + 0.2 + (j % 2) * 2.3, g0 + 4.9 - (j // 2) * 2.0
        f.shape("OVAL", xx, yy, 1.8, 1.8, fc="FFFFFF", ec=FOREST, lw=0.9,
                name=f"rule R{j + 1}")
        f.text(xx, yy, 1.8, 1.8, f"R{j + 1}", fs=7.0, b=True, c=FOREST,
               al="c")
    f.arrow((x + 5.0, g0 + 3.8), (x + 6.5, g0 + 3.8), c=INK, lw=0.9)
    for j, s in enumerate(sets):
        n, xx = s.size(), x + 7.2 + 1.9 * j
        h = 4.0 * n / 17
        f.shape("RECTANGLE", xx, g0 + 1.7, 1.4, h, fc=OCHRE, ec=None,
                name=f"|A_t| = {n}")
        f.text(xx - 0.2, g0 + 1.75 + h, 1.8, 1.3, str(n), fs=7.2, al="c")
        f.text(xx - 0.2, g0 + 0.3, 1.8, 1.3, f"*t*_{{{j + 1}}}", fs=7.2,
               al="c")
    line(x + 7.0, g0 + 1.7, x + 14.6, c=INK, lw=0.6)

    g0 = base[3]                                        # activations
    order = ["ELIGIBILITY", "STRUCTURAL", "ROUTING"]
    seq = [c for c in order for _ in range(counts[c])]
    for j, c in enumerate(seq):
        f.shape("OVAL", x + 0.2 + 1.3 * j, g0 + 5.2, 1.1, 1.1, fc=CLASS[c],
                ec=None, name=f"activation {j + 1}: {c.lower()}")
    for j, c in enumerate(order):
        yy = g0 + 3.3 - 1.5 * j
        f.text(x + 0.2, yy, 1.4, 1.4, str(counts[c]), fs=8.4, b=True,
               c=GREY if c == "ROUTING" else CLASS[c], al="r")
        f.text(x + 2.2, yy, 12.6, 1.4, {
            "ELIGIBILITY": "eligibility (R5 gate)",
            "STRUCTURAL": "structural (site opened)",
            "ROUTING": "routing"}[c], fs=7.4)

    # ---------------------------------------------------------- (b) timeline
    f.shape("RECTANGLE", 32.6, 0.3, 32.1, 47.5, fc=CREAM, ec=None,
            name="timeline ground")
    f.text(32.9, 48.3, 31.5, 1.9, "(b)  Workflow for one planning period",
           fs=9.4, b=True)
    f.poly([["M", (42.45, 44.81)], ["L", (42.78, 45.15)],
            ["L", (43.11, 44.81)]], ec="222222", lw=0.6,
           name="hat of the forecast symbol")
    stages = [
        ("Data", "Sections 3.2, 3.3", 10.8,
         "Forecast `\u212c`_{/t}\nEV registrations, 142 months\n"
         "Demand zones *k*, sites *h, m, n, o, p, q*\n"
         "Licensing calendar *L*_{/w}\nSite attributes"),
        ("Availability", "Section 4.1", 9.0,
         "Six deterministic rules, R1\u2013R6\n"
         "\u0394_{/t}^{activate} and \u0394_{/t}^{deactivate}\n"
         "Active set *A*_{/t}, stored with its rule log"),
        ("Decision", "Section 4.1", 9.0,
         "Select configuration `\U0001d4a2`_{/t}\u00a0\u2286\u00a0*A*_{/t}\n"
         "Solve embedded flow programme for *Q*_{/t}^{*}\n"
         "Capacity, conservation and mandate respected"),
        ("Evaluation", "Section 4.2", 9.0,
         "Five objectives on BPV/WPV bounds\nChebyshev score\n"
         "Example: reference selection in *t*_{2}"),
        ("Output", "Sections 5, 6", 8.6,
         "Selected network and flows\nTransition register\n"
         "Verification and sensitivity\nPolicy reading"),
    ]
    CX, y1, base, cy = 36.4, 47.4, [], []
    tops = []
    for head, sec, h, body in stages:
        tops.append(y1)
        cy.append(y1 - 1.5)
        base.append(y1 - h + 0.4)
        y1 -= h
    f.arrow((CX, cy[0]), (CX, cy[-1]), c=OCHRE, lw=2.0, head=False)
    for i, (head, sec, h, body) in enumerate(stages):
        f.shape("OVAL", CX - 1.2, cy[i] - 1.2, 2.4, 2.4, fc=OCHRE, ec=CREAM,
                lw=1.2, name=f"step {i + 1}")
        f.text(CX - 1.2, cy[i] - 1.2, 2.4, 2.4, str(i + 1), fs=8.6, b=True,
               c="FFFFFF", al="c")
        title(38.4, cy[i] - 0.85, 25.8, head, sec)
        f.text(38.4, base[i] - 0.25, 13.3, h - 2.6, body, fs=7.6,
               gap=0.5 if i == 0 else 0.9, an="t", name=f"text: {head}")
    XP = 52.4                                           # plots, 11.8 wide

    korea(f, XP + 0.1, base[0] + 0.1, 7.6)
    n, last = spark(f, XP + 6.9, base[0] + 1.8, 4.6, 3.6)
    assert n == 142
    f.text(XP + 6.0, base[0] + 0.3, 5.7, 1.4, "2014\u20132025", fs=7.0,
           al="r")
    f.text(XP + 6.0, base[0] + 5.6, 5.7, 1.4, "EV fleet", fs=7.4, b=True,
           al="r", c=FOREST)

    rows, ch = ["h1", "h2", "m1", "m2", "n1", "n2", "o1"], 0.72
    g0 = base[1] - 0.1
    mask(f, XP + 3.0, g0, 2.1, ch, sets, rows)
    for i, t in enumerate("hmno"):
        lo = [5, 3, 1, 0][i] * ch
        hh = ch if t == "o" else 2 * ch
        f.text(XP + 0.9, g0 + lo + hh / 2 - 0.65, 1.7, 1.3, f"*{t}*", fs=7.4,
               al="r", c=EARTH[t], b=True)
    for j in range(4):
        f.text(XP + 3.0 + 2.1 * j, g0 + 7 * ch, 2.1, 1.25,
               f"*t*_{{{j + 1}}}", fs=7.2, al="c")

    chosen, mu, mbar = reference(2)
    mininet(f, XP + 0.6, base[2] + 0.5, 10.8, 4.6,
            set(chosen) | {"k1", "k2", "q1", "q2"}, r=0.72)

    names = dict(cost="Cost", ghg="GHG", soc="Social", nres="Resilience",
                 resp="Response")
    assert abs(sum(mu.values()) / 5 - mbar) < 1e-6
    for j, (k, v) in enumerate(mu.items()):
        yy = base[3] + 5.3 - 1.2 * j
        f.text(XP + 0.2, yy - 0.6, 4.4, 1.2, names[k], fs=7.2)
        line(XP + 4.9, yy, XP + 11.4, c=STONE, lw=0.7)
        f.shape("OVAL", XP + 4.9 + 6.5 * v - 0.45, yy - 0.45, 0.9, 0.9,
                fc=FOREST, ec=None, name=f"attainment {k} = {v:.2f}")

    g0 = base[4] - 0.1
    f.text(XP + 0.2, g0 + 5.0, 4.0, 1.3, "arc *e*", fs=7.2, b=True)
    f.text(XP + 4.0, g0 + 5.0, 2.0, 1.3, "\u0394*\u03bc*", fs=7.2, b=True,
           al="c")
    f.text(XP + 6.8, g0 + 5.0, 4.9, 1.3, "class", fs=7.2, b=True)
    line(XP + 0.1, g0 + 4.9, XP + 11.6, c=INK, lw=0.6)
    for j, (s, d) in enumerate((("o4", "n4"), ("m1", "o1"), ("m1", "o3"),
                                ("m2", "n2"))):
        r = reg[reg.entity == f"{s}->{d}"].iloc[0]
        yy = g0 + 3.6 - 1.2 * j
        f.text(XP + 0.2, yy, 4.0, 1.2, f"*{s[0]}*_{{{s[1]}}} \u2192 "
               f"*{d[0]}*_{{{d[1]}}}", fs=7.2)
        f.text(XP + 4.0, yy, 2.0, 1.2, f"{r.delta_mu:+d}".replace("-",
               "\u2212"), fs=7.2, al="c")
        c = r.change_class
        f.text(XP + 6.8, yy, 4.9, 1.2, c.lower(), fs=7.2,
               c=GREY if c == "ROUTING" else CLASS[c], b=True)

    f.poly([["M", (CX - 1.2, cy[-1])], ["L", (34.4, cy[-1])],
            ["L", (34.4, cy[0])], ["L", (CX - 1.2, cy[0])]], ec=FOREST,
           lw=1.0, dash="dash", head=True, name="loop to next period")
    f.text(33.6 - 6, 24.5 - 0.7, 12, 1.4, "next period, *t* + 1", fs=7.6,
           al="c", rot=270, c=FOREST)
    return f


# ------------------------------------------------------------------ Figure 4
def formulation(prs):
    from devbrsc import params as P
    f = K.Fig(prs, "formulation", 4.4,
              "Figure 4. One planning period. Forecast bars are the instance's "
              "B_t (src/devbrsc/params.py); the dots count the tuples in "
              "A_t. The highlighted levels, the trapezoidal number, the flow "
              "widths and the score bars are illustrations.", font="Arial")
    sets = active_sets()
    NAVY, AMB, LN, TX = "2F4858", "F2B544", "4A5B66", "222222"

    def card(n, head, x, y, w, h):
        f.shape("RECTANGLE", x, y, w, h, fc="FFFFFF", ec=NAVY, lw=0.9,
                name=f"card: {head}")
        f.shape("RECTANGLE", x, y + h - 2.3, w, 2.3, fc=NAVY, ec=NAVY,
                lw=0.9, name=f"heading bar: {head}")
        f.text(x + 0.4, y + h - 2.1, w - 0.8, 1.9,
               f"{n}. {head}" if n else head, fs=8.0, b=True, c="FFFFFF",
               al="c")

    def hat(x, y):
        f.poly([["M", (x - 0.32, y)], ["L", (x, y + 0.36)],
                ["L", (x + 0.32, y)]], ec=TX, lw=0.7,
               name="hat of the forecast symbol")

    # ---------------------------------------------------- loop over candidates
    f.shape("RECTANGLE", 0.5, 0.5, 64.0, 21.6, fc="EEF2F4", ec=LN, lw=0.9,
            dash="dash", name="candidate loop")
    f.text(1.5, 19.7, 40, 1.9, "**Repeated for every candidate** "
           "`\U0001d4a2`_{/t}\u00a0\u2286\u00a0*A*_{/t}", fs=8.0, c=NAVY)

    # ------------------------------------------------------------- inputs
    ty, th = 26.4, 14.8
    x, y = 0.5, ty
    card("", "Inputs", x, y, 21.5, th)
    f.text(x + 0.6, y + 9.0, 8.2, 2.6, "Forecast `\u212c`_{/t}\n(tonnes)",
           fs=7.4)
    hat(x + 5.45, y + 11.45)
    for j, t in enumerate(P.T):
        v = P.FORECAST[t]["total"]
        xx, hh = x + 10.6 + 2.6 * j, 2.3 * v / 160
        f.shape("RECTANGLE", xx, y + 8.2, 1.7, hh, fc="9DB4C0", ec=NAVY,
                lw=0.6, name=f"forecast t{t}: {v:.0f} t")
        f.text(xx - 0.5, y + 8.2 + hh, 2.7, 1.3, f"{v:.0f}", fs=6.6, al="c")
        f.text(xx - 0.5, y + 6.8, 2.7, 1.3, f"*t*_{{{t}}}", fs=6.6, al="c")
    f.text(x + 0.6, y + 5.1, 20.3, 1.5,
           "Licensing calendar *L*_{/w}, site attributes", fs=7.4)
    f.text(x + 0.6, y + 2.8, 12.6, 1.5, "Fuzzy parameter draw *\u03b8*_{/t}",
           fs=7.4)
    xx, yy = x + 14.2, y + 2.7
    f.poly([["M", (xx, yy)], ["L", (xx + 1.6, yy + 1.7)],
            ["L", (xx + 3.9, yy + 1.7)], ["L", (xx + 5.5, yy)]], ec=NAVY,
           lw=1.0, name="trapezoidal fuzzy number")
    f.arrow((xx - 0.4, yy), (xx + 5.9, yy), c=NAVY, lw=0.6, head=False)
    f.text(x + 0.6, y + 0.6, 20.3, 1.5, "Preference weights *\u03bb*", fs=7.4)

    # ------------------------------------------------------- 1 availability
    x = 26.5
    card(1, "Availability", x, y, 20.5, th)
    f.text(x + 0.5, y + 8.7, 19.5, 3.3, "R1, R4, R6 admit sites; R2 licenses;\n"
           "R3 withdraws; R5 gates second life", fs=6.9, al="c")
    for j, s in enumerate(sets):
        xx = x + 1.7 + 4.6 * j
        for q in range(18):
            if q > 16:
                continue
            on = q < s.size()
            f.shape("OVAL", xx + (q % 6) * 0.62, y + 7.4 - (q // 6) * 0.68,
                    0.5, 0.5, fc=NAVY if on else "FFFFFF", ec=NAVY, lw=0.4,
                    name=f"tuple slot t{j + 1}.{q + 1}")
        f.text(xx - 0.3, y + 3.9, 4.2, 1.6, f"**{s.size()}**", fs=8.0, al="c")
        f.text(xx - 0.3, y + 2.5, 4.2, 1.4, f"*t*_{{{j + 1}}}", fs=6.8,
               al="c")
    f.text(x + 0.5, y + 0.6, 19.5, 1.5, "size of the active set *A*_{/t}",
           fs=7.0, al="c")

    # ----------------------------------------------------------- 6 register
    x = 51.5
    card(6, "Register", x, y, 13.0, th)
    f.text(x + 0.4, y + 8.6, 12.2, 3.4, "Change in membership\n"
           "\u0394*\u03bc*_{/t}(*e*), from Eq. (6)", fs=7.0, al="c")
    for j, n in enumerate(["structural", "eligibility", "routing", "flow"]):
        yy = y + 6.4 - 1.8 * j
        f.shape("RECTANGLE", x + 2.9, yy + 0.3, 0.8, 0.8,
                fc=(NAVY, AMB, "9DB4C0", "FFFFFF")[j], ec=NAVY, lw=0.6,
                name=f"class {n}")
        f.text(x + 4.2, yy, 8.0, 1.4, n, fs=7.2)

    # ---------------------------------------------------------- 2 selection
    y, h = 4.4, 14.8
    xs, ws = [1.5, 20.7, 36.4, 52.5], [17.0, 13.5, 13.9, 11.0]
    x, w = xs[0], ws[0]
    card(2, "Selection", x, y, w, h)
    cards = [("Collection", ["closed", "*e*_{1}", "*e*_{2}"], 1),
             ("Evaluation", ["closed", "open"], 1),
             ("Recycling", ["closed", "*w*_{1}", "*w*_{2}"], 2),
             ("Service", [f"{v:.1f}" for v in P.SERVICE_MENU], 1)]
    for i, (a, lev, pick) in enumerate(cards):
        yy = y + 9.9 - 2.3 * i
        f.text(x + 0.5, yy, 5.9, 1.7, a, fs=7.0)
        pw = 9.9 / len(lev)
        for j, s in enumerate(lev):
            f.shape("RECTANGLE", x + 6.5 + j * pw, yy, pw, 1.7,
                    fc=AMB if j == pick else "FFFFFF", ec=NAVY, lw=0.6,
                    name=f"level {j + 1} of {a}")
            f.text(x + 6.5 + j * pw, yy, pw, 1.7, s, fs=6.8, al="c",
                   b=j == pick)
    f.text(x + 0.4, y + 0.7, w - 0.8, 1.5, "one level per site and market",
           fs=7.0, al="c")

    # --------------------------------------------------------------- 3 flow
    x, w = xs[1], ws[1]
    card(3, "Flow", x, y, w, h)
    f.text(x + 0.3, y + 8.9, w - 0.6, 3.2, "Least-cost programme,\n"
           "Eq. (4), gives *Q*_{/t}^{*}", fs=7.0, al="c")
    xx, yy, L = x + 1.9, y + 6.1, 3.25
    ribs = [(0, 1.4, -1.4, 2.0), (0, -1.4, 1.4, 1.1), (1, 1.4, 1.4, 2.6),
            (1, -1.4, 1.4, 1.2), (2, 1.4, 1.4, 3.6), (0, 1.4, 1.4, 1.7),
            (1, -1.4, -1.4, 1.2), (2, -1.4, -1.4, 1.6)]
    for c, ya, yb, lw in ribs:
        f.arrow((xx + c * L, yy + ya), (xx + (c + 1) * L, yy + yb),
                c="9DB4C0", lw=lw, head=False)
    for c, t in enumerate("khmn"):
        for d in (1.4, -1.4):
            f.shape("RECTANGLE", xx + c * L - 0.6, yy + d - 0.6, 1.2, 1.2,
                    fc="FFFFFF", ec=NAVY, lw=0.9, name=f"flow node {t}")
        f.text(xx + c * L - 1.2, y + 2.6, 2.4, 1.4, f"*{t}*", fs=6.8, al="c")
    f.text(x + 0.3, y + 0.7, w - 0.6, 1.5, "always feasible", fs=7.0,
           al="c")

    # --------------------------------------------------------- 4 evaluation
    x, w = xs[2], ws[2]
    card(4, "Evaluation", x, y, w, h)
    f.text(x + 0.3, y + 10.4, w - 0.6, 1.6, "Five objectives, Table 3", fs=7.0,
           al="c")
    for i, n in enumerate(["Cost", "GHG", "Social", "Resilience",
                           "Response"]):
        yy = y + 9.4 - 1.5 * i
        f.text(x + 0.5, yy - 0.7, 5.8, 1.4, n, fs=7.0)
        f.arrow((x + 6.7, yy), (x + 11.9, yy), c=NAVY, lw=0.8, head=False)
        for q in (6.7, 11.9):
            f.arrow((x + q, yy - 0.35), (x + q, yy + 0.35), c=NAVY, lw=0.8,
                    head=False)
    f.text(x + 5.5, y + 1.1, 2.4, 1.3, "0", fs=6.6, al="c")
    f.text(x + 10.7, y + 1.1, 2.4, 1.3, "1", fs=6.6, al="c")
    f.text(x + 4.6, y + 0.2, 4.2, 1.2, "WPV", fs=6.6, al="c")
    f.text(x + 9.8, y + 0.2, 4.2, 1.2, "BPV", fs=6.6, al="c")

    # -------------------------------------------------------------- 5 score
    x, w = xs[3], ws[3]
    card(5, "Score", x, y, w, h)
    f.text(x + 0.3, y + 8.9, w - 0.6, 3.2, "Chebyshev score\n"
           "*R*_{/t}(*\u03bb*), Eq. (5)", fs=7.0, al="c")
    for j, v in enumerate([2.2, 3.4, 5.0, 2.8, 1.7]):
        f.shape("RECTANGLE", x + 1.6 + 1.65 * j, y + 2.9, 1.1, v,
                fc=AMB if v == 5.0 else "9DB4C0", ec=NAVY, lw=0.6,
                name=f"candidate {j + 1}")
    f.arrow((x + 1.1, y + 2.9), (x + 9.9, y + 2.9), c=NAVY, lw=0.7,
            head=False)
    f.text(x + 0.3, y + 0.7, w - 0.6, 1.5, "highest is kept", fs=7.0, al="c")

    # ------------------------------------------------------------- arrows
    g = 0.15
    A = dict(c=LN, lw=1.4)
    for i in range(3):
        f.arrow((xs[i] + ws[i] + g, y + h / 2), (xs[i + 1] - g, y + h / 2),
                **A)
    f.poly([["M", (58.0, y - g)], ["L", (58.0, 2.4)], ["L", (10.0, 2.4)],
            ["L", (10.0, y - g)]], ec=LN, lw=1.4, head=True,
           name="loop to next candidate")
    f.text(27.0, 0.75, 14, 1.5, "next candidate", fs=7.2, al="c")
    f.arrow((22.0 + g, ty + 7.0), (26.5 - g, ty + 7.0), **A)
    f.arrow((11.25, ty - g), (11.25, 22.1 + g), **A)
    f.text(12.0, 23.5, 9.0, 1.6, "`\u212c`_{/t}, *\u03b8*_{/t}, *\u03bb*",
           fs=7.4)
    hat(12.5, 24.95)
    f.arrow((36.75, ty - g), (36.75, 22.1 + g), **A)
    f.text(37.5, 23.5, 7.0, 1.6, "*A*_{/t}", fs=7.4)
    f.arrow((58.0, 22.1 + g), (58.0, ty - g), **A)
    f.text(46.0, 23.5, 11.3, 1.6, "kept `\U0001d4a2`_{/t}, *Q*_{/t}^{*}",
           fs=7.4, al="r")
    f.poly([["M", (58.0, ty + th + g)], ["L", (58.0, 42.7)],
            ["L", (11.25, 42.7)], ["L", (11.25, ty + th + g)]], ec=LN, lw=1.4,
           head=True, name="loop to next period")
    f.text(29.0, 42.0, 11.5, 1.5, "next period, *t* + 1", fs=7.2, al="c",
           fill="FFFFFF")
    return f


# ------------------------------------------------------------------ Figure 8
def stage(f, x, y, w, h, t, name, sym="", first=False):
    """One arrow of a stage band: pictogram, name and index symbol."""
    f.shape("PENTAGON" if first else "CHEVRON", x, y, w + 0.55, h,
            fc=TIER[t], ec=None, adj=[0.22], name=f"stage: {name}")
    x0 = x + (0.6 if first else 1.5)
    f.glyph(x0 + 0.95, y + h / 2, ICON[t], 1.9, c="FFFFFF")
    s = f"{name} ({sym})" if sym else name
    if K.width(s, 8.0, True) > w - (x0 - x) - 2.3:
        s = s.replace(" ", "\n", 1) if " " in name else s.replace(" (", "\n(")
    f.text(x0 + 2.3, y + 0.2, w - (x0 - x) - 2.2, h - 0.4, s, fs=8.0,
           b=True, c="FFFFFF", name=f"stage name: {name}")


def sankey(prs):
    import fig_material_sankey as S
    f = K.Fig(prs, "material_flow_sankey", 4.0,
              "Figure 8. Every ribbon width and node height is computed from "
              "results/casestudy/ (T2). Moving a ribbon by hand does not "
              "change the data.")
    links, site, stock, residue, ratios = S.build()
    colx = [9.3, 18.2, 27.7, 37.3, 46.7, 55.6]
    BW = 1.15
    TOP, BOT = 32.9, 4.4
    STOCK = "A8392B"

    col, colour, label = {}, {}, {}

    def reg(k, c, clr, lab):
        col[k], colour[k], label[k] = c, clr, lab

    def lab(k):
        return f"{site[k]} (*{k[0]}*_{{{k[1:]}}})"
    src = {s for s, _, _ in links}
    dst = {d for _, d, _ in links}
    for t, c in (("k", 0), ("h", 1), ("m", 2), ("o", 3), ("n", 4)):
        for k in sorted(x for x in src | dst if x[0] == t and x[1:].isdigit()):
            reg(k, c, TIER[t], lab(k))
    reg("STOCK", 2, STOCK, "**second-life stock**\n**held from** ***T***_{1}")
    reg("MODULES", 3, TIER["m"], "reused modules")
    reg("RETAIN", 4, TIER["o"], "retained in\nsecond life")
    els = ("Ni", "Co", "Mn", "Li", "Cu")
    for el in els:
        reg(f"MIN_{el}", 5, "3A3A3A", el)
    reg("RESIDUE", 5, "9A9A9A", "non-target\nand residue")

    out, inn = {}, {}
    for s, d, t in links:
        out[s] = out.get(s, 0) + t
        inn[d] = inn.get(d, 0) + t
    size = {k: max(out.get(k, 0), inn.get(k, 0)) for k in col}
    cols = {c: [k for k in col if col[k] == c] for c in range(6)}
    cols[0].sort(key=lambda k: -size[k])
    cols[5] = ["RESIDUE"] + [f"MIN_{el}" for el in els]
    GAP = 0.45

    def room(k, scale):
        """Height a node takes: its bar, or its label where that is taller."""
        if k.startswith("MIN_"):
            return max(size[k] * scale, 1.35)
        return max(size[k] * scale, 2.35 + 1.05 * label[k].count("\n"))

    HEAD = 2.2                                 # heading above the minerals
    scale = (TOP - BOT) / sum(size[k] for k in cols[0])
    while any(sum(room(k, scale) for k in v) + GAP * (len(v) - 1)
              + (HEAD if c == 5 else 0) > TOP - BOT for c, v in cols.items()):
        scale *= 0.995

    def place(keys):
        """Stack a column, giving each node room for its label."""
        need = [room(k, scale) for k in keys]
        head = HEAD if "RESIDUE" in keys else 0.0
        gap = min((TOP - BOT - head - sum(need)) / max(len(keys) - 1, 1), 1.5)
        span = sum(need) + gap * (len(keys) - 1) + head
        y, pos = TOP - (TOP - BOT - span) / 2, {}
        for k, n in zip(keys, need):
            h = size[k] * scale
            pos[k] = (y - n / 2 - h / 2, h)
            y -= n + gap + (head if k == "RESIDUE" else 0)
        return pos

    pos = place(cols[0])
    for c in range(1, 6):
        def bary(k):
            q = [((pos[s][0] + pos[s][1] / 2) * t, t) for s, d, t in links
                 if d == k and s in pos]
            return -sum(a for a, _ in q) / sum(b for _, b in q) if q else 0.0
        if c < 5:
            cols[c].sort(key=bary)
        pos.update(place(cols[c]))
    f.pos, f.size, f.scale, f.links = pos, size, scale, links

    # ribbons leave and enter each node in the vertical order of the far end
    ys, yd = {}, {}
    mid = {k: pos[k][0] + pos[k][1] / 2 for k in pos}
    for k in pos:
        y = pos[k][0] + pos[k][1]
        for i in sorted((i for i, l in enumerate(links) if l[0] == k),
                        key=lambda i: -mid[links[i][1]]):
            y -= links[i][2] * scale; ys[i] = y
        y = pos[k][0] + pos[k][1]
        for i in sorted((i for i, l in enumerate(links) if l[1] == k),
                        key=lambda i: -mid[links[i][0]]):
            y -= links[i][2] * scale; yd[i] = y
    for i in sorted(ys, key=lambda i: -links[i][2]):
        s, d, t = links[i]
        w = t * scale
        x0, x1 = colx[col[s]] + BW, colx[col[d]]
        xm = (x0 + x1) / 2
        a, b = ys[i], yd[i]
        f.poly([["M", (x0, a + w)],
                ["C", (xm, a + w), (xm, b + w), (x1, b + w)],
                ["L", (x1, b)], ["C", (xm, b), (xm, a), (x0, a)], ["Z"]],
               fc=colour[s], alpha=0.42 if s == "STOCK" else 0.32,
               name=f"flow {s} to {d}: {t:,.0f} t")

    for k, (y, h) in pos.items():
        x = colx[col[k]]
        f.shape("RECTANGLE", x, y, BW, max(h, 0.12), fc=colour[k], ec=None,
                name=f"node {k}: {size[k]:,.0f} t")
        ym = y + h / 2
        if k.startswith("MIN_"):
            f.text(x + BW + 0.6, ym - 0.7, 1.7, 1.4, label[k], fs=7.4, b=True)
            f.text(x + BW + 2.4, ym - 0.7, 5.2, 1.4, f"{size[k]:,.0f} t",
                   fs=7.4)
            continue
        s = f"{label[k]}\n{size[k]:,.0f} t"
        fs = 7.6 if k == "STOCK" else 7.0
        n = s.count("\n") + 1
        H = n * fs * 1.16 / 7.2 + 0.1
        W = max(K.width(p, fs, False) for p in s.split("\n")) * 1.03 + 0.15
        f.text(x - 0.45 - W if col[k] == 0 else x + BW + 0.45, ym - H / 2, W,
               H, s, fs=fs, al="r" if col[k] == 0 else "l",
               c=STOCK if k == "STOCK" else INK, b=k == "STOCK")

    # stage band
    heads = [("k", "Demand zones", "*k*"), ("h", "Collection", "*h*"),
             ("m", "Evaluation", "*m*"), ("o", "Second life", "*o*"),
             ("n", "Recycling", "*n*"), ("q", "Outputs", "")]
    edge = [0.6, 15.0, 24.6, 34.1, 43.6, 53.1, 64.4]
    for i, (t, a, b) in enumerate(heads):
        stage(f, edge[i], 34.9, edge[i + 1] - edge[i], 4.4, t, a, b,
              first=i == 0)
    top = max(pos[k][0] + pos[k][1] for k in pos if k.startswith("MIN_"))
    f.text(colx[5], top + 0.55, 9.3, 1.4, "Recovered minerals", fs=7.4,
           b=True)
    f.shape("ROUNDED_RECTANGLE", 0.6, 0.5, 63.8, 2.7, fc=PALE, ec=None,
            adj=[0.2], name="totals band")
    f.text(1.6, 0.6, 61.8, 2.5,
           f"Into recycling: **{float(ratios['into_recycling_t']):,.0f} t**"
           f"      Minerals recovered: "
           f"**{float(ratios['minerals_out_t']):,.0f} t**"
           f"      Aggregate ratio: "
           f"**{float(ratios['aggregate_yield']):.1%}**", fs=8.4, al="c")
    return f


# ----------------------------------------------------------------- Figure 12
def instance(prs):
    from devbrsc import params as P
    f = K.Fig(prs, "instance_network", 5.0,
              "Figure 12. Controlled instance. Capacities are read from "
              "src/devbrsc/params.py and circle area is proportional to them; "
              "the four squares beside a node show the periods in which the "
              "site has a tuple in A_t.")
    sets = active_sets()
    cap = {**{h: max(P.BCC[(h, e)][0] for e in P.E) for h in P.H},
           **{m: P.BEC[m][0] for m in P.M},
           **{n: max(P.BRP[(n, w)][0] for w in P.W) for n in P.N},
           **{o: P.SL[o][0] for o in P.O}}
    menu = ", ".join(f"{v:.1f}" for v in P.SERVICE_MENU)

    def R(c):
        return 2.8 * np.sqrt(c / 120.0)
    Y = {"k": 46.7, "h": 38.0, "m": 29.0, "n": 17.2, "q": 7.4}
    XN, XO = (27.0, 50.0), 38.5
    O = P.O[0]
    lanes = [("k", "Demand zones", "volume source", 43.0, 49.8),
             ("h", "Collection", "level *e*_{1} or *e*_{2}", 33.8, 43.0),
             ("m", "Evaluation", "open or closed", 24.9, 33.8),
             ("n", "Recycling", "technology *w*_{1} or *w*_{2}", 11.4, 24.9),
             ("q", "Mineral markets", f"service {menu}", 4.6, 11.4)]
    for i, (t, a, b, lo, hi) in enumerate(lanes):
        if i % 2 == 0:
            f.shape("RECTANGLE", 0.3, lo, 64.3, hi - lo, fc="F6F6F3", ec=None,
                    name=f"lane {a}")
        f.text(0.9, Y[t] - 0.1, 14.6, 1.9, f"{a} (*{t}*)", fs=8.4, b=True,
               c=INK)
        f.text(0.9, Y[t] - 1.8, 14.6, 1.6, b, fs=7.4, c=GREY)

    LINK, spot = "6F6F6F", {}
    for t, ids in (("k", P.K), ("h", P.H), ("m", P.M), ("n", P.N),
                   ("q", P.Q)):
        for i, key in enumerate(ids):
            spot[key] = (XN[i], Y[t], R(cap[key]) if key in cap else 1.8)
    spot[O] = (XO, 19.6, R(cap[O]))

    def squares(key, x, y):
        c = EDGE[key[0]]
        for j, s in enumerate(sets):
            on = key in sites(s)
            f.shape("RECTANGLE", x + j * 1.0, y, 0.8, 0.8,
                    fc=c if on else "FFFFFF", ec=c, lw=0.6,
                    name=f"{key} in A_t{j + 1}: {'yes' if on else 'no'}")

    def put(key, sub):
        """Node, with its label on the outer side, clear of the arrows."""
        t = key[0]
        x, y, r = spot[key]
        f.shape("RECTANGLE" if t in "kq" else "OVAL", x - r, y - r,
                2 * r, 2 * r, fc=SOFT[t], ec=EDGE[t], lw=1.3,
                name=f"node {key}")
        f.text(x - 1.6, y - 1.1, 3.2, 2.2, f"*{t}*_{{{key[1:]}}}", fs=9.4,
               al="c", b=True, c=INK)
        left = x == XN[0]
        yy = y + 0.1 if key in cap else y - 0.75
        if sub:
            f.text(x - r - 7.6 if left else x + r + 0.6, yy, 7.0, 1.5, sub,
                   fs=7.8, al="r" if left else "l", name=f"label {key}")
        if key in cap:
            squares(key, x - r - 4.4 if left else x + r + 0.6, y - 1.2)
    put(P.K[0], "urban")
    put(P.K[1], "suburban")
    for i in (0, 1):
        put(P.H[i], " / ".join(f"{P.BCC[(P.H[i], e)][0]:.0f}"
                               for e in P.E) + " t")
        put(P.M[i], f"{cap[P.M[i]]:.0f} t")
        put(P.N[i], f"{cap[P.N[i]]:.0f} t")
        put(P.Q[i], "")
    x, y, r = spot[O]
    f.shape("OVAL", x - r, y - r, 2 * r, 2 * r, fc=SOFT["o"], ec=EDGE["o"],
            lw=1.3, name=f"node {O}")
    f.text(x - 1.6, y - 1.1, 3.2, 2.2, f"*o*_{{{O[1:]}}}", fs=9.4, al="c",
           b=True, c=INK)
    f.text(x - 6.5, y - r - 2.0, 13.0, 1.7, "Second life (*o*)", fs=8.4,
           b=True, c=EDGE["o"], al="c")
    f.text(x - 5.0, y - r - 3.7, 4.6, 1.5, f"{cap[O]:.0f} t", fs=7.8, al="r",
           name=f"label {O}")
    squares(O, x + 0.1, y - r - 3.35)

    # Every arrow has its own point of departure and its own point of arrival,
    # and stops just short of the outline.
    def edge(key, dx, side):
        x, y, r = spot[key]
        up = r if key[0] in "kq" else np.sqrt(r * r - dx * dx)
        return (x + dx, y + side * (up + 0.22))

    def flow(a, da, b, db):
        f.arrow(edge(a, da, -1), edge(b, db, 1), c=LINK, lw=0.9)
    for S, T in ((P.K, P.H), (P.H, P.M), (P.M, P.N), (P.N, P.Q)):
        d = 1.5 if S is P.M else 1.0
        for i, sg in ((0, 1), (1, -1)):
            flow(S[i], -sg * d, T[i], -sg * d)
            flow(S[i], sg * d, T[1 - i], -sg * 1.0)
    for i, sg in ((0, 1), (1, -1)):
        flow(P.M[i], 0.0, O, -sg * 0.7)
        # gated return, straight from the side of o to the side of n
        x, y, r = spot[P.N[i]]
        xo, yo, ro = spot[O]
        L = np.hypot(xo - x, yo - y)
        u = ((x - xo) / L, (y - yo) / L)
        f.arrow((xo + u[0] * (ro + 0.22), yo + u[1] * (ro + 0.22)),
                (x - u[0] * (r + 0.22), y - u[1] * (r + 0.22)), c=EDGE["o"],
                lw=1.6, dash="sysDash")
    f.text(29.9, 16.2, 5.0, 1.5, "R5 gate", fs=7.6, b=True, c=EDGE["o"],
           al="c")
    f.text(42.1, 16.2, 5.0, 1.5, "R5 gate", fs=7.6, b=True, c=EDGE["o"],
           al="c")

    f.arrow((0.6, 2.9), (4.2, 2.9), c=LINK, lw=0.9)
    f.text(4.9, 2.15, 21.5, 1.5, "flow between consecutive tiers", fs=7.6)
    f.arrow((0.6, 1.1), (4.2, 1.1), c=EDGE["o"], lw=1.6, dash="sysDash")
    f.text(4.9, 0.35, 21.5, 1.5, "return gated by R5, absent in *t*_{1}",
           fs=7.6)
    for j in range(4):
        f.shape("RECTANGLE", 28.2 + 1.0 * j, 2.5, 0.8, 0.8,
                fc=GREY if j in (1, 2) else "FFFFFF", ec=GREY,
                lw=0.6, name=f"key square {j + 1}")
    f.text(32.8, 2.15, 19.0, 1.5, "site in *A*_{/t}, periods *t*_{1} to "
           "*t*_{4}", fs=7.6)
    f.text(28.2, 0.35, 23.0, 1.5, "filled: available; open: not available",
           fs=7.6, c=GREY)
    f.text(51.8, 0.35, 12.6, 3.3, "circle area is proportional\nto capacity",
           fs=7.6, al="r")
    return f


FIGS = [framework, formulation, sankey, instance]


def build():
    prs = K.deck()
    return prs, [fn(prs) for fn in FIGS]


def render(deck, figs, outdir):
    office = os.environ.get("SOFFICE") or shutil.which("soffice")
    if not (office and shutil.which("pdftoppm")):
        print("  LibreOffice or pdftoppm not found: PNGs left unchanged")
        return
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([*office.split(), "--headless", "--convert-to", "pdf",
                        "--outdir", tmp, str(deck)], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        pdf = Path(tmp) / (Path(deck).stem + ".pdf")
        jobs = [subprocess.Popen(["pdftoppm", "-png", "-r", "300", "-f",
                                  str(i), "-l", str(i), "-singlefile",
                                  str(pdf), str(Path(tmp) / f.stem)])
                for i, f in enumerate(figs, 1)]
        for j, f in zip(jobs, figs):
            assert j.wait() == 0
            im = Image.open(Path(tmp) / f"{f.stem}.png").convert("RGB")
            y0 = round(f.y0 * 300)
            im = im.crop((0, y0, im.width, y0 + round(2 * f.H * 300)))
            im.save(outdir / f"{f.stem}.png", dpi=(600, 600), optimize=True)
            print(f"  wrote png/{f.stem}.png {im.size}")


def main(argv):
    prs, figs = build()
    bad = [b for f in figs for b in f.audit()]
    print("\n".join(bad) or "  layout audit clean")
    out = ROOT / "figures"
    (out / "png").mkdir(parents=True, exist_ok=True)
    deck = out / "editable_figures.pptx"
    prs.save(deck)
    print("  wrote", deck.relative_to(ROOT))
    if "--deck" not in argv:
        render(deck, figs, out / "png")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
