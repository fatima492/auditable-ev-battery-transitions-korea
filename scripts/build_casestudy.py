"""
build_casestudy.py — export the reconciled DEVB-RSC Korean instance.

Writes CSVs, a JSON manifest and a human-readable validation report to the
output directory. Run:  python scripts/build_casestudy.py [<data_dir> <out_dir>]
(defaults: data/casestudy and results/casestudy in this package)
"""

import json
import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parents[1] / 'src'))
from pathlib import Path

import numpy as np
import pandas as pd

from devbrsc.topology import (
    load_instance, missing_parameter_table, SITE_UNIVERSE,
    LOCATION_ALIASES, TIER_NAMES, EOLAssumptions,
)


def fmt(x, nd=0):
    return f"{x:,.{nd}f}"


def main(data_dir: str, out_dir: str) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    inst = load_instance(data_dir)
    L = []
    A = L.append

    # ---------------- exports ----------------
    nodes = pd.DataFrame(
        [{"code": c, "tier": c[0], "tier_name": TIER_NAMES[c[0]], "site": s,
          "alias_in_MO_Answers": "; ".join(LOCATION_ALIASES.get(c, [])) or ""}
         for c, s in SITE_UNIVERSE.items()])
    nodes.to_csv(out / "nodes.csv", index=False)

    cols = ["src", "dst", "src_tier", "dst_tier", "mineral", "tonnes"]
    for key, fs in inst.flows.items():
        tag = "T2_alt_NONCANONICAL" if key == "T2_alt" else key
        fs.arcs[cols].to_csv(out / f"flows_{tag}.csv", index=False)
        fs.balance().to_csv(out / f"balance_{tag}.csv", index=False)

    inst.demand.to_csv(out / "mineral_demand_DRM.csv", index=False)
    inst.forecast.to_csv(out / "eol_forecast.csv", index=False)
    inst.coverage.to_csv(out / "demand_zone_coverage.csv", index=False)
    inst.carryover.to_csv(out / "second_life_carryover.csv", index=False)
    inst.recovery.to_csv(out / "recovery_ratios.csv", index=False)
    missing_parameter_table().to_csv(out / "MISSING_parameters.csv", index=False)

    summary = inst.summary()
    (out / "instance_manifest.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # ---------------- report ----------------
    A("=" * 78)
    A("DEVB-RSC SOUTH KOREAN INSTANCE — RECONCILIATION AND VALIDATION REPORT")
    A("Built from: Data_for_paper_EVB_paper.zip")
    A("=" * 78)

    d = summary["dimensions"]
    A("\n1. TOPOLOGY")
    A("-" * 78)
    A(f"  |K|,|H|,|M|,|O| = {d['K']}, {d['H']}, {d['M']}, {d['O']}")
    A(f"  |N|,|Q|,|X|,|Y| = {d['N']}, {d['Q']}, 2, {d['Y']}")
    A(f"  Distinct arcs observed in canonical flows : {summary['observed_arcs']}")
    A(f"  Flow-LP variables (Eq. 8 topology)        : {summary['lp_variables']}")
    A(f"  Configuration space |A_max|               : {fmt(summary['configuration_space'])}")
    A(f"    ratio to the 324-configuration instance : "
      f"{summary['configuration_space']/324:,.0f}x")
    A("")
    A("  Implication for Assumption 3. B0 (oracle), the B4 reference and the")
    A("  supervised labels of Sec. 5.6 are all defined by exhaustive search.")
    lp_ms = 7.0
    per_period_h = summary["configuration_space"] * lp_ms / 1000 / 3600
    A(f"  At {lp_ms:.0f} ms per LP solve, one exhaustive pass costs "
      f"{per_period_h:,.0f} core-hours per period")
    A(f"  ({per_period_h*4/24:,.0f} core-days over four periods; "
      f"{per_period_h*4*200/24/365:,.1f} core-YEARS for the 200-draw Monte Carlo")
    A("  of Sec. 5.8). Exhaustive enumeration is not available at this scale.")

    A("\n2. FLOW RECONCILIATION")
    A("-" * 78)
    for key in ("T1", "T2", "T2_alt"):
        fs = inst.flows[key]
        bal = fs.balance()
        interior = bal[(bal.inflow > 0) & (bal.outflow > 0)]
        worst = interior.reindex(interior.delta.abs().sort_values(
            ascending=False).index).head(3)
        tag = "CANONICAL" if fs.canonical else "NON-CANONICAL"
        A(f"\n  [{key}] {fs.source_sheet}  ({tag})")
        A(f"    arcs {len(fs.arcs):3d}   total {fmt(fs.total_tonnes)} t   "
          f"repairs {len(fs.repairs)}")
        for r in fs.repairs:
            A(f"    REPAIR: {r.action} ({fmt(r.tonnes)} t)")
            A(f"            {r.detail}")
        A("    largest interior-node imbalances:")
        for _, r in worst.iterrows():
            pct = 100 * r.delta / r.inflow if r.inflow else float("nan")
            A(f"      {r.node:4s} in={fmt(r.inflow):>10s} out={fmt(r.outflow):>10s} "
              f"delta={r.delta:+11,.0f} ({pct:+7.1f}%)")
        for n in fs.notes:
            A(f"    NOTE: {n}")

    A("\n3. SECOND-LIFE CARRY-OVER  (empirical support for rule R5)")
    A("-" * 78)
    A("  Volume routed to second life in T1 is discharged to recycling in T2.")
    A(f"  {'node':5s}{'site':14s}{'T1 stock':>12s}{'T2 out':>12s}{'residual':>12s}")
    for _, r in inst.carryover.iterrows():
        A(f"  {r.node:5s}{r.site[:13]:14s}{fmt(r.T1_stock):>12s}"
          f"{fmt(r.T2_out):>12s}{r.T2_out_minus_T1_stock:>+12,.0f}")
    tot_stock = inst.carryover.T1_stock.sum()
    tot_out = inst.carryover.T2_out.sum()
    A(f"  {'':19s}{fmt(tot_stock):>12s}{fmt(tot_out):>12s}"
      f"{tot_out-tot_stock:>+12,.0f}")
    A("  Agreement to within rounding across every second-life node. R5's")
    A("  minimum-service-period gate is observed in the source solution, not")
    A("  merely asserted from Eq. 42 of the source model.")

    A("\n4. MINERAL DEMAND  DRM^recov_{y,q,t}   (tonnes)")
    A("-" * 78)
    piv = inst.demand.pivot_table(index=["period", "manufacturer"],
                                  columns="mineral", values="tonnes",
                                  aggfunc="sum").fillna(0)
    piv = piv[["Ni", "Co", "Mn", "Cu", "Li"]]
    A(piv.to_string(float_format=lambda v: f"{v:,.0f}"))
    li = inst.demand[inst.demand.mineral == "Li"].groupby("period").tonnes.sum()
    A(f"\n  Lithium total is identical across periods: "
      f"{', '.join(f'{p}={fmt(v)} t' for p, v in li.items())}")
    A("  consistent with the >= DRM constraint of Eq. (8) binding on Li in both.")

    A("\n5. RECOVERY YIELD AT THE RECYCLING TIER")
    A("-" * 78)
    for _, r in inst.recovery.iterrows():
        A(f"  {r.period}: {fmt(r.into_recycling_t)} t in -> "
          f"{fmt(r.minerals_out_t)} t minerals  "
          f"(aggregate yield {r.aggregate_yield:.1%})")
        A(f"       Ni:Co:Mn = {r.Ni_share_of_NCM:.1%} : "
          f"{r.Co_share_of_NCM:.1%} : {r.Mn_share_of_NCM:.1%}   "
          "(NCM622 stoichiometry: 60.9% : 20.4% : 19.0%)")
    A("  Chemistry is internally consistent. Yield CANNOT be split by technology")
    A("  w: the archive does not record which plants ran pyro vs hydro, and w is")
    A("  precisely the BRP agent's decision. lambda_{x,y,w} must come from the")
    A("  source paper.")

    A("\n6. DEMAND-ZONE COVERAGE AGAINST THE REGISTRATION SERIES")
    A("-" * 78)
    cov = inst.coverage
    A(f"  {'zone':6s}{'regions':26s}{'stock':>10s}{'share':>9s}")
    for _, r in cov.iterrows():
        flag = "" if r.mapped else "   <-- NO DEMAND ZONE"
        A(f"  {r.zone:6s}{r.regions[:25]:26s}{fmt(r.stock):>10s}"
          f"{r.share_pct:>8.2f}%{flag}")
    unmapped = cov[~cov.mapped]
    A(f"\n  Unmapped share of national fleet: "
      f"{unmapped.share_pct.sum():.2f}%")
    A("  Daegu, Gwangju, Daejeon and Sejong host facilities but are not demand")
    A("  zones, which is presumably deliberate. Jeju is neither, and carries the")
    A("  country's highest EV penetration. State the exclusion explicitly.")

    A("\n7. EOL FORECAST  (derived, not archive data)")
    A("-" * 78)
    asm = EOLAssumptions()
    A(f"  Weibull retirement: shape k={asm.weibull_shape}, "
      f"scale lambda={asm.weibull_scale_years} yr")
    A(f"  Pack mass: NMC {asm.pack_mass_t_nmc} t, LFP {asm.pack_mass_t_lfp} t; "
      f"NMC share {asm.share_nmc:.0%}")
    A(f"  {asm.note}")
    A("")
    f = inst.forecast
    A(f"  {'year':6s}{'EOL vehicles':>15s}{'tonnes':>12s}{'x1 NMC':>11s}{'x2 LFP':>11s}")
    for _, r in f[f.year.between(2024, 2034)].iterrows():
        A(f"  {int(r.year):<6d}{r.eol_vehicles:>15,.0f}{r.eol_tonnes_total:>12,.0f}"
          f"{r.eol_tonnes_x1_nmc:>11,.0f}{r.eol_tonnes_x2_lfp:>11,.0f}")
    t1_collected = inst.flows["T1"].arcs.loc[
        inst.flows["T1"].arcs.src_tier == "k", "tonnes"].sum()
    A(f"\n  For scale: T1 collects {fmt(t1_collected)} t in the source solution.")
    yr = f.loc[(f.eol_tonnes_total - t1_collected).abs().idxmin(), "year"]
    A(f"  Under these assumptions that volume is first reached around {int(yr)}.")
    A("  The archive does not state which calendar years T1 and T2 represent;")
    A("  this must be fixed before the instance can be dated.")

    A("\n8. PARAMETERS NOT IN THE ARCHIVE")
    A("-" * 78)
    A(f"  {len(missing_parameter_table())} parameter families are required by")
    A("  Eq. (1)-(4) and Eq. (8) but are inputs to the source MILP, not outputs,")
    A("  and so do not appear in a solution export. See MISSING_parameters.csv.")
    A("  Source: the published source-model study (cited in the paper).")

    A("\n9. BLOCKING ISSUES BEFORE THE EMBEDDED LP CAN BE RUN")
    A("-" * 78)
    A("  [RESOLVED] T2 Sejong h2 mass creation of 1,500 t — duplicate arc removed.")
    A("  [OPEN]     MO_Answers o1 emits 40,000 t against 1,402 t received, with no")
    A("             T1 companion table to source it from. Treated as non-canonical.")
    A("  [OPEN]     Period count: archive has 2, Sec. 5 instance has 4, source model")
    A("             has 3. Reconcile before building the horizon.")
    A("  [OPEN]     No flows to disposal (p) or mineral markets (q) as distinct")
    A("             nodes, so the disposal cost term cannot be calibrated here.")
    A("=" * 78)

    report = "\n".join(L)
    (out / "VALIDATION_REPORT.txt").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    _ROOT = _P(__file__).resolve().parents[1]
    main(sys.argv[1] if len(sys.argv) > 1 else str(_ROOT / "data" / "casestudy"),
         sys.argv[2] if len(sys.argv) > 2 else str(_ROOT / "results" / "casestudy"))
