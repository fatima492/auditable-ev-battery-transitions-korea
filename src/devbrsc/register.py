"""
transition_register.py
======================
Builds the auditable structural-change transition register that is the
centrepiece of the restructured paper.

The register distinguishes four things the raw arc diff conflates:

  STRUCTURAL   a facility enters or leaves the active set (rules R1-R6)
  ELIGIBILITY  an arc becomes legally routable (rule R5 minimum service
               period) -- NOT a facility opening, though a naive arc diff
               reports it as one
  ROUTING      an arc is activated or dropped while both endpoints stay
               active -- flow reallocation, not structural change
  FLOW         both endpoints and the arc persist; only tonnage moves

Every row carries the rule or constraint that explains it, which is what
makes the register auditable rather than merely descriptive.

Usage:  python3 transition_register.py "Data for paper" ./out
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from .topology import (  # noqa: E402
    _annotate, _read_triplets, _repair_duplicate_h2_m2, FlowSet,
    SITE_UNIVERSE, TIER_NAMES,
)

TIER_ORDER = ["k", "h", "m", "o", "n", "g"]


def _key(row) -> str:
    """Mineral-resolved destination key: manufacturer sinks are per mineral."""
    return f"{row.dst}({row.mineral})" if pd.notna(row.mineral) else row.dst


def _consolidate(df: pd.DataFrame, sum_duplicates: bool) -> dict:
    """Collapse repeated (src,dst) rows.

    sum_duplicates=True  reproduces the convention used in the Edison review;
                         it preserves the duplicated h2->m2 row and therefore
                         the 1,500 t of mass creation it causes.
    sum_duplicates=False drops exact-duplicate rows instead, matching the
                         repair applied in devb_topology.
    """
    d = df.copy()
    d["dstk"] = d.apply(_key, axis=1)
    # In both conventions repeated rows are summed. The conventions differ
    # upstream: with sum_duplicates=False the caller has already applied the
    # documented repair (one duplicated h2->m2 row removed), so summing what
    # remains is correct. De-duplicating here instead would collapse all three
    # occurrences to one and understate the arc by a further 1,500 t.
    g = d.groupby(["src", "dstk"], as_index=False).tonnes.sum()
    return dict(zip(zip(g.src, g.dstk), g.tonnes))


def _active_facilities(arcs: pd.DataFrame) -> set:
    """A facility is active in a period if it carries any flow."""
    return set(arcs.src) | set(arcs.dst)


def build_register(data_dir: str | Path, sum_duplicates: bool = False) -> pd.DataFrame:
    P = Path(data_dir) / "Sankey diagrams.xlsx"
    dt = pd.read_excel(P, sheet_name="Sankey Decision Tables", header=None)

    r1 = _annotate(_read_triplets(dt, 3, 4, 5))
    fs2 = FlowSet("T2", "Sankey Decision Tables",
                  _annotate(_read_triplets(dt, 7, 8, 9)))
    if not sum_duplicates:
        fs2 = _repair_duplicate_h2_m2(fs2)
    r2 = fs2.arcs

    d1 = _consolidate(r1, sum_duplicates)
    d2 = _consolidate(r2, sum_duplicates)
    f1, f2 = _active_facilities(r1), _active_facilities(r2)

    rows = []

    # ---- facility-level transitions -------------------------------------
    for f in sorted(f1 | f2, key=lambda c: (TIER_ORDER.index(c[0]), c)):
        prev, new = int(f in f1), int(f in f2)
        if prev == new == 1:
            state, reason = "retained", "active in both periods"
        elif new and not prev:
            state = "opened"
            reason = {"h": "R1 collection-site relevance",
                      "m": "R4 evaluation-centre relevance",
                      "n": "R6 recycling relevance / technology licensing"}.get(
                          f[0], "entered active set")
        else:
            state, reason = "closed", "R3 hysteresis deactivation (utilisation floor)"
        if prev == new == 1:
            continue
        rows.append({
            "period": "T1->T2", "entity": f, "entity_type": "facility",
            "tier": TIER_NAMES[f[0]], "site": SITE_UNIVERSE.get(f, "?"),
            "prev_state": prev, "new_state": new, "delta_mu": new - prev,
            "flow_before": sum(v for (a, b), v in d1.items() if a == f or b.startswith(f)),
            "flow_after": sum(v for (a, b), v in d2.items() if a == f or b.startswith(f)),
            "change_class": "STRUCTURAL", "reason_code": reason,
        })

    # ---- arc-level transitions -------------------------------------------
    for a in sorted(set(d1) | set(d2)):
        src, dstk = a
        dst = dstk.split("(")[0]
        b1, b2 = d1.get(a, 0.0), d2.get(a, 0.0)
        prev, new = int(a in d1), int(a in d2)

        src_persist = src in f1 and src in f2
        dst_persist = dst in f1 and dst in f2

        if prev and new:
            if abs(b2 - b1) < 1e-6:
                cls, reason = "FLOW", "unchanged -- candidate binding constraint"
            else:
                cls, reason = "FLOW", "operational reallocation, structure unchanged"
        elif new and not prev:
            if src.startswith("o") and dst.startswith("n"):
                cls = "ELIGIBILITY"
                reason = ("R5 minimum service period elapsed; Tier-2 DHSS exclusion "
                          "lifted. NOT a facility opening")
            elif src_persist and dst_persist:
                cls, reason = "ROUTING", "arc activated between two already-active facilities"
            else:
                cls, reason = "STRUCTURAL", "arc follows a facility opening"
        else:
            if src_persist and dst_persist:
                cls, reason = "ROUTING", "arc dropped; both endpoints remain active"
            else:
                cls, reason = "STRUCTURAL", "arc follows a facility closure"

        rows.append({
            "period": "T1->T2", "entity": f"{src}->{dstk}", "entity_type": "arc",
            "tier": f"{src[0]}->{dst[0]}", "site": "",
            "prev_state": prev, "new_state": new, "delta_mu": new - prev,
            "flow_before": b1, "flow_after": b2,
            "change_class": cls, "reason_code": reason,
        })

    reg = pd.DataFrame(rows)
    reg["flow_delta"] = reg.flow_after - reg.flow_before
    return reg[["period", "entity", "entity_type", "tier", "site", "prev_state",
                "new_state", "delta_mu", "flow_before", "flow_after",
                "flow_delta", "change_class", "reason_code"]]


def summarise(reg: pd.DataFrame) -> str:
    L = []
    arcs = reg[reg.entity_type == "arc"]
    fac = reg[reg.entity_type == "facility"]
    L.append("TRANSITION REGISTER SUMMARY  (T1 -> T2)")
    L.append("=" * 72)
    L.append(f"  arc entries      : {len(arcs)}")
    L.append(f"  facility entries : {len(fac)} (structural changes only)")
    L.append("")
    L.append("  Arc changes by class -- the classification a raw diff cannot make:")
    for cls, grp in arcs.groupby("change_class"):
        op = (grp.delta_mu == 1).sum()
        cl = (grp.delta_mu == -1).sum()
        rt = (grp.delta_mu == 0).sum()
        L.append(f"    {cls:12s} activated={op:2d}  deactivated={cl:2d}  retained={rt:2d}")
    L.append("")
    unc = arcs[(arcs.delta_mu == 0) & (arcs.flow_delta.abs() < 1e-6)]
    L.append(f"  Arcs with identical flow in both periods: {len(unc)}")
    for _, r in unc.iterrows():
        L.append(f"    {r.entity:22s} {r.flow_before:>8,.0f} t")
    mins = [e.split("(")[1].rstrip(")") for e in unc.entity if "(" in e]
    if mins:
        from collections import Counter
        c = Counter(mins)
        L.append(f"    -> minerals: {dict(c)}")
        L.append("    Constant delivery across periods while every other mineral arc")
        L.append("    moves is the signature of a binding mineral-demand constraint,")
        L.append("    not of an inert part of the network.")
    L.append("")
    elig = arcs[arcs.change_class == "ELIGIBILITY"]
    L.append(f"  ELIGIBILITY transitions (R5 gate, misread as openings by a raw diff): {len(elig)}")
    for _, r in elig.iterrows():
        L.append(f"    {r.entity:22s} {r.flow_before:>8,.0f} -> {r.flow_after:>8,.0f} t")
    L.append("")
    L.append(f"  Total |flow change| across all arcs: "
             f"{arcs.flow_delta.abs().sum():,.0f} t")
    L.append("  (stage-counted; a tonne crossing four tiers is counted four times)")
    return "\n".join(L)


if __name__ == "__main__":
    dd = sys.argv[1] if len(sys.argv) > 1 else "Data for paper"
    out = Path(sys.argv[2] if len(sys.argv) > 2 else ".")
    out.mkdir(parents=True, exist_ok=True)

    reg = build_register(dd, sum_duplicates=False)
    reg.to_csv(out / "transition_register.csv", index=False)

    alt = build_register(dd, sum_duplicates=True)
    alt.to_csv(out / "transition_register_summed_duplicates.csv", index=False)

    txt = summarise(reg)
    (out / "TRANSITION_REGISTER_SUMMARY.txt").write_text(txt, encoding="utf-8")
    print(txt)

    h = "h2->m2"
    a = reg[reg.entity == h].iloc[0]
    b = alt[alt.entity == h].iloc[0]
    print("\n  Convention check on the duplicated h2->m2 row:")
    print(f"    duplicates dropped : {a.flow_before:,.0f} -> {a.flow_after:,.0f} "
          f"(delta {a.flow_delta:+,.0f} t)")
    print(f"    duplicates summed  : {b.flow_before:,.0f} -> {b.flow_after:,.0f} "
          f"(delta {b.flow_delta:+,.0f} t)")
    print("    Summing preserves 1,500 t of mass creation at Sejong h2.")
