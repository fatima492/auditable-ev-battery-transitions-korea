#!/usr/bin/env python3
"""Flows of the material-flow Sankey (second period of the case study).

This module reads the solved flows and returns the links; the diagram itself is
drawn by `sankey()` in scripts/pptx_figures.py.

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

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "results" / "casestudy"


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
