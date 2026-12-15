#!/usr/bin/env python3
"""project_2040.py -- extend the observed supply pattern to a 2040 policy horizon.

WHAT IS DATA AND WHAT IS NOT
----------------------------
Observed:   monthly EV registrations for South Korea, January 2014 to October
            2025 (142 observations, 17 regions). Net annual additions are used
            as a proxy for new registrations.
Modelled:   end-of-life arrivals, by convolving each cohort with a Weibull
            retirement hazard. This is the model already used in the paper.
Assumed:    new registrations after 2025. NOTHING in the archive constrains
            these, so they are supplied here as three explicit scenarios and
            everything downstream of 2025 inherits that status.

The output is therefore a conditional projection, not a forecast: it says what
the end-of-life stream would look like IF adoption follows each stated path. It
is fit for sizing policy options and for identifying when a capacity decision
must be taken; it is not evidence about what will happen.

Usage:  python scripts/project_2040.py [out_dir]
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from devbrsc.topology import EOLAssumptions, load_registrations  # noqa: E402

DATA = ROOT / "data" / "casestudy"
LAST_OBS = 2025
HORIZON = 2040


@dataclass
class Scenario:
    """An adoption path for new EV registrations after the observed series.

    Registrations are grown logistically toward a saturation level, which is
    how vehicle-fleet transitions are usually represented: early exponential
    growth, an inflection, then a plateau as the addressable market fills.
    """
    name: str
    label: str
    peak_annual: float      # registrations per year at the plateau
    inflection: int         # year of fastest growth
    steepness: float        # logistic rate
    note: str


SCENARIOS = [
    Scenario("low", "Low adoption", 220_000, 2029, 0.34,
             "plateau near 1.3x the 2025 level; slow policy support"),
    Scenario("central", "Central adoption", 340_000, 2031, 0.30,
             "plateau near 2x the 2025 level; current trajectory sustained"),
    Scenario("high", "High adoption", 480_000, 2032, 0.28,
             "plateau near 3x the 2025 level; strong mandate-driven uptake"),
]


def observed_inflow() -> pd.Series:
    reg = load_registrations(DATA / "2014-2025 Electric vehicles registration in Korea.xls")
    reg = reg.copy()
    reg["net"] = reg["National Total"].diff()
    a = reg.groupby(reg.date.dt.year)["net"].sum().dropna()
    return a[(a.index >= 2014) & (a.index <= LAST_OBS)]


def projected_inflow(sc: Scenario, base: float) -> pd.Series:
    """Logistic path from the last observed year to the plateau."""
    years = np.arange(LAST_OBS + 1, HORIZON + 1)
    logit = 1.0 / (1.0 + np.exp(-sc.steepness * (years - sc.inflection)))
    logit0 = 1.0 / (1.0 + np.exp(-sc.steepness * (LAST_OBS - sc.inflection)))
    # rescale so the path starts at the last observed level, not at the curve
    path = base + (sc.peak_annual - base) * (logit - logit0) / (1 - logit0)
    return pd.Series(path, index=years)


def eol_from_cohorts(inflow: pd.Series, asm: EOLAssumptions) -> pd.Series:
    """Convolve cohorts with the Weibull retirement hazard."""
    k, lam = asm.weibull_shape, asm.weibull_scale_years
    surv = lambda a: float(np.exp(-((max(a, 0.0) / lam) ** k)))
    pdf = {a: surv(a - 1) - surv(a) for a in range(1, 45)}
    out = {y: 0.0 for y in range(2014, HORIZON + 1)}
    for cohort, n in inflow.items():
        for a, p in pdf.items():
            y = int(cohort) + a
            if y in out:
                out[y] += float(n) * p
    return pd.Series(out).sort_index()


def main(out_dir: str) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    asm = EOLAssumptions()
    pack_t = (asm.share_nmc * asm.pack_mass_t_nmc
              + (1 - asm.share_nmc) * asm.pack_mass_t_lfp)

    obs = observed_inflow()
    base = float(obs.loc[LAST_OBS])

    # mineral yields per tonne of recycling input, reconciled from the archive
    rr = pd.read_csv(ROOT / "results" / "casestudy" / "recovery_ratios.csv")
    t1 = rr[rr.period == "T1"].iloc[0]
    yields = {m: float(t1[f"{m}_t"]) / float(t1.into_recycling_t)
              for m in ("Ni", "Co", "Mn", "Cu", "Li")}

    frames, rows = {}, []
    for sc in SCENARIOS:
        inflow = pd.concat([obs, projected_inflow(sc, base)])
        veh = eol_from_cohorts(inflow, asm)
        df = pd.DataFrame({
            "year": veh.index,
            "new_registrations": [float(inflow.get(y, np.nan)) for y in veh.index],
            "eol_vehicles": veh.to_numpy(),
            "eol_tonnes": veh.to_numpy() * pack_t,
        })
        df["basis"] = ["observed cohorts" if y <= LAST_OBS else "assumed cohorts"
                       for y in df.year]
        for m, y in yields.items():
            df[f"{m}_t"] = df.eol_tonnes * y
        df.to_csv(out / f"projection_{sc.name}.csv", index=False)
        frames[sc.name] = df
        for y in (2025, 2030, 2035, 2040):
            r = df[df.year == y].iloc[0]
            rows.append({"scenario": sc.name, "year": y,
                         "eol_tonnes": r.eol_tonnes,
                         "eol_vehicles": r.eol_vehicles,
                         **{f"{m}_t": r[f"{m}_t"] for m in yields}})

    milestones = pd.DataFrame(rows)
    milestones.to_csv(out / "milestones.csv", index=False)

    # Installed capacity is NOT in the export (MISSING_parameters.csv, row 1).
    # The only defensible network benchmark is the largest recycling-tier
    # throughput the published solution demonstrates in a single period (T2).
    # Realised throughput is a LOWER bound on per-period capacity, so the year
    # arisings exceed it is the earliest year the demonstrated throughput would
    # be insufficient, not the year capacity is exhausted. The comparison also
    # assumes one published period spans one year, which the export does not
    # state. (The earlier value, 78,375 t, summed throughput over both periods.)
    cap_t = 66_453.0     # T2 recycling-tier inflow, recovery_ratios.csv
    cen = frames["central"]
    gap = cen[["year", "eol_tonnes"]].copy()
    gap["installed_capacity_t"] = cap_t
    gap["utilisation"] = gap.eol_tonnes / cap_t
    gap["shortfall_t"] = (gap.eol_tonnes - cap_t).clip(lower=0)
    gap.to_csv(out / "capacity_gap.csv", index=False)
    breach = gap[gap.eol_tonnes > cap_t]
    breach_year = int(breach.year.iloc[0]) if len(breach) else None

    manifest = {
        "observed_through": LAST_OBS,
        "horizon": HORIZON,
        "status": "conditional projection; every year after "
                  f"{LAST_OBS} rests on an assumed adoption path",
        "assumptions": {**{k: v for k, v in asdict(asm).items() if k != "note"},
                        "pack_mass_t_weighted": pack_t,
                        "demonstrated_recycling_throughput_t": cap_t,
                        "throughput_basis": "largest single-period recycling throughput in the published solution (T2); lower bound on capacity; assumes one period = one year"},
        "scenarios": [asdict(s) for s in SCENARIOS],
        "mineral_yield_per_t_input": yields,
        "throughput_exceedance_year_central": breach_year,
        "eol_2040_t": {k: float(v[v.year == 2040].eol_tonnes.iloc[0])
                       for k, v in frames.items()},
    }
    json.dump(manifest, open(out / "manifest.json", "w", encoding="utf-8"), indent=2)

    # ---- impact domains: one quantity per domain, with its evidential basis
    cum = cen[(cen.year >= 2026) & (cen.year <= HORIZON)]
    bounds = pd.read_csv(ROOT / "results" / "bounds.csv").set_index("objective")
    ghg_lo = float(bounds.loc["ghg", "bpv"]); ghg_hi = float(bounds.loc["ghg", "wpv"])
    reg = pd.read_csv(ROOT / "results" / "casestudy" / "transition_register.csv")
    # arc-level activations only: the eleven the paper reports, of which four
    # are eligibility transitions in which no facility opened
    arcs = reg[reg.entity.str.contains("->", regex=False)]
    elig = arcs[(arcs.change_class == "ELIGIBILITY") & (arcs.delta_mu == 1)]
    acts = arcs[arcs.delta_mu == 1]
    domains = [
        {"domain": "Critical mineral security",
         "quantity": "recovered Ni+Co+Mn+Cu+Li, cumulative 2026-2040",
         "value": float(sum(cum[f"{m}_t"].sum() for m in yields)),
         "unit": "t", "basis": "assumed adoption; observed yields",
         "headline": f"{cum.Li_t.sum():,.0f} t Li cumulative"},
        {"domain": "Recycling throughput and timing",
         "quantity": "first year annual arisings exceed demonstrated single-period recycling throughput, central path",
         "value": float(breach_year) if breach_year else float("nan"),
         "unit": "year", "basis": "assumed adoption; throughput observed in the published solution; one period assumed to be one year",
         "headline": f"{cen.loc[cen.year == HORIZON, 'eol_tonnes'].iloc[0] / cap_t:.0%} of demonstrated throughput in {HORIZON}"},
        {"domain": "Climate and environment",
         "quantity": "spread in horizon GHG across configurations",
         "value": ghg_hi / ghg_lo, "unit": "ratio",
         "basis": "modelled from tabulated emission factors; "
                  "VERIFICATION INSTANCE ONLY, not the case-study network",
         # bounds.csv is the BPV/WPV envelope of the 324-configuration
         # instance and is in KILOGRAMMES (params.py: BCC/BEC/BRP GHG in kg,
         # ERCY and ESL in kg/t) over 450 t of horizon throughput. It is not a
         # national quantity and must not be reported in tonnes.
         "headline": f"{ghg_lo:,.0f}-{ghg_hi:,.0f} kg CO2e (instance)"},
        {"domain": "Regulatory governance",
         "quantity": "activations misclassified by a raw solution difference",
         "value": float(len(elig)), "unit": f"of {len(acts)}",
         "basis": "observed, from the published solution",
         "headline": f"{elig.flow_after.sum():,.0f} t reclassified"},
    ]
    pd.DataFrame(domains).to_csv(out / "impact_domains.csv", index=False)
    for m in yields:
        manifest.setdefault("cumulative_2026_2040_t", {})[m] = float(cum[f"{m}_t"].sum())
    json.dump(manifest, open(out / "manifest.json", "w", encoding="utf-8"), indent=2)

    L = ["EV BATTERY END-OF-LIFE SUPPLY: OBSERVED 2014-2025, PROJECTED TO 2040",
         "=" * 74, "",
         f"Observed registrations 2014-{LAST_OBS}; adoption after {LAST_OBS} is",
         "ASSUMED under three scenarios. Everything below for a year after",
         f"{LAST_OBS} is conditional on those assumptions.", "",
         f"{'year':>6}  {'low (t)':>12}  {'central (t)':>12}  {'high (t)':>12}"]
    for y in (2025, 2030, 2035, 2040):
        vals = [frames[s.name].loc[frames[s.name].year == y, "eol_tonnes"].iloc[0]
                for s in SCENARIOS]
        L.append(f"{y:>6}  {vals[0]:>12,.0f}  {vals[1]:>12,.0f}  {vals[2]:>12,.0f}")
    L += ["",
          f"Largest single-period recycling throughput in the published solution: {cap_t:,.0f} t",
          "(a lower bound on capacity; installed capacity is not in the export)",
          f"Central-path annual arisings first exceed it in: {breach_year}",
          "(assumes one published period spans one year)",
          "",
          "Read this as a sizing exercise, not a forecast."]
    txt = "\n".join(L)
    (out / "PROJECTION_2040.txt").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "results" / "policy"))
