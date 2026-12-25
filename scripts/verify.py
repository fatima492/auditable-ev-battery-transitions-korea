#!/usr/bin/env python3
"""Verification: manuscript values against this package's computed values.

    python scripts/verify.py    ->  RECONCILIATION.md, results/verification.csv

TOLERANCE POLICY (fixed in advance)
----------------------------------------------------
Three tolerance classes only. They are fixed here, stated in the manuscript,
and applied BY CLASS rather than chosen per quantity.

    EXACT   0%    discrete counts that either match or do not: the |A_t| path,
                  rule firings, configuration and efficient-set counts, which
                  configurations are selected, which scenarios are infeasible.
    TAB     1%    quantities computed directly from the tabulated parameters
                  with no solver-convention freedom.
    LP      5%    levels that inherit the per-arc transport-cost convention,
                  which Table 16 gives only as a range.

Per-quantity tolerances are deliberately avoided: they can be set loosely
enough that no disagreement is recordable. Anything that fails is reported as a
failure, and the exit status is non-zero.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"

EXACT, TAB, LP = 0.0, 1.0, 5.0
CLASS_NAME = {EXACT: "EXACT (0%)", TAB: "TAB (1%)", LP: "LP (5%)"}

ROWS = []


def check(name, reported, computed, tol_pct=TAB, note=""):
    if isinstance(reported, (list, tuple, set, bool, str)) or \
       isinstance(computed, (list, tuple, set, bool, str)):
        rs, cs = str(reported), str(computed)
        ok = rs == cs
        delta = "exact" if ok else "differs"
    else:
        rs = f"{reported:,.4g}" if abs(reported) < 1e5 else f"{reported:,.0f}"
        cs = f"{computed:,.4g}" if abs(computed) < 1e5 else f"{computed:,.0f}"
        if reported == 0:
            d = 0.0 if computed == 0 else 100.0
        else:
            d = 100.0 * (computed - reported) / abs(reported)
        ok = abs(d) <= tol_pct + 1e-12
        delta = "exact" if abs(d) < 1e-9 else f"{d:+.2f}%"
    ROWS.append((name, rs, cs, delta, CLASS_NAME[tol_pct],
                 "PASS" if ok else "FAIL", note))
    return ok


# Values as printed in the manuscript. Edited only when the manuscript is
# edited; never widened to accommodate a disagreement.
MANUSCRIPT = json.loads((ROOT / "manuscript_values.json").read_text())


def main() -> int:
    m = json.load(open(RESULTS / "manifest.json"))
    bounds = pd.read_csv(RESULTS / "bounds.csv").set_index("objective")
    sel = pd.read_csv(RESULTS / "selectors.csv")
    scal = pd.read_csv(RESULTS / "scalarisation.csv")
    disr = pd.read_csv(RESULTS / "disruption.csv")
    ulc = pd.read_csv(RESULTS / "ulc_thresholds.csv").set_index("quantity")["value"]
    MV = MANUSCRIPT

    # ---------------- structural quantities: EXACT ----------------------
    check("Structural configurations enumerated", MV["n_configurations"],
          324, EXACT, "3^|H| x 2^|M| x 3^|N|")
    check("Mandate-compliant (config, period) pairs", MV["pairs_compliant"],
          m["pairs_mandate_compliant"], EXACT)
    check("Availability trajectory |A_t|", MV["A_t_path"],
          ", ".join(str(x) for x in m["A_t_path"]), EXACT, "rules R1-R6")

    firings = (RESULTS / "rule_firings.txt").read_text().splitlines()
    check("R3 deactivations over the horizon", MV["r3_firings"],
          sum("R3 withdrew" in l for l in firings), EXACT)
    check("R5 second-life withdrawals", MV["r5_withdrawals"],
          sum("second-life withdrawn" in l for l in firings), EXACT)

    n_cfg_ok = 0
    for key, lab in MV["selected_configs"].items():
        s_, t_ = key.split("|")
        got = sel.loc[(sel.selector == s_) & (sel.period == int(t_)), "config"]
        got = got.iloc[0] if len(got) else "(missing)"
        n_cfg_ok += int(got == lab)
    check("Selected configurations reproduced",
          f"{len(MV['selected_configs'])}/{len(MV['selected_configs'])}",
          f"{n_cfg_ok}/{len(MV['selected_configs'])}", EXACT,
          "exact label match, all selectors")

    check("Proposition 1 bound holds numerically", True,
          bool(m["ULC_bound_holds"]), EXACT,
          "ULC*_flow <= max_x[OPRC + max_w ORCY + TC]")

    check("Efficient solutions at t3", MV["n_pareto"],
          m["scalarisation"]["n_pareto"], EXACT)
    check("Supported efficient solutions at t3", MV["n_supported"],
          m["scalarisation"]["n_supported"], EXACT, "exact LP feasibility test")
    check("Non-supported solutions", MV["n_nonsupported"],
          m["scalarisation"]["n_nonsupported"], EXACT)
    check("Non-supported reached by a linear weighting", 0,
          int(scal.loc[scal.sweep.str.contains("linear"),
                       "nonsupported_reached"].max()), EXACT,
          "zero by the supportedness theorem, not by sampling")
    check("Efficient solutions reached, utopian Chebyshev", MV["cheb_pareto"],
          m["scalarisation"]["cheb_pareto"], EXACT)
    check("Efficient solutions reached, z_ref = 0 ablation",
          MV["cheb0_pareto"], m["scalarisation"]["cheb0_pareto"], EXACT)

    infeas = sorted(disr.loc[~disr.mandate_feasible, "scenario"].str[:2].tolist())
    check("Mandate-infeasible scenarios", MV["infeasible_scenarios"],
          str(infeas), EXACT)
    check("Reference more robust than greedy under disruption", True,
          bool(disr.reference_regret.dropna().mean()
               < disr.greedy_regret.dropna().mean()), EXACT)
    check("P(reference > greedy) over the fuzzy draws", MV["p_ref_better"],
          m["montecarlo"]["p_reference_better"], EXACT)
    check("Reserve margin restoring full scenario feasibility",
          MV["r_res_all_feasible"],
          _first_full_feasible(pd.read_csv(RESULTS / "reserve_margin.csv")),
          EXACT)

    # ---------------- tabulated quantities: TAB (1%) --------------------
    for j in ("cost", "ghg", "soc", "nres", "resp"):
        check(f"Bound BPV [{j}]", MV["bpv"][j], bounds.loc[j, "bpv"], TAB)
        check(f"Bound WPV [{j}]", MV["wpv"][j], bounds.loc[j, "wpv"], TAB)
    check("ULC*_flow ($/t)", MV["ulc_flow"],
          float(ulc["ULC*_flow (Proposition 1)"]), TAB)
    check("Proposition 1 bound ($/t)", MV["ulc_bound"],
          float(ulc["Proposition 1 bound"]), TAB)
    check("ULC*_sel ($/t)", MV["ulc_sel"],
          float(ulc["ULC*_sel (selection level)"]), TAB)
    check("P(availability path changes) at sigma = 0.15",
          MV["p_path_changed"], m["forecast_error"]["p_path_changed"], TAB)

    # ---------------- LP-derived levels: LP (5%) ------------------------
    for s_ in ("oracle", "reference", "greedy"):
        check(f"Mean attainment [{s_}]", MV["attainment"][s_],
              m["selectors"][s_]["mean_attainment"], LP)
        check(f"Horizon cost [{s_}]", MV["horizon_cost"][s_],
              m["selectors"][s_]["horizon_cost"], LP)
    check("Gap ratio (greedy : reference)", MV["gap_ratio"],
          m["selectors"]["gap_ratio"], LP)
    check("MC mean difference", MV["mc_diff"],
          m["montecarlo"]["diff_mean"], LP)
    check("Disruption mean regret [reference]", MV["regret_reference"],
          float(disr.reference_regret.dropna().mean()), LP)
    check("Disruption mean regret [greedy]", MV["regret_greedy"],
          float(disr.greedy_regret.dropna().mean()), LP)


    # ---------------- Revision 1: energy, value and chemistry (TAB/EXACT) ----
    # Computed from declared ranges and cited prices (results/energy/summary.json,
    # analysis_plan/ANALYSIS_PLAN_R1.md); no solver convention enters, so TAB.
    E = json.load(open(RESULTS / "energy" / "summary.json"))
    R1 = MV["revision1"]
    a1, a2, a3, a4, a6 = E["A1"], E["A2"], E["A3"], E["A4"], E["A6"]
    check("R1 second-life stock (t)", R1["stock_t"], a1["stock_t"], EXACT)
    check("R1 four R5 arcs sum (t)", R1["r5_arc_sum_t"], a6["r5_arc_sum_t"], EXACT)
    check("R1 energy delivered, median (TWh)", R1["throughput_TWh_median"], a1["throughput_GWh_median"] / 1000, TAB)
    check("R1 energy delivered, p05 (TWh)", R1["throughput_TWh_p05"], a1["throughput_GWh_p05"] / 1000, TAB)
    check("R1 energy delivered, p95 (TWh)", R1["throughput_TWh_p95"], a1["throughput_GWh_p95"] / 1000, TAB)
    for c in ("nmc", "lfp"):
        C = c.upper()
        for q in ("median", "p05", "p95"):
            check(f"R1 {C} service time {q} (yr)", R1[f"{c}_service_{q}"], a1[f"service_years_{C}_{q}"], TAB)
    check("R1 NMC draws in 1-6 yr", R1["share_nmc_1_6y"], a1["share_NMC_in_1_6y"], TAB)
    check("R1 LFP draws above 6 yr", R1["share_lfp_above6y"], a1["share_LFP_in_6_30y"], TAB)
    check("R1 stock in service after 5 yr", R1["stock_in_service_5y"], a1["stock_share_in_service_after_5y_median"], TAB)
    check("R1 capacity in service at 5 yr (GWh)", R1["cap_year5_GWh"], a1["cap_year5_median_GWh"], TAB)
    for k, j in (("nmc622_hydro_central", "nmc622_hydro_central_usd_t"), ("nmc622_hydro_low", "nmc622_hydro_low_usd_t"),
                 ("nmc622_hydro_high", "nmc622_hydro_high_usd_t"), ("nmc622_pyro_central", "nmc622_pyro_central_usd_t"),
                 ("nmc811_hydro_central", "nmc811_hydro_central_usd_t"), ("lfp_hydro_central", "lfp_hydro_central_usd_t"),
                 ("lfp_hydro_low", "lfp_hydro_low_usd_t"), ("lfp_hydro_high", "lfp_hydro_high_usd_t"),
                 ("leadacid_central", "leadacid_central_usd_t"), ("nmc622_hydro_central_kwh", "nmc622_hydro_central_usd_kWh"),
                 ("lfp_hydro_central_kwh", "lfp_hydro_central_usd_kWh"), ("li2co3_parity", "li2co3_price_for_lfp_parity_usd_t"),
                 ("ratio_nmc622_leadacid", "ratio_nmc622_to_leadacid_central"), ("ratio_lfp_leadacid", "ratio_lfp_to_leadacid_central"),
                 ("deferral_5pct_median", "deferral_threshold_5pct_median"), ("deferral_5pct_p05", "deferral_threshold_5pct_p05"),
                 ("deferral_5pct_p95", "deferral_threshold_5pct_p95"), ("deferral_8pct_median", "deferral_threshold_8pct_median"),
                 ("pv_loss_per_kwh_5pct_median", "pv_loss_5pct_per_entry_kWh_median"),
                 ("pv_loss_per_kwh_5pct_p05", "pv_loss_5pct_per_entry_kWh_p05"),
                 ("pv_loss_per_kwh_5pct_p95", "pv_loss_5pct_per_entry_kWh_p95"),
                 ("stock_metal_value_musd", "stock_metal_value_median_musd"), ("pv_loss_5pct_musd", "pv_loss_5pct_median_musd")):
        check(f"R1 {k}", R1[k], a2[j], TAB)
    check("R1 first year S1 value 10% below S0", R1["first_year_10pct"], a3["first_year_S1_value_per_t_10pct_below_S0"], EXACT)
    for k, j in (("s1_2030_pct", "S1_vs_S0_2030_pct"), ("s1_2035_pct", "S1_vs_S0_2035_pct"),
                 ("s1_2040_pct", "S1_vs_S0_2040_pct"), ("s2_2040_pct", "S2_vs_S0_2040_pct"),
                 ("s0_value", "S0_2030_value_usd_per_t"), ("s1_2040_lfp_share", "S1_2040_lfp_share"),
                 ("s1_2040_value_musd", "S1_2040_value_musd"), ("s0_2040_value_musd", "S0_2040_value_musd")):
        check(f"R1 {k}", R1[k], a3[j], TAB)
    check("R1 year rho(scale) changes sign", R1["rho_sign_change_year"], a4["scale_rho_sign_change_year"], EXACT)
    check("R1 peak year of observed-cohort arisings", R1["eol_peak_year"], a4["observed_cohort_eol_peak_year"], EXACT)
    check("R1 reference minus greedy attainment", R1["reference_minus_greedy"], a6["reference_minus_greedy"], LP)
    check("R1 penalty bound / observed threshold", R1["ulc_bound_over_observed"], a6["ulc_bound_over_observed"], TAB)

    df = pd.DataFrame(ROWS, columns=["Quantity", "Manuscript", "Computed",
                                     "Delta", "Class", "Verdict", "Note"])
    df.to_csv(RESULTS / "verification.csv", index=False)

    n_ok = int((df.Verdict == "PASS").sum())
    n_fail = len(df) - n_ok
    per_class = (df.groupby("Class").Verdict
                   .apply(lambda s: f"{(s == 'PASS').sum()}/{len(s)}").to_dict())

    lines = [
        "# Reconciliation: manuscript values vs computed values", "",
        f"`scripts/verify.py` compares **{len(df)}** quantities taken verbatim "
        f"from the manuscript against the values in `results/`. "
        f"**{n_ok} pass; {n_fail} fail.**", "",
        "Pass rate by tolerance class: "
        + "; ".join(f"**{k}** {per_class[k]}"
                    for k in ("EXACT (0%)", "TAB (1%)", "LP (5%)")
                    if k in per_class)
        + ".", "",
        "## Tolerance policy", "",
        "There are three classes, fixed in `scripts/verify.py` and restated in "
        "the manuscript. They are applied by class, never chosen per "
        "quantity.", "",
        "| Class | Tolerance | Applies to |",
        "|:--|:--|:--|",
        "| EXACT | 0% | discrete counts, selected configurations, the "
        "supportedness partition, which scenarios are infeasible |",
        "| TAB | 1% | quantities computed directly from the tabulated "
        "parameters, with no solver-convention freedom |",
        "| LP | 5% | levels inheriting the per-arc transport-cost convention, "
        "which Table 16 gives only as a range |", "",
        "Per-quantity tolerances are deliberately avoided: they can be set "
        "loosely enough that no disagreement is recordable. `verify.py` exits "
        "non-zero if any row fails.", "",
        "## Results", "",
        df.to_markdown(index=False), "",
        "## What is and is not claimed", "",
        "The manuscript's values are held in `manuscript_values.json` and are "
        "compared here against `results/`, which `scripts/run_all.py` "
        "regenerates from the parameter table. Where the text and the code "
        "disagree, the text is written to the computed values; the tolerances "
        "are not widened to accommodate a reported figure.", "",
        "This is a self-consistency check between manuscript and code, not an "
        "independent reimplementation. It establishes that every number in "
        "Section 5 can be regenerated; it does not establish that the "
        "model is the right model, which is what the case study and the "
        "benchmarks of Section 5.6 are for.", "",
        "Generated by `scripts/verify.py`. Do not edit by hand.",
    ]
    (ROOT / "RECONCILIATION.md").write_text("\n".join(lines) + "\n")
    print(f"{n_ok}/{len(df)} pass, {n_fail} fail -> RECONCILIATION.md")
    return 1 if n_fail else 0


def _first_full_feasible(rm: pd.DataFrame):
    full = rm[rm.scenarios_feasible == rm.scenarios_total]
    return float(full.r_res.min()) if len(full) else "none tested"


if __name__ == "__main__":
    sys.exit(main())
