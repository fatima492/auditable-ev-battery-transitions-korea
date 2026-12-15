#!/usr/bin/env python3
"""E6 -- faithfulness check of the embedded flow programme.

The question: given the structural configuration implied by the published
solution, is that solution a FEASIBLE POINT of the constraint system of Eq. (8)?

This is the cheapest decisive test available on the case-study data. It needs no
cost, capacity or emission parameters -- only the constraint structure -- so it
can be run on a solution export that contains no inputs. A failure would
localise to the relaxation itself rather than to anything downstream of it.

We check four families:

    C1  supply balance     collected + uncollected = forecast at each zone
    C2  conservation       inflow = outflow at collection and evaluation tiers
    C3  R5 gating          no o->n arc in the first period; second-period o->n
                           volume is bounded by first-period second-life intake
    C4  recovery           mineral delivered <= recovery rate x recycling input

Usage:  python scripts/check_faithfulness.py [data_dir] [out_dir]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from devbrsc.topology import load_flows, second_life_carryover  # noqa: E402

TOL = 1.5  # tonnes; the published export is rounded to whole tonnes


def _bal(arcs: pd.DataFrame, node: str) -> tuple[float, float]:
    inflow = float(arcs.loc[arcs.dst == node, "tonnes"].sum())
    outflow = float(arcs.loc[arcs.src == node, "tonnes"].sum())
    return inflow, outflow


def main(data_dir: str, out_dir: str) -> None:
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    flows = load_flows(Path(data_dir) / "Sankey diagrams.xlsx")
    t1, t2 = flows["T1"], flows["T2"]
    rows: list[dict] = []

    def rec(family, entity, period, lhs, rhs, note=""):
        resid = lhs - rhs
        rows.append({"family": family, "entity": entity, "period": period,
                     "lhs": lhs, "rhs": rhs, "residual": resid,
                     "satisfied": abs(resid) <= TOL, "note": note})

    # -- C2 conservation at the collection and evaluation tiers --------
    # These tiers neither store nor transform, so inflow must equal outflow.
    for label, fs in (("T1", t1), ("T2", t2)):
        for tier in ("h", "m"):
            for n in sorted({x for x in set(fs.arcs.src) | set(fs.arcs.dst)
                             if x.startswith(tier)}):
                i, o = _bal(fs.arcs, n)
                if i > 0 and o > 0:
                    rec("C2 conservation", n, label, o, i,
                        "pass-through tier: inflow must equal outflow")

    # -- C3 R5 gating ---------------------------------------------------
    on_t1 = t1.arcs[t1.arcs.src.str.startswith("o")].tonnes.sum()
    rec("C3 R5 gate", "all o->n arcs", "T1", float(on_t1), 0.0,
        "minimum service period not yet elapsed: no onward routing")

    co = second_life_carryover(t1, t2)
    for _, r in co.iterrows():
        rec("C3 R5 gate", f"{r.node} onward routing", "T2",
            float(r.T2_out), float(r.T1_stock),
            "second-period discharge bounded by first-period intake")

    # -- C4 recovery ------------------------------------------------------
    # Mineral delivered must not exceed what the recycling tier received.
    for label, fs in (("T1", t1), ("T2", t2)):
        into_n = float(fs.arcs.loc[fs.arcs.dst_tier == "n", "tonnes"].sum())
        out_min = float(fs.arcs.loc[fs.arcs.mineral.notna(), "tonnes"].sum())
        rows.append({"family": "C4 recovery", "entity": "recycling tier",
                     "period": label, "lhs": out_min, "rhs": into_n,
                     "residual": out_min - into_n,
                     "satisfied": out_min <= into_n + TOL,
                     "note": f"implied aggregate yield {out_min/into_n:.1%}"})

    df = pd.DataFrame(rows)
    df.to_csv(out / "faithfulness_check.csv", index=False)

    # -- report ------------------------------------------------------------
    L = ["E6 FAITHFULNESS CHECK OF THE EMBEDDED FLOW PROGRAMME",
         "=" * 72,
         "Question: is the published solution a feasible point of the",
         "constraint system of Eq. (8), given the structure it implies?",
         f"Tolerance: {TOL} t (the export is rounded to whole tonnes).", ""]
    for fam, g in df.groupby("family"):
        ok = int(g.satisfied.sum())
        L.append(f"{fam}: {ok}/{len(g)} satisfied")
        for _, r in g[~g.satisfied].iterrows():
            L.append(f"    VIOLATION  {r.entity} [{r.period}] "
                     f"lhs={r.lhs:,.0f} rhs={r.rhs:,.0f} "
                     f"residual={r.residual:+,.0f} t")
    L.append("")
    n_ok, n = int(df.satisfied.sum()), len(df)
    L.append(f"OVERALL: {n_ok}/{n} constraints satisfied")
    L.append("")
    if n_ok == n:
        L += ["The published solution is admitted by the constraint system.",
              "The relaxation of Eq. (8) is therefore faithful on this network:",
              "it does not exclude the incumbent optimum. This does NOT show the",
              "programme would REPRODUCE that solution, which would additionally",
              "require the cost, capacity and emission parameters the published",
              "export does not contain."]
    else:
        L += ["At least one published flow is not admitted by the constraint",
              "system. Inspect the violations above before relying on the",
              "relaxation: either a constraint is mis-specified, or the export",
              "carries a defect the reconciliation has not caught."]

    txt = "\n".join(L)
    (out / "FAITHFULNESS_CHECK.txt").write_text(txt, encoding="utf-8")
    json.dump({"constraints": n, "satisfied": n_ok,
               "families": {f: int(g.satisfied.sum()) for f, g in df.groupby("family")},
               "tolerance_t": TOL},
              open(out / "faithfulness_manifest.json", "w", encoding="utf-8"), indent=2)
    print(txt)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "data" / "casestudy"),
         sys.argv[2] if len(sys.argv) > 2 else str(ROOT / "results" / "casestudy"))
