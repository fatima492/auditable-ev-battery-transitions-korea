#!/usr/bin/env python3
"""Resumable stage driver for the experiment pipeline.

    python scripts/stage.py <stage>

Stages share the availability trajectory and the BPV/WPV bounds through a
cache in results/_cache.pkl, so a long pipeline can be run in pieces and
resumed. run_all.py remains the single-command entry point; this driver exists
so the same computation can be executed stage by stage on a constrained
machine.
"""
from __future__ import annotations
import json, pickle, sys, time
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
OUT = ROOT / "results"; OUT.mkdir(exist_ok=True)
CACHE = OUT / "_cache.pkl"
MAN = OUT / "manifest.json"
SEED = 20260827

from devbrsc import params as P
from devbrsc import rules as R
from devbrsc.objectives import OBJECTIVES, evaluate, mean_attainment
from devbrsc.experiments import (BALANCED, compute_bounds, objective_optimal,
                                 run_horizon, scalarisation_study,
                                 ulc_threshold, ulc_threshold_flow,
                                 ulc_bound_flow, reserve_margin_sweep,
                                 forecast_error_study, revenue_variant)
from devbrsc.scaling import time_scales


def man(update=None):
    m = json.load(open(MAN, encoding="utf-8")) if MAN.exists() else {"seed": SEED}
    if update:
        m.update(update); json.dump(m, open(MAN, "w", encoding="utf-8"), indent=2, default=float)
    return m


def cache(update=None):
    d = pickle.load(open(CACHE, "rb")) if CACHE.exists() else {}
    if update:
        d.update(update); pickle.dump(d, open(CACHE, "wb"))
    return d


def mandate_reachable(forecast, disabled_at=None) -> bool:
    dis = disabled_at or {}
    for a in R.run_rules(forecast=forecast):
        d = dis.get(a.period, ())
        if not any(evaluate(c, a.period, forecast=forecast[a.period],
                            demand=P.DEMAND[a.period], allow_on=a.on_allowed,
                            disabled=d).mandate_ok
                   for c in R.configurations_within(a)):
            return False
    return True


def s_base():
    traj = R.run_rules()
    pd.DataFrame([{"period": a.period, "A_t": a.size(),
                   "h_sites": "+".join(sorted(a.h_sites)),
                   "m_sites": "+".join(sorted(a.m_sites)),
                   "n_sites": "+".join(sorted(a.n_sites)),
                   "second_life": bool(a.o_tuples), "on_eligible": a.on_allowed,
                   "activated": len(a.activated), "deactivated": len(a.deactivated)}
                  for a in traj]).to_csv(OUT / "trajectory.csv", index=False)
    (OUT / "rule_firings.txt").write_text(
        "\n".join(f"t{a.period}: {l}" for a in traj for l in a.log), encoding="utf-8")
    bounds, n_total, n_ok = compute_bounds(traj=traj)
    pd.DataFrame([{"objective": j, "bpv": bounds.bpv[j], "wpv": bounds.wpv[j],
                   "span": abs(bounds.wpv[j] - bounds.bpv[j])}
                  for j in OBJECTIVES]).to_csv(OUT / "bounds.csv", index=False)
    cache({"traj": traj, "bounds": bounds})
    man({"A_t_path": [a.size() for a in traj], "pairs_total": n_total,
         "pairs_mandate_compliant": n_ok})
    print("A_t =", [a.size() for a in traj], "| compliant pairs =", n_ok)


def s_selectors():
    b = cache()["bounds"]
    allrows, summary = [], {}
    for sel in ("oracle", "reference", "greedy"):
        r = run_horizon(sel, b)
        allrows += r.rows
        summary[sel] = {"mean_attainment": r.mean_attainment,
                        "horizon_cost": r.total_cost}
    pd.DataFrame(allrows).to_csv(OUT / "selectors.csv", index=False)
    gr = summary["oracle"]["mean_attainment"] - summary["reference"]["mean_attainment"]
    gg = summary["oracle"]["mean_attainment"] - summary["greedy"]["mean_attainment"]
    summary.update({"gap_reference": gr, "gap_greedy": gg,
                    "gap_ratio": gg / gr if gr else float("nan")})
    man({"selectors": summary})
    print("gap ratio", round(summary["gap_ratio"], 3))


def s_ulc():
    b = cache()["bounds"]
    u_sel = ulc_threshold(b); u_flow = ulc_threshold_flow(); u_b = ulc_bound_flow()
    pd.DataFrame([{"quantity": "ULC*_flow (Proposition 1)", "value": u_flow},
                  {"quantity": "Proposition 1 bound", "value": u_b},
                  {"quantity": "ULC*_sel (selection level)", "value": u_sel}]
                 ).to_csv(OUT / "ulc_thresholds.csv", index=False)
    man({"ULC_star": u_sel, "ULC_star_sel": u_sel, "ULC_star_flow": u_flow,
         "ULC_bound_flow": u_b, "ULC_bound_holds": bool(u_flow <= u_b + 1e-6)})
    print(f"ULC*_flow={u_flow:,.0f} bound={u_b:,.0f} ULC*_sel={u_sel:,.0f}")


