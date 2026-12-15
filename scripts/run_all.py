#!/usr/bin/env python3
"""Run every experiment reported in the manuscript and write results/*.csv.

    python scripts/run_all.py [--quick]

Deterministic: all sampling is seeded from SEED below.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from devbrsc import params as P                    # noqa: E402
from devbrsc import rules as R                     # noqa: E402
from devbrsc.flowlp import FlowLP                  # noqa: E402
from devbrsc.objectives import OBJECTIVES, evaluate, mean_attainment  # noqa: E402
from devbrsc.experiments import (BALANCED, compute_bounds, greedy,     # noqa: E402
                                 objective_optimal, run_horizon,
                                 scalarisation_study, ulc_threshold,
                                 ulc_threshold_flow, ulc_bound_flow,
                                 reserve_margin_sweep, forecast_error_study,
                                 revenue_variant)
from devbrsc.scaling import time_scales                                # noqa: E402

SEED = 20260827
OUT = ROOT / "results"


def mandate_reachable(forecast, disabled_at=None) -> bool:
    """True when, in every period, at least one configuration available under
    R1-R6 collects the whole forecast volume."""
    dis = disabled_at or {}
    for a in R.run_rules(forecast=forecast):
        d = dis.get(a.period, ())
        if not any(evaluate(c, a.period, forecast=forecast[a.period],
                            demand=P.DEMAND[a.period],
                            allow_on=a.on_allowed, disabled=d).mandate_ok
                   for c in R.configurations_within(a)):
            return False
    return True


def main(quick: bool = False) -> None:
    OUT.mkdir(exist_ok=True)
    t_start = time.time()
    manifest = {"seed": SEED, "quick": quick}

    # ---- 1. availability trajectory ---------------------------------
    print("[1/8] availability trajectory (rules R1-R6)")
    traj = R.run_rules()
    rows = []
    for a in traj:
        rows.append({"period": a.period, "A_t": a.size(),
                     "h_sites": "+".join(sorted(a.h_sites)),
                     "m_sites": "+".join(sorted(a.m_sites)),
                     "n_sites": "+".join(sorted(a.n_sites)),
                     "second_life": bool(a.o_tuples),
                     "on_eligible": a.on_allowed,
                     "activated": len(a.activated),
                     "deactivated": len(a.deactivated)})
    pd.DataFrame(rows).to_csv(OUT / "trajectory.csv", index=False)
    (OUT / "rule_firings.txt").write_text(
        "\n".join(f"t{a.period}: {l}" for a in traj for l in a.log), encoding="utf-8")
    manifest["A_t_path"] = [a.size() for a in traj]
    print("      |A_t| =", manifest["A_t_path"])

    # ---- 2. bounds ---------------------------------------------------
    print("[2/8] instance-local BPV/WPV bounds")
    bounds, n_total, n_ok = compute_bounds(traj=traj)
    pd.DataFrame([{"objective": j, "bpv": bounds.bpv[j], "wpv": bounds.wpv[j],
                   "span": abs(bounds.wpv[j] - bounds.bpv[j])}
                  for j in OBJECTIVES]).to_csv(OUT / "bounds.csv", index=False)
    manifest["pairs_total"] = n_total
    manifest["pairs_mandate_compliant"] = n_ok

    # ---- 3. selectors ------------------------------------------------
    print("[3/8] three selectors over the horizon")
    allrows, summary = [], {}
    for sel in ("oracle", "reference", "greedy"):
        r = run_horizon(sel, bounds)
        allrows += r.rows
        summary[sel] = {"mean_attainment": r.mean_attainment,
                        "horizon_cost": r.total_cost}
    pd.DataFrame(allrows).to_csv(OUT / "selectors.csv", index=False)
    gap_ref = summary["oracle"]["mean_attainment"] - summary["reference"]["mean_attainment"]
    gap_gre = summary["oracle"]["mean_attainment"] - summary["greedy"]["mean_attainment"]
    summary["gap_reference"] = gap_ref
    summary["gap_greedy"] = gap_gre
    summary["gap_ratio"] = gap_gre / gap_ref if gap_ref else float("nan")
    manifest["selectors"] = summary
    print(f"      gap ratio = {summary['gap_ratio']:.2f}x")

    # ---- 4. ULC* threshold -------------------------------------------
    print("[4/8] ULC* bisection (flow-level and selection-level)")
    u_sel = ulc_threshold(bounds)
    u_flow = ulc_threshold_flow()
    u_bound = ulc_bound_flow()
    manifest["ULC_star"] = u_sel            # kept for backward compatibility
    manifest["ULC_star_sel"] = u_sel
    manifest["ULC_star_flow"] = u_flow
    manifest["ULC_bound_flow"] = u_bound
    manifest["ULC_bound_holds"] = bool(u_flow <= u_bound + 1e-6)
    pd.DataFrame([{"quantity": "ULC*_flow (Proposition 1)", "value": u_flow},
                  {"quantity": "Proposition 1 bound", "value": u_bound},
                  {"quantity": "ULC*_sel (selection level)", "value": u_sel}]
                 ).to_csv(OUT / "ulc_thresholds.csv", index=False)
    print(f"      ULC*_flow = ${u_flow:,.0f}/t  (bound ${u_bound:,.0f}/t, "
          f"holds={manifest['ULC_bound_holds']});  ULC*_sel = ${u_sel:,.0f}/t")

    # ---- 5. scalarisation --------------------------------------------
    print("[5/8] scalarisation study at t3")
    n_draws = 500 if quick else 6000
    sc = scalarisation_study(bounds, period=3, n_draws=n_draws, seed=SEED)
    pd.DataFrame([
        {"sweep": "15-point linear", "solutions": sc["grid_solutions"],
         "pareto_reached": sc["grid_pareto"], "hypervolume_pct": 100 * sc["grid_hv"],
         "nonsupported_reached": 0},
        {"sweep": f"dense linear ({n_draws})", "solutions": sc["linear_solutions"],
         "pareto_reached": sc["linear_pareto"], "hypervolume_pct": 100 * sc["linear_hv"],
         "nonsupported_reached": sc["linear_reaches_nonsupported"]},
        {"sweep": f"Chebyshev, z_ref = 0 (nadir) ({n_draws})",
         "solutions": sc["cheb0_solutions"],
         "pareto_reached": sc["cheb0_pareto"], "hypervolume_pct": 100 * sc["cheb0_hv"],
         "nonsupported_reached": sc["cheb0_recovers_nonsupported"]},
        {"sweep": f"augmented Chebyshev, utopian z_ref ({n_draws})",
         "solutions": sc["cheb_solutions"],
         "pareto_reached": sc["cheb_pareto"], "hypervolume_pct": 100 * sc["cheb_hv"],
         "nonsupported_reached": sc["cheb_recovers_nonsupported"]},
        {"sweep": "epsilon-constraint (6 levels per objective)",
         "solutions": sc["eps_pareto"],
         "pareto_reached": sc["eps_pareto"], "hypervolume_pct": 100 * sc["eps_hv"],
         "nonsupported_reached": sc["eps_recovers_nonsupported"]},
    ]).to_csv(OUT / "scalarisation.csv", index=False)
    np.save(OUT / "scalarisation_mu.npy", sc["mu_matrix"])
    json.dump({k: (sorted(v) if isinstance(v, set) else v)
               for k, v in sc.items()
               if k in ("n_configs", "n_pareto", "pareto_idx",
                        "reached_linear", "reached_cheb", "reached_grid",
                        "reached_cheb0", "reached_eps",
                        "n_supported", "n_nonsupported", "supported_share",
                        "supported_idx", "nonsupported_idx",
                        "cheb_recovers_nonsupported",
                        "cheb0_recovers_nonsupported",
                        "eps_recovers_nonsupported",
                        "unreachable_linear", "cheb_recovers")},
              open(OUT / "scalarisation_detail.json", "w", encoding="utf-8"), indent=2, default=list)
    manifest["scalarisation"] = {
        "n_pareto": sc["n_pareto"],
        "n_supported": sc["n_supported"],
        "n_nonsupported": sc["n_nonsupported"],
        "supported_share": sc["supported_share"],
        "cheb_pareto": sc["cheb_pareto"],
        "cheb0_pareto": sc["cheb0_pareto"],
        "linear_pareto": sc["linear_pareto"],
        "eps_pareto": sc["eps_pareto"],
        "cheb_recovers_nonsupported": sc["cheb_recovers_nonsupported"],
        "cheb0_recovers_nonsupported": sc["cheb0_recovers_nonsupported"],
        "unreachable_linear": sc["unreachable_linear"],
        "cheb_recovers": sc["cheb_recovers"]}
    print(f"      {sc['n_supported']}/{sc['n_pareto']} efficient solutions are "
          f"supported; Chebyshev reaches {sc['cheb_pareto']}, "
          f"linear {sc['linear_pareto']}")

    # ---- 6. Monte Carlo over fuzzy draws ------------------------------
    print("[6/8] Monte Carlo over trapezoidal fuzzy draws")
    n_mc = 25 if quick else 200
    rng = np.random.default_rng(SEED)
    fams = ["OPRC", "ORCY", "SLC", "TC", "IMPC", "CFAC", "EFAC",
            "ERCY", "JOBS", "LAMBDA", "CAP", "DEMAND"]
    recs = []
    for d in range(n_mc):
        # trapezoidal factor on [0.8, 1.2]
        theta = {}
        for f in fams:
            a, b, c, dd = 0.8, 0.9, 1.1, 1.2
            u = rng.random()
            if u < (b - a) / (dd - a):
                v = a + np.sqrt(u * (dd - a) * (b - a))
            elif u < (c - a) / (dd - a):
                v = a + 0.5 * (b - a) + u * (dd - a) - 0.5 * (b - a)
                v = np.clip(b + (u - (b - a) / (dd - a)) * (dd - a), b, c)
            else:
                v = dd - np.sqrt((1 - u) * (dd - a) * (dd - c))
            theta[f] = float(np.clip(v, a, dd))
        ref = run_horizon("reference", bounds, theta=theta)
        gre = run_horizon("greedy", bounds, theta=theta)
        recs.append({"draw": d, "reference": ref.mean_attainment,
                     "greedy": gre.mean_attainment,
                     "diff": ref.mean_attainment - gre.mean_attainment})
    mc = pd.DataFrame(recs)
    mc.to_csv(OUT / "montecarlo.csv", index=False)
    boot = rng.choice(mc["diff"].to_numpy(), size=(4000, len(mc)), replace=True).mean(axis=1)
    manifest["montecarlo"] = {
        "n_draws": n_mc,
        "reference_mean": float(mc.reference.mean()),
        "greedy_mean": float(mc.greedy.mean()),
        "diff_mean": float(mc["diff"].mean()),
        "diff_ci": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
        "p_reference_better": float((mc["diff"] > 0).mean()),
        "diff_quantiles": {q: float(np.percentile(mc["diff"], q))
                           for q in (5, 25, 50, 75, 95)},
        "diff_min": float(mc["diff"].min()),
        "diff_max": float(mc["diff"].max()),
        "diff_sd": float(mc["diff"].std(ddof=1)),
    }
    print(f"      diff = {mc['diff'].mean():.4f}, "
          f"P(ref>greedy) = {(mc['diff'] > 0).mean():.2f}")

    # ---- 7. disruption suite ------------------------------------------
    print("[7/8] disruption suite")
    base_ref = run_horizon("reference", bounds)
    base_gre = run_horizon("greedy", bounds)
    # A DEMAND shock scales mineral demand D_q; a SUPPLY shock scales the
    # forecast volume B_t. The two enter different constraints and are kept
    # distinct, per the manuscript's disruption suite.
    scen = {
        "D1 forced BRP deactivation (n1, t3)": {"disabled_at": {3: ("n1",)}},
        "D2 demand shock +30% (t3,t4)": {"demand": {3: 1.30, 4: 1.30}},
        "D3 demand shock +50% (t3,t4)": {"demand": {3: 1.50, 4: 1.50}},
        "D4 supply shock -25% at t3": {"supply": {3: 0.75}},
        "D5 supply shock +25% at t3": {"supply": {3: 1.25}},
    }
    drows = []
    for name, spec in scen.items():
        fc = {t: dict(v) for t, v in P.FORECAST.items()}
        dmd = {t: dict(v) for t, v in P.DEMAND.items()}
        for t, sc_ in spec.get("supply", {}).items():
            for kk in fc[t]:
                fc[t][kk] *= sc_
        for t, sc_ in spec.get("demand", {}).items():
            for kk in dmd[t]:
                dmd[t][kk] *= sc_
        dis = spec.get("disabled_at")
        try:
            r1 = run_horizon("reference", bounds, forecast=fc, demand=dmd, disabled_at=dis)
            r2 = run_horizon("greedy", bounds, forecast=fc, demand=dmd, disabled_at=dis)
            # A scenario is infeasible when NO configuration in A_t can meet
            # the collection mandate. Whether the objective-optimal selector
            # happens to choose a compliant one is a separate question (a
            # configuration that leaves volume uncollected may still score
            # well on resilience and complexity -- see Sec. 6.2).
            ok1 = ok2 = mandate_reachable(fc, dis)
            drows.append({"scenario": name,
                          "reference_attainment": r1.mean_attainment if ok1 else np.nan,
                          "greedy_attainment": r2.mean_attainment if ok2 else np.nan,
                          "reference_regret": (base_ref.mean_attainment - r1.mean_attainment) if ok1 else np.nan,
                          "greedy_regret": (base_gre.mean_attainment - r2.mean_attainment) if ok2 else np.nan,
                          "mandate_feasible": bool(ok1 and ok2)})
        except Exception as e:                                   # pragma: no cover
            drows.append({"scenario": name, "reference_attainment": np.nan,
                          "greedy_attainment": np.nan, "reference_regret": np.nan,
                          "greedy_regret": np.nan, "mandate_feasible": False})
    dd = pd.DataFrame(drows)
    dd.to_csv(OUT / "disruption.csv", index=False)
    manifest["disruption"] = {
        "reference_mean_regret": float(dd.reference_regret.dropna().mean()),
        "greedy_mean_regret": float(dd.greedy_regret.dropna().mean()),
        "infeasible_scenarios": dd.loc[~dd.mandate_feasible, "scenario"].tolist(),
    }

    # ---- 8. sensitivity + LP timing ------------------------------------
    print("[8/8] sensitivity sweep and LP timing")
    srows = []
    base = run_horizon("reference", bounds)
    base_crit = sum(r["nres"] for r in base.rows)
    srows.append({"setting": "Base", "horizon_cost": base.total_cost,
                  "nres_total": base_crit,
                  "A_t_path": "-".join(str(r["A_t"]) for r in base.rows)})
    sweeps = [("ULC", [4000, 6000, 12000]), ("PHI_SL", [0.10, 0.30]),
              ("R_MARGIN", [0.15, 0.35]), ("O_MIN", [6.0, 14.0])]
    for attr, vals in sweeps:
        orig = getattr(P, attr)
        for v in vals:
            setattr(P, attr, v)
            try:
                r = run_horizon("reference", bounds)
                srows.append({"setting": f"{attr} = {v}",
                              "horizon_cost": r.total_cost,
                              "nres_total": sum(x["nres"] for x in r.rows),
                              "A_t_path": "-".join(str(x["A_t"]) for x in r.rows)})
            finally:
                setattr(P, attr, orig)
    for tier, vals in [("h", [70, 110]), ("m", [70, 110]), ("n", [90, 130])]:
        orig = P.UPSILON[tier]
        for v in vals:
            P.UPSILON[tier] = v
            try:
                r = run_horizon("reference", bounds)
                srows.append({"setting": f"Upsilon_{tier} = {v}",
                              "horizon_cost": r.total_cost,
                              "nres_total": sum(x["nres"] for x in r.rows),
                              "A_t_path": "-".join(str(x["A_t"]) for x in r.rows)})
            finally:
                P.UPSILON[tier] = orig
    pd.DataFrame(srows).to_csv(OUT / "sensitivity.csv", index=False)

    lp_rows = time_scales(reps=5 if quick else 15)
    pd.DataFrame(lp_rows).to_csv(OUT / "lp_timing.csv", index=False)
    manifest["lp"] = {"rows": lp_rows}

    # ---- 9. transport-emissions ablation -------------------------------
    print("[9/12] transport-emissions ablation")
    ab = []
    for label, factor in (("excluded", 0.0),
                          ("central (EF/tariff)", P.ETRANS_FACTOR),
                          ("2x central", 2 * P.ETRANS_FACTOR)):
        orig_f, orig_on = P.ETRANS_FACTOR, P.INCLUDE_ETRANS
        P.ETRANS_FACTOR, P.INCLUDE_ETRANS = factor, factor > 0
        try:
            bd, _, _ = compute_bounds(traj=traj)
            r = run_horizon("reference", bd)
            g = run_horizon("greedy", bd)
            ab.append({"setting": label, "etrans_factor": factor,
                       "reference_configs": " ; ".join(x["config"] for x in r.rows),
                       "reference_ghg": sum(x["ghg"] for x in r.rows),
                       "reference_attainment": r.mean_attainment,
                       "greedy_attainment": g.mean_attainment,
                       "ordering_preserved": bool(r.mean_attainment > g.mean_attainment)})
        finally:
            P.ETRANS_FACTOR, P.INCLUDE_ETRANS = orig_f, orig_on
    pd.DataFrame(ab).to_csv(OUT / "etrans_ablation.csv", index=False)
    base_cfgs = ab[1]["reference_configs"]
    manifest["etrans_ablation"] = {
        "reordering_vs_exclusion": bool(ab[0]["reference_configs"] != base_cfgs),
        "reordering_vs_double": bool(ab[2]["reference_configs"] != base_cfgs),
        "ghg_share_transport": float(1 - ab[0]["reference_ghg"] / ab[1]["reference_ghg"])
        if ab[1]["reference_ghg"] else 0.0}

    # ---- 10. reserve margin sweep --------------------------------------
    print("[10/12] reserve-margin sweep")
    rm = reserve_margin_sweep(bounds)
    pd.DataFrame(rm).to_csv(OUT / "reserve_margin.csv", index=False)
    manifest["reserve_margin"] = rm

    # ---- 11. forecast-error propagation --------------------------------
    print("[11/12] forecast-error propagation")
    fe = forecast_error_study(bounds, n_draws=25 if quick else 200)
    json.dump(fe, open(OUT / "forecast_error.json", "w", encoding="utf-8"), indent=2)
    manifest["forecast_error"] = {k: v for k, v in fe.items()
                                  if k != "path_counts"}

    # ---- 12. revenue-bearing variant -----------------------------------
    print("[12/12] revenue-bearing variant")
    rv = revenue_variant(bounds)
    pd.DataFrame(rv["rows"]).to_csv(OUT / "revenue_variant.csv", index=False)
    manifest["revenue_variant"] = {k: v for k, v in rv.items() if k != "rows"}

    manifest["runtime_s"] = round(time.time() - t_start, 1)
    json.dump(manifest, open(OUT / "manifest.json", "w", encoding="utf-8"), indent=2)
    print(f"\nDone in {manifest['runtime_s']}s. Results in {OUT}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true",
                    help="reduced sampling for a fast smoke run")
    main(**vars(ap.parse_args()))