def s_scal():
    b = cache()["bounds"]; n = 6000
    sc = scalarisation_study(b, period=3, n_draws=n, seed=SEED)
    pd.DataFrame([
        {"sweep": "15-point linear", "solutions": sc["grid_solutions"],
         "pareto_reached": sc["grid_pareto"], "hypervolume_pct": 100*sc["grid_hv"],
         "nonsupported_reached": 0},
        {"sweep": f"dense linear ({n})", "solutions": sc["linear_solutions"],
         "pareto_reached": sc["linear_pareto"], "hypervolume_pct": 100*sc["linear_hv"],
         "nonsupported_reached": sc["linear_reaches_nonsupported"]},
        {"sweep": f"Chebyshev, z_ref = 0 (nadir) ({n})",
         "solutions": sc["cheb0_solutions"], "pareto_reached": sc["cheb0_pareto"],
         "hypervolume_pct": 100*sc["cheb0_hv"],
         "nonsupported_reached": sc["cheb0_recovers_nonsupported"]},
        {"sweep": f"augmented Chebyshev, utopian z_ref ({n})",
         "solutions": sc["cheb_solutions"], "pareto_reached": sc["cheb_pareto"],
         "hypervolume_pct": 100*sc["cheb_hv"],
         "nonsupported_reached": sc["cheb_recovers_nonsupported"]},
        {"sweep": "epsilon-constraint (6 levels per objective)",
         "solutions": sc["eps_pareto"], "pareto_reached": sc["eps_pareto"],
         "hypervolume_pct": 100*sc["eps_hv"],
         "nonsupported_reached": sc["eps_recovers_nonsupported"]},
    ]).to_csv(OUT / "scalarisation.csv", index=False)
    np.save(OUT / "scalarisation_mu.npy", sc["mu_matrix"])
    keep = ("n_configs","n_pareto","n_supported","n_nonsupported","supported_share",
            "supported_idx","nonsupported_idx","pareto_idx","reached_linear",
            "reached_cheb","reached_grid","reached_cheb0","reached_eps",
            "cheb_recovers_nonsupported","cheb0_recovers_nonsupported",
            "eps_recovers_nonsupported","unreachable_linear","cheb_recovers")
    json.dump({k: (sorted(v) if isinstance(v, set) else v)
               for k, v in sc.items() if k in keep},
              open(OUT / "scalarisation_detail.json", "w", encoding="utf-8"), indent=2, default=list)
    man({"scalarisation": {k: sc[k] for k in
         ("n_pareto","n_supported","n_nonsupported","supported_share",
          "cheb_pareto","cheb0_pareto","linear_pareto","grid_pareto","eps_pareto",
          "cheb_recovers_nonsupported","cheb0_recovers_nonsupported",
          "unreachable_linear","cheb_recovers")}})
    print(f"{sc['n_supported']}/{sc['n_pareto']} supported; cheb {sc['cheb_pareto']}, "
          f"lin {sc['linear_pareto']}, eps {sc['eps_pareto']}")


def s_mc(n_mc=200):
    b = cache()["bounds"]; rng = np.random.default_rng(SEED)
    fams = ["OPRC","ORCY","SLC","TC","IMPC","CFAC","EFAC","ERCY","JOBS",
            "LAMBDA","CAP","DEMAND"]
    recs = []
    for d in range(n_mc):
        theta = {}
        for f in fams:
            a, bb, c, dd = 0.8, 0.9, 1.1, 1.2
            u = rng.random()
            if u < (bb-a)/(dd-a):
                v = a + np.sqrt(u*(dd-a)*(bb-a))
            elif u < (c-a)/(dd-a):
                v = np.clip(bb + (u-(bb-a)/(dd-a))*(dd-a), bb, c)
            else:
                v = dd - np.sqrt((1-u)*(dd-a)*(dd-c))
            theta[f] = float(np.clip(v, a, dd))
        ref = run_horizon("reference", b, theta=theta)
        gre = run_horizon("greedy", b, theta=theta)
        recs.append({"draw": d, "reference": ref.mean_attainment,
                     "greedy": gre.mean_attainment,
                     "diff": ref.mean_attainment - gre.mean_attainment})
    mc = pd.DataFrame(recs); mc.to_csv(OUT / "montecarlo.csv", index=False)
    boot = rng.choice(mc["diff"].to_numpy(), size=(4000, len(mc)), replace=True).mean(axis=1)
    man({"montecarlo": {
        "n_draws": n_mc, "reference_mean": float(mc.reference.mean()),
        "greedy_mean": float(mc.greedy.mean()), "diff_mean": float(mc["diff"].mean()),
        "diff_ci": [float(np.percentile(boot,2.5)), float(np.percentile(boot,97.5))],
        "p_reference_better": float((mc["diff"] > 0).mean()),
        "diff_quantiles": {str(q): float(np.percentile(mc["diff"], q))
                           for q in (5,25,50,75,95)},
        "diff_min": float(mc["diff"].min()), "diff_max": float(mc["diff"].max()),
        "diff_sd": float(mc["diff"].std(ddof=1))}})
    print("diff", round(mc['diff'].mean(), 4), "P", (mc['diff']>0).mean())


def s_disr():
    b = cache()["bounds"]
    base_ref = run_horizon("reference", b); base_gre = run_horizon("greedy", b)
    scen = {"D1 forced BRP deactivation (n1, t3)": {"disabled_at": {3: ("n1",)}},
            "D2 demand shock +30% (t3,t4)": {"demand": {3:1.30, 4:1.30}},
            "D3 demand shock +50% (t3,t4)": {"demand": {3:1.50, 4:1.50}},
            "D4 supply shock -25% at t3": {"supply": {3:0.75}},
            "D5 supply shock +25% at t3": {"supply": {3:1.25}}}
    rows = []
    for name, spec in scen.items():
        fc = {t: dict(v) for t, v in P.FORECAST.items()}
        dm = {t: dict(v) for t, v in P.DEMAND.items()}
        for t, s in spec.get("supply", {}).items():
            for k in fc[t]: fc[t][k] *= s
        for t, s in spec.get("demand", {}).items():
            for k in dm[t]: dm[t][k] *= s
        dis = spec.get("disabled_at")
        ok = mandate_reachable(fc, dis)
        if ok:
            r1 = run_horizon("reference", b, forecast=fc, demand=dm, disabled_at=dis)
            r2 = run_horizon("greedy", b, forecast=fc, demand=dm, disabled_at=dis)
        rows.append({"scenario": name,
                     "reference_attainment": r1.mean_attainment if ok else np.nan,
                     "greedy_attainment": r2.mean_attainment if ok else np.nan,
                     "reference_regret": (base_ref.mean_attainment-r1.mean_attainment) if ok else np.nan,
                     "greedy_regret": (base_gre.mean_attainment-r2.mean_attainment) if ok else np.nan,
                     "mandate_feasible": bool(ok)})
    dd = pd.DataFrame(rows); dd.to_csv(OUT / "disruption.csv", index=False)
    man({"disruption": {
        "base_reference": base_ref.mean_attainment,
        "base_greedy": base_gre.mean_attainment,
        "reference_mean_regret": float(dd.reference_regret.dropna().mean()),
        "greedy_mean_regret": float(dd.greedy_regret.dropna().mean()),
        "infeasible_scenarios": dd.loc[~dd.mandate_feasible, "scenario"].tolist()}})
    print(dd[["scenario","reference_regret","greedy_regret","mandate_feasible"]])


def s_sens():
    b = cache()["bounds"]; rows = []
    base = run_horizon("reference", b)
    rows.append({"setting": "Base", "horizon_cost": base.total_cost,
                 "nres_total": sum(r["nres"] for r in base.rows),
                 "A_t_path": "-".join(str(r["A_t"]) for r in base.rows)})
    for attr, vals in [("ULC",[4000,6000,12000]), ("PHI_SL",[0.10,0.30]),
                       ("R_MARGIN",[0.15,0.35]), ("O_MIN",[6.0,14.0])]:
        orig = getattr(P, attr)
        for v in vals:
            setattr(P, attr, v)
            try:
                r = run_horizon("reference", b)
                rows.append({"setting": f"{attr} = {v}", "horizon_cost": r.total_cost,
                             "nres_total": sum(x["nres"] for x in r.rows),
                             "A_t_path": "-".join(str(x["A_t"]) for x in r.rows)})
            finally:
                setattr(P, attr, orig)
    for tier, vals in [("h",[70,110]),("m",[70,110]),("n",[90,130])]:
        orig = P.UPSILON[tier]
        for v in vals:
            P.UPSILON[tier] = v
            try:
                r = run_horizon("reference", b)
                rows.append({"setting": f"Upsilon_{tier} = {v}", "horizon_cost": r.total_cost,
                             "nres_total": sum(x["nres"] for x in r.rows),
                             "A_t_path": "-".join(str(x["A_t"]) for x in r.rows)})
            finally:
                P.UPSILON[tier] = orig
    pd.DataFrame(rows).to_csv(OUT / "sensitivity.csv", index=False)
    print(pd.DataFrame(rows).to_string(index=False))


def s_extra():
    b = cache()["bounds"]; traj = cache()["traj"]
    lp_rows = time_scales(reps=15)
    pd.DataFrame(lp_rows).to_csv(OUT / "lp_timing.csv", index=False)
    ab = []
    for label, factor in (("excluded", 0.0),
                          ("central (EF/tariff)", P.ETRANS_FACTOR),
                          ("2x central", 2*P.ETRANS_FACTOR)):
        of, oo = P.ETRANS_FACTOR, P.INCLUDE_ETRANS
        P.ETRANS_FACTOR, P.INCLUDE_ETRANS = factor, factor > 0
        try:
            bd, _, _ = compute_bounds(traj=traj)
            r = run_horizon("reference", bd); g = run_horizon("greedy", bd)
            ab.append({"setting": label, "etrans_factor": factor,
                       "reference_configs": " ; ".join(x["config"] for x in r.rows),
                       "reference_ghg": sum(x["ghg"] for x in r.rows),
                       "reference_attainment": r.mean_attainment,
                       "greedy_attainment": g.mean_attainment,
                       "ordering_preserved": bool(r.mean_attainment > g.mean_attainment)})
        finally:
            P.ETRANS_FACTOR, P.INCLUDE_ETRANS = of, oo
    pd.DataFrame(ab).to_csv(OUT / "etrans_ablation.csv", index=False)
    base_cfgs = ab[1]["reference_configs"]
    man({"lp": {"rows": lp_rows}, "etrans_ablation": {
        "reordering_vs_exclusion": bool(ab[0]["reference_configs"] != base_cfgs),
        "reordering_vs_double": bool(ab[2]["reference_configs"] != base_cfgs),
        "ghg_share_transport": float(1 - ab[0]["reference_ghg"]/ab[1]["reference_ghg"])
        if ab[1]["reference_ghg"] else 0.0}})
    print(pd.DataFrame(ab)[["setting","reference_ghg","reference_attainment"]].to_string(index=False))


def s_reserve():
    b = cache()["bounds"]
    rm = reserve_margin_sweep(b)
    pd.DataFrame(rm).to_csv(OUT / "reserve_margin.csv", index=False)
    man({"reserve_margin": rm})
    print(pd.DataFrame(rm).to_string(index=False))


def s_forecast():
    b = cache()["bounds"]
    fe = forecast_error_study(b, n_draws=200)
    json.dump(fe, open(OUT / "forecast_error.json", "w", encoding="utf-8"), indent=2)
    man({"forecast_error": {k: v for k, v in fe.items() if k != "path_counts"}})
    print({k: v for k, v in fe.items() if k != "path_counts"})


def s_revenue():
    b = cache()["bounds"]
    rv = revenue_variant(b)
    pd.DataFrame(rv["rows"]).to_csv(OUT / "revenue_variant.csv", index=False)
    man({"revenue_variant": {k: v for k, v in rv.items() if k != "rows"}})
    print(pd.DataFrame(rv["rows"]).to_string(index=False))
    print("still net costly:", rv["still_net_costly"],
          "min breakeven $/t:", round(rv["min_breakeven_price"]))


STAGES = {"base": s_base, "selectors": s_selectors, "ulc": s_ulc, "scal": s_scal,
          "mc": s_mc, "disr": s_disr, "sens": s_sens, "extra": s_extra,
          "reserve": s_reserve, "forecast": s_forecast, "revenue": s_revenue}



def s_extensions():
    """Extensions: search procedure, external benchmark, forecast-quantile
    variant."""
    from devbrsc.extensions import (search_validation, search_anytime_profile,
                                    cflp_benchmark, forecast_quantile_study)
    b = cache()["bounds"]
    sv = search_validation(b)
    pd.DataFrame(sv).to_csv(OUT / "search_validation.csv", index=False)
    ap = search_anytime_profile(b)
    pd.DataFrame(ap).to_csv(OUT / "search_anytime.csv", index=False)
    cf = cflp_benchmark(b)
    pd.DataFrame(cf["cflp_rows"]).to_csv(OUT / "cflp_rows.csv", index=False)
    fq = forecast_quantile_study(b)
    pd.DataFrame(fq).to_csv(OUT / "forecast_quantile.csv", index=False)
    man({"search": {"validation": sv, "anytime": ap},
         "cflp_benchmark": {k: v for k, v in cf.items() if k != "cflp_rows"},
         "forecast_quantile": fq})
    print(pd.DataFrame(sv)[["period", "space_size", "gap_pct", "match"]].to_string(index=False))
    print(pd.DataFrame(fq).to_string(index=False))


STAGES["extensions"] = s_extensions


if __name__ == "__main__":
    name = sys.argv[1]
    t0 = time.time()
    STAGES[name]()
    print(f"[{name}] {time.time()-t0:.1f}s")
