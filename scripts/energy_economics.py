#!/usr/bin/env python3
"""Revision-1 analyses A1-A6 (analysis_plan/ANALYSIS_PLAN_R1.md).

    python scripts/energy_economics.py      -> results/energy/*

A1  capacity-fade model of the 63,715 t second-life stock (energy result)
A2  recoverable value by chemistry and route; lead-acid reference; deferral cost
A3  chemistry shift in the retirement stream (LFP, sodium-ion)
A4  Spearman rank correlation of EOL inputs by year (sign reversal)
A5  one table of every interval reported for end-of-life supply
A6  arithmetic checks requested by Reviewer 4

All ranges are declared scenario ranges, not fitted confidence intervals.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import qmc, spearmanr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from devbrsc import energy as E                                   # noqa: E402
from devbrsc.topology import eol_forecast, EOLAssumptions         # noqa: E402

OUT = ROOT / "results" / "energy"
CASE = ROOT / "results" / "casestudy"
DATA = ROOT / "data" / "casestudy"
SEED = 20261211
N_A1 = 2000
N_A2 = 2000


def _load_project_2040():
    spec = importlib.util.spec_from_file_location("project_2040", ROOT / "scripts" / "project_2040.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def lhs(ranges: dict, n: int, seed: int) -> pd.DataFrame:
    keys = list(ranges)
    u = qmc.LatinHypercube(d=len(keys), seed=seed).random(n)
    lo = np.array([ranges[k][0] for k in keys]); hi = np.array([ranges[k][1] for k in keys])
    return pd.DataFrame(qmc.scale(u, lo, hi), columns=keys)


def q(s, p):
    return float(np.quantile(np.asarray(s, float), p))


# =========================================================================== A1
A1_RANGES = {
    "e_kWh_t": (120.0, 180.0),
    "soh0": (0.70, 0.80),
    "share_nmc": (0.50, 0.80),
    "n80_nmc": (1000.0, 2500.0),
    "n80_lfp": (2500.0, 9000.0),
    "efc_per_year": (250.0, 365.0),
    "f_cal": (0.005, 0.015),
    "kappa": (1.0, 3.0),
    "soh_end": (0.50, 0.65),
}
# e_kWh_t is the NMC range. LFP packs hold less energy per tonne, so their part of
# the stock uses the LFP range of A2 (DEVIATIONS.md D6). It is drawn from its own
# Latin hypercube so that the draws of the other nine inputs do not change.
E_LFP_RANGE = {"e_kWh_t_lfp": (90.0, 130.0)}


def stock_mass() -> float:
    carry = pd.read_csv(CASE / "second_life_carryover.csv")
    return float(carry["T2_out"].sum())


def a1_fade():
    M = stock_mass()
    d = lhs(A1_RANGES, N_A1, SEED)
    d["e_kWh_t_lfp"] = lhs(E_LFP_RANGE, N_A1, SEED + 100)["e_kWh_t_lfp"]
    d["soh_end"] = np.minimum(d["soh_end"], d["soh0"] - 0.05)   # plan: below SoH0
    rows, traj, release = [], [], []
    years = np.arange(0, 30.25, 0.25)
    for i, r in d.iterrows():
        rec = {"draw": i, **r.to_dict()}
        cap_t = np.zeros_like(years, float)
        tot_thr = 0.0
        e_stock = r.share_nmc * r.e_kWh_t + (1 - r.share_nmc) * r.e_kWh_t_lfp   # stock mean, kWh/t
        for chem, share, e_x in (("NMC", r.share_nmc, r.e_kWh_t),
                                 ("LFP", 1 - r.share_nmc, r.e_kWh_t_lfp)):
            p = E.FadeParams(soh0=r.soh0, soh_end=r.soh_end,
                             n80=r[f"n80_{chem.lower()}"], efc_per_year=r.efc_per_year,
                             f_cal=r.f_cal, kappa=r.kappa)
            tau = E.service_years(p)
            nominal_kWh = M * share * e_x
            thr = E.throughput_per_nominal_kWh(p) * nominal_kWh / 1e6   # GWh
            s = E.soh_path(p, years.astype(float))
            cap_t += np.where(years < tau, s, 0.0) * nominal_kWh / 1e6
            rec[f"rate_{chem}"] = p.rate
            rec[f"service_years_{chem}"] = tau
            rec[f"throughput_GWh_{chem}"] = thr
            tot_thr += thr
            release.append({"draw": i, "chem": chem, "tonnes": M * share, "release_year": tau})
        rec["entry_GWh"] = M * e_stock * r.soh0 / 1e6
        rec["release_GWh_at_end"] = M * e_stock * r.soh_end / 1e6
        rec["throughput_GWh"] = tot_thr
        rec["mean_capacity_first5y_GWh"] = float(cap_t[:5].mean())
        rows.append(rec)
        traj.append(cap_t)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "a1_fade_draws.csv", index=False)
    T = np.vstack(traj)
    pd.DataFrame({"years_since_entry": years,
                  "p05_GWh": np.quantile(T, .05, axis=0), "median_GWh": np.quantile(T, .5, axis=0),
                  "p95_GWh": np.quantile(T, .95, axis=0)}).to_csv(OUT / "a1_capacity_trajectory.csv", index=False)
    rel = pd.DataFrame(release)
    cum = []
    for chem in ("NMC", "LFP"):
        sub = rel[rel.chem == chem]
        for y in years:
            frac = (sub.release_year <= y).mean()
            cum.append({"chem": chem, "years_since_entry": float(y), "share_of_draws_released": float(frac)})
    pd.DataFrame(cum).to_csv(OUT / "a1_release_timing.csv", index=False)
    # rank correlation of inputs with outputs
    sens = []
    for out in ("service_years_NMC", "service_years_LFP", "throughput_GWh"):
        for k in (*A1_RANGES, *E_LFP_RANGE):
            rho, pv = spearmanr(df[k], df[out])
            sens.append({"output": out, "parameter": k, "spearman_rho": rho, "p_value": pv})
    pd.DataFrame(sens).to_csv(OUT / "a1_sensitivity.csv", index=False)
    # pre-stated literature checks (not fitted)
    chk = {
        "stock_t": M,
        "entry_GWh_min": float(df.entry_GWh.min()), "entry_GWh_max": float(df.entry_GWh.max()),
        "entry_GWh_median": q(df.entry_GWh, .5),
        "throughput_GWh_p05": q(df.throughput_GWh, .05), "throughput_GWh_median": q(df.throughput_GWh, .5),
        "throughput_GWh_p95": q(df.throughput_GWh, .95),
        "release_GWh_p05": q(df.release_GWh_at_end, .05), "release_GWh_p95": q(df.release_GWh_at_end, .95),
        "mean_cap_first5y_GWh_median": q(df.mean_capacity_first5y_GWh, .5),
        "cap_year5_median_GWh": float(np.quantile(T[:, list(years).index(5.0)], .5)),
        "cap_year10_median_GWh": float(np.quantile(T[:, list(years).index(10.0)], .5)),
    }
    for chem in ("NMC", "LFP"):
        s = df[f"service_years_{chem}"]
        chk[f"service_years_{chem}_p05"] = q(s, .05)
        chk[f"service_years_{chem}_median"] = q(s, .5)
        chk[f"service_years_{chem}_p95"] = q(s, .95)
        chk[f"share_{chem}_in_1_6y"] = float(((s >= 1) & (s <= 6)).mean())
        chk[f"share_{chem}_in_6_30y"] = float(((s > 6) & (s <= 30)).mean())
        chk[f"share_{chem}_in_1_30y"] = float(((s >= 1) & (s <= 30)).mean())
        chk[f"rate_{chem}_median"] = q(df[f"rate_{chem}"], .5)
    chk["share_draws_LFP_outlasts_NMC"] = float((df.service_years_LFP > df.service_years_NMC).mean())
    # share of stock tonnage still in service after 1, 5, 10 years (median over draws)
    for y in (1, 5, 10):
        held = df.share_nmc * (df.service_years_NMC > y) + (1 - df.share_nmc) * (df.service_years_LFP > y)
        chk[f"stock_share_in_service_after_{y}y_median"] = q(held, .5)
    return df, chk


# =========================================================================== A2
A2_CHEM = {
    "NMC622": {"q": (165.0, 185.0), "v": 3.7, "e": (120.0, 180.0)},
    "NMC811": {"q": (180.0, 200.0), "v": 3.7, "e": (120.0, 180.0)},
    "LFP":    {"q": (145.0, 165.0), "v": 3.3, "e": (90.0, 130.0)},
}
ROUTES = {
    "hydro": {"Li": (0.80, 0.95), "Ni": (0.90, 0.98), "Co": (0.90, 0.98), "Mn": (0.90, 0.98)},
    "pyro":  {"Li": (0.0, 0.0),   "Ni": (0.90, 0.98), "Co": (0.90, 0.98), "Mn": (0.0, 0.0)},
}
PB_FRACTION = (0.50, 0.65)
PB_RECOVERY = 0.98


def _mid(r):
    return 0.5 * (r[0] + r[1])


def value_mid(chem: str, route: str, price: dict) -> tuple[float, float]:
    c = A2_CHEM[chem]
    content, cam = E.metal_content_kg_per_t(chem, _mid(c["q"]), c["v"], _mid(c["e"]))
    eta = {k: _mid(v) for k, v in ROUTES[route].items()}
    v = E.recoverable_value_usd_per_t(content, eta, price)
    return v, v / _mid(c["e"])


def a2_value():
    prices = E.price_scenarios()
    pd.DataFrame(prices).T.rename_axis("scenario").to_csv(OUT / "a2_prices_usd_per_kg.csv")
    rows, content_rows = [], []
    for chem, c in A2_CHEM.items():
        content, cam = E.metal_content_kg_per_t(chem, _mid(c["q"]), c["v"], _mid(c["e"]))
        content_rows.append({"chemistry": chem, "cam_fraction_of_pack": cam,
                             **{f"{k}_kg_per_t_pack": v for k, v in content.items()},
                             **{f"{k}_kg_per_kWh": v / _mid(c["e"]) for k, v in content.items()}})
        for route in ROUTES:
            ranges = {"q": c["q"], "e": c["e"], **{f"eta_{k}": v for k, v in ROUTES[route].items()}}
            # LHS cannot take a zero-width range; sample only the varying keys
            var = {k: v for k, v in ranges.items() if v[1] > v[0]}
            d = lhs(var, N_A2, SEED + 10 * list(A2_CHEM).index(chem) + list(ROUTES).index(route))
            for k, v in ranges.items():
                if k not in var:
                    d[k] = v[0]
            for scen, price in prices.items():
                vals, perkwh = [], []
                for _, r in d.iterrows():
                    ct, _ = E.metal_content_kg_per_t(chem, r.q, c["v"], r.e)
                    eta = {k: r[f"eta_{k}"] for k in E.VALUED}
                    v = E.recoverable_value_usd_per_t(ct, eta, price)
                    vals.append(v); perkwh.append(v / r.e)
                vm, km = value_mid(chem, route, price)
                rows.append({"chemistry": chem, "route": route, "price_scenario": scen,
                             "value_usd_per_t_mid": vm, "value_usd_per_t_p05": q(vals, .05),
                             "value_usd_per_t_p95": q(vals, .95),
                             "value_usd_per_kWh_mid": km, "value_usd_per_kWh_p05": q(perkwh, .05),
                             "value_usd_per_kWh_p95": q(perkwh, .95)})
    # lead-acid reference (no LHS needed: one range, one recovery)
    for scen, price in prices.items():
        lo, hi = (f * PB_RECOVERY * price["Pb"] * 1000 for f in PB_FRACTION)
        rows.append({"chemistry": "Lead-acid", "route": "smelting", "price_scenario": scen,
                     "value_usd_per_t_mid": 0.5 * (lo + hi), "value_usd_per_t_p05": lo,
                     "value_usd_per_t_p95": hi, "value_usd_per_kWh_mid": np.nan,
                     "value_usd_per_kWh_p05": np.nan, "value_usd_per_kWh_p95": np.nan})
    val = pd.DataFrame(rows)
    val.to_csv(OUT / "a2_recoverable_value.csv", index=False)
    pd.DataFrame(content_rows).to_csv(OUT / "a2_metal_content.csv", index=False)

    # Li2CO3 price at which LFP hydro value/t equals NMC622 hydro value/t at central prices
    target, _ = value_mid("NMC622", "hydro", prices["central"])
    c = A2_CHEM["LFP"]
    content, _ = E.metal_content_kg_per_t("LFP", _mid(c["q"]), c["v"], _mid(c["e"]))
    eta_li = _mid(ROUTES["hydro"]["Li"])
    li_needed_per_kg = target / (content["Li"] * eta_li)          # US$/kg Li
    li2co3_needed = li_needed_per_kg / E.LI_TO_LI2CO3 * 1000.0      # US$/t Li2CO3
    central = val.set_index(["chemistry", "route", "price_scenario"])
    summ = {
        "prices": prices,
        "nmc622_hydro_central_usd_t": float(central.loc[("NMC622", "hydro", "central"), "value_usd_per_t_mid"]),
        "nmc622_hydro_low_usd_t": float(central.loc[("NMC622", "hydro", "low"), "value_usd_per_t_mid"]),
        "nmc622_hydro_high_usd_t": float(central.loc[("NMC622", "hydro", "high"), "value_usd_per_t_mid"]),
        "nmc622_pyro_central_usd_t": float(central.loc[("NMC622", "pyro", "central"), "value_usd_per_t_mid"]),
        "nmc811_hydro_central_usd_t": float(central.loc[("NMC811", "hydro", "central"), "value_usd_per_t_mid"]),
        "lfp_hydro_central_usd_t": float(central.loc[("LFP", "hydro", "central"), "value_usd_per_t_mid"]),
        "lfp_hydro_low_usd_t": float(central.loc[("LFP", "hydro", "low"), "value_usd_per_t_mid"]),
        "lfp_hydro_high_usd_t": float(central.loc[("LFP", "hydro", "high"), "value_usd_per_t_mid"]),
        "lfp_pyro_central_usd_t": float(central.loc[("LFP", "pyro", "central"), "value_usd_per_t_mid"]),
        "nmc622_hydro_central_usd_kWh": float(central.loc[("NMC622", "hydro", "central"), "value_usd_per_kWh_mid"]),
        "nmc622_hydro_low_usd_kWh": float(central.loc[("NMC622", "hydro", "low"), "value_usd_per_kWh_mid"]),
        "lfp_hydro_central_usd_kWh": float(central.loc[("LFP", "hydro", "central"), "value_usd_per_kWh_mid"]),
        "lfp_hydro_low_usd_kWh": float(central.loc[("LFP", "hydro", "low"), "value_usd_per_kWh_mid"]),
        "leadacid_central_usd_t": float(central.loc[("Lead-acid", "smelting", "central"), "value_usd_per_t_mid"]),
        "li2co3_price_for_lfp_parity_usd_t": li2co3_needed,
        "cam_fraction_max": float(pd.DataFrame(content_rows).cam_fraction_of_pack.max()),
    }
    summ["ratio_nmc622_to_lfp_hydro_central"] = summ["nmc622_hydro_central_usd_t"] / summ["lfp_hydro_central_usd_t"]
    summ["ratio_nmc622_to_leadacid_central"] = summ["nmc622_hydro_central_usd_t"] / summ["leadacid_central_usd_t"]
    summ["ratio_lfp_to_leadacid_central"] = summ["lfp_hydro_central_usd_t"] / summ["leadacid_central_usd_t"]
    return val, summ


def a2_deferral(a1: pd.DataFrame, a2s: dict):
    """PV of recoverable metal lost by deferring recycling over the service life,
    per kWh of usable capacity per year of service (threshold for second life)."""
    prices = E.price_scenarios()["central"]
    v_nmc, _ = value_mid("NMC622", "hydro", prices)
    v_lfp, _ = value_mid("LFP", "hydro", prices)
    M = stock_mass()
    rows = []
    for rate in (0.05, 0.08):
        for _, r in a1.iterrows():
            loss = (M * r.share_nmc * v_nmc * E.pv_loss_fraction(r.service_years_NMC, rate)
                    + M * (1 - r.share_nmc) * v_lfp * E.pv_loss_fraction(r.service_years_LFP, rate))
            kwh_years = 1e6 * (r.throughput_GWh / r.efc_per_year)   # usable kWh x years
            rows.append({"discount_rate": rate, "draw": int(r.draw), "pv_loss_usd": loss,
                         "pv_loss_usd_per_entry_kWh": loss / (1e6 * r.entry_GWh),
                         "usable_kWh_years": kwh_years,
                         "threshold_usd_per_kWh_year": loss / kwh_years,
                         "stock_metal_value_usd": M * (r.share_nmc * v_nmc + (1 - r.share_nmc) * v_lfp)})
    d = pd.DataFrame(rows)
    d.to_csv(OUT / "a2_deferral_threshold.csv", index=False)
    s = {}
    for rate, g in d.groupby("discount_rate"):
        tag = f"{int(rate*100)}pct"
        s[f"deferral_threshold_{tag}_median"] = q(g.threshold_usd_per_kWh_year, .5)
        s[f"deferral_threshold_{tag}_p05"] = q(g.threshold_usd_per_kWh_year, .05)
        s[f"deferral_threshold_{tag}_p95"] = q(g.threshold_usd_per_kWh_year, .95)
        s[f"pv_loss_{tag}_median_musd"] = q(g.pv_loss_usd, .5) / 1e6
        s[f"pv_loss_{tag}_per_entry_kWh_median"] = q(g.pv_loss_usd_per_entry_kWh, .5)
        s[f"pv_loss_{tag}_per_entry_kWh_p05"] = q(g.pv_loss_usd_per_entry_kWh, .05)
        s[f"pv_loss_{tag}_per_entry_kWh_p95"] = q(g.pv_loss_usd_per_entry_kWh, .95)
    s["stock_metal_value_median_musd"] = q(d[d.discount_rate == 0.05].stock_metal_value_usd, .5) / 1e6
    return d, s


# =========================================================================== A3
PACK_T = {"NMC": 0.45, "LFP": 0.40, "NaIon": 0.45}   # NaIon mass: DEVIATIONS.md D1


def chem_shares(year: int, scen: str) -> dict:
    lfp = 0.30
    if scen in ("S1", "S2"):
        lfp = 0.30 if year <= 2023 else min(0.60, 0.30 + 0.30 * (year - 2023) / (2030 - 2023))
    na = 0.0
    if scen == "S2" and year >= 2026:
        na = min(0.15, 0.15 * (year - 2026) / (2035 - 2026))
    nmc = 1.0 - lfp
    return {"NMC": nmc * (1 - na), "LFP": lfp * (1 - na), "NaIon": na}


def a3_chemistry_shift():
    p40 = _load_project_2040()
    asm = EOLAssumptions()
    obs = p40.observed_inflow()
    sc = {s.name: s for s in p40.SCENARIOS}["central"]
    inflow = pd.concat([obs, p40.projected_inflow(sc, float(obs.loc[p40.LAST_OBS]))])
    k, lam = asm.weibull_shape, asm.weibull_scale_years
    surv = lambda a: float(np.exp(-((max(a, 0.0) / lam) ** k)))
    pdf = {a: surv(a - 1) - surv(a) for a in range(1, 45)}
    prices = E.price_scenarios()["central"]
    vpt = {"NMC": value_mid("NMC622", "hydro", prices)[0],
           "LFP": value_mid("LFP", "hydro", prices)[0], "NaIon": 0.0}
    rows = []
    for scen in ("S0", "S1", "S2"):
        out = {y: {c: 0.0 for c in PACK_T} for y in range(2014, 2041)}
        for cohort, n in inflow.items():
            sh = chem_shares(int(cohort), scen)
            for a, p in pdf.items():
                y = int(cohort) + a
                if y in out:
                    for c in PACK_T:
                        out[y][c] += float(n) * p * sh[c] * PACK_T[c]
        for y, d in out.items():
            tot = sum(d.values())
            val = sum(d[c] * vpt[c] for c in d)
            rows.append({"scenario": scen, "year": y, **{f"eol_t_{c}": d[c] for c in d},
                         "eol_t_total": tot, "value_musd": val / 1e6,
                         "value_usd_per_t": val / tot if tot > 0 else np.nan,
                         "lfp_share_t": d["LFP"] / tot if tot > 0 else np.nan,
                         "naion_share_t": d["NaIon"] / tot if tot > 0 else np.nan})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "a3_chemistry_shift.csv", index=False)
    piv = df.pivot(index="year", columns="scenario", values="value_usd_per_t")
    rel = (piv["S1"] / piv["S0"] - 1.0)
    first10 = rel[(rel <= -0.10) & (rel.index >= 2025)]
    s = {"first_year_S1_value_per_t_10pct_below_S0": int(first10.index[0]) if len(first10) else None}
    for y in (2030, 2035, 2040):
        for scen in ("S0", "S1", "S2"):
            r = df[(df.scenario == scen) & (df.year == y)].iloc[0]
            s[f"{scen}_{y}_value_usd_per_t"] = float(r.value_usd_per_t)
            s[f"{scen}_{y}_lfp_share"] = float(r.lfp_share_t)
            s[f"{scen}_{y}_eol_t"] = float(r.eol_t_total)
            s[f"{scen}_{y}_value_musd"] = float(r.value_musd)
        s[f"S1_vs_S0_{y}_pct"] = float(100 * rel.loc[y])
        s[f"S2_vs_S0_{y}_pct"] = float(100 * (piv.loc[y, "S2"] / piv.loc[y, "S0"] - 1))
    return df, s


# =========================================================================== A4
def a4_rank_by_year():
    reg = pd.read_csv(DATA / "registrations_clean.csv", parse_dates=["date"])
    ranges = {"weibull_shape": (2.5, 3.5), "weibull_scale_years": (9.0, 13.0),
              "pack_mass_t_nmc": (0.40, 0.50), "pack_mass_t_lfp": (0.35, 0.45),
              "share_nmc": (0.50, 0.80)}
    keys = list(ranges)
    sample = qmc.LatinHypercube(d=len(keys), seed=20260827).random(512)   # submission's seed
    lo = np.array([ranges[k][0] for k in keys]); hi = np.array([ranges[k][1] for k in keys])
    vals = qmc.scale(sample, lo, hi)
    years = list(range(2026, 2046))
    rec = []
    for v in vals:
        f = eol_forecast(reg, EOLAssumptions(**dict(zip(keys, v))), horizon_years=20)
        f = f.set_index("year")["eol_tonnes_total"]
        rec.append([float(f.get(y, np.nan)) for y in years])
    Y = np.array(rec)
    rows = []
    for j, y in enumerate(years):
        for i, k in enumerate(keys):
            rho, p = spearmanr(vals[:, i], Y[:, j])
            rows.append({"year": y, "parameter": k, "spearman_rho": rho, "p_value": p})
    d = pd.DataFrame(rows)
    d.to_csv(OUT / "a4_rank_correlation_by_year.csv", index=False)
    sc = d[d.parameter == "weibull_scale_years"].set_index("year").spearman_rho
    sign_change = next((y for y0, y in zip(years[:-1], years[1:]) if sc[y0] < 0 <= sc[y]), None)
    base = eol_forecast(reg, horizon_years=20).set_index("year")["eol_tonnes_total"]
    peak = int(base.idxmax())
    s = {"scale_rho_2030": float(sc[2030]), "scale_rho_2040": float(sc[2040]),
         "scale_rho_sign_change_year": sign_change, "observed_cohort_eol_peak_year": peak,
         "observed_cohort_eol_peak_t": float(base.max())}
    return d, s


# =========================================================================== A5
def a5_interval_table(a3s: dict):
    q_ = pd.read_csv(CASE / "eol_lhs_quantiles.csv").set_index("year")
    pol = pd.read_csv(ROOT / "results" / "policy" / "milestones.csv")
    gi = pd.read_csv(CASE / "gross_inflow_sensitivity.csv")
    rows = []
    for y in (2030, 2035, 2040):
        p = pol[pol.year == y].set_index("scenario").eol_tonnes
        rows.append({"year": y, "quantity": "End-of-life arisings, all cohorts", "baseline": "central adoption path",
                     "baseline_t": p["central"], "source_of_spread": "adoption path after 2025 (low/high)",
                     "interval_type": "scenario range", "lower_t": p["low"], "upper_t": p["high"]})
        rows.append({"year": y, "quantity": "End-of-life arisings, observed cohorts only", "baseline": "declared lifetime, mass, chemistry",
                     "baseline_t": q_.loc[y, "baseline_t"], "source_of_spread": "joint LHS over lifetime, pack mass, chemistry (512 draws)",
                     "interval_type": "5th-95th percentile of stress test", "lower_t": q_.loc[y, "p05_t"], "upper_t": q_.loc[y, "p95_t"]})
        g = gi[gi.year == y].set_index("annual_deregistration_scenario").eol_tonnes
        rows.append({"year": y, "quantity": "End-of-life arisings, observed cohorts only", "baseline": "net additions as gross inflow",
                     "baseline_t": g[0.0], "source_of_spread": "added deregistration 1%-2% per year",
                     "interval_type": "accounting sensitivity", "lower_t": g[0.0], "upper_t": g[0.02]})
        rows.append({"year": y, "quantity": "Recoverable value of arisings (US$/t)", "baseline": "S0 constant chemistry",
                     "baseline_t": a3s[f"S0_{y}_value_usd_per_t"], "source_of_spread": "chemistry shift S1 (LFP) and S2 (LFP + sodium-ion)",
                     "interval_type": "scenario range", "lower_t": min(a3s[f"S1_{y}_value_usd_per_t"], a3s[f"S2_{y}_value_usd_per_t"]),
                     "upper_t": a3s[f"S0_{y}_value_usd_per_t"]})
    d = pd.DataFrame(rows)
    d.to_csv(OUT / "a5_interval_table.csv", index=False)
    return d


# =========================================================================== A6
def a6_checks():
    reg = pd.read_csv(CASE / "transition_register.csv")
    arcs = reg[reg.entity.str.contains("->", regex=False)]
    elig = arcs[(arcs.change_class == "ELIGIBILITY") & (arcs.delta_mu == 1)]
    carry = pd.read_csv(CASE / "second_life_carryover.csv")
    man = json.load(open(ROOT / "results" / "manifest.json"))
    att = {k: v["mean_attainment"] for k, v in man["selectors"].items() if isinstance(v, dict)}
    s = {"r5_arc_flows": {e: float(f) for e, f in zip(elig.entity, elig.flow_after)},
         "r5_arc_sum_t": float(elig.flow_after.sum()),
         "t1_closing_stock_t": float(carry.T1_stock.sum()),
         "t2_discharge_t": float(carry.T2_out.sum()),
         "max_node_abs_diff_t": float((carry.T2_out - carry.T1_stock).abs().max()),
         "n_activations": int((arcs.delta_mu == 1).sum()),
         "n_deactivations": int((arcs.delta_mu == -1).sum())}
    ulc = pd.read_csv(ROOT / "results" / "ulc_thresholds.csv").set_index("quantity")["value"]
    s["ulc_bound_over_observed"] = float(ulc.filter(like="bound").iloc[0] / ulc.filter(like="flow").iloc[0])
    s["ulc_bound"] = float(ulc.filter(like="bound").iloc[0]); s["ulc_flow"] = float(ulc.filter(like="flow").iloc[0])
    if att:
        s["reference_minus_greedy"] = float(att["reference"] - att["greedy"])
        s["oracle_minus_reference"] = float(att["oracle"] - att["reference"])
        s["oracle_minus_greedy"] = float(att["oracle"] - att["greedy"])
    return s


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    a1, a1s = a1_fade()
    val, a2s = a2_value()
    _, defs = a2_deferral(a1, a2s)
    _, a3s = a3_chemistry_shift()
    _, a4s = a4_rank_by_year()
    a5_interval_table(a3s)
    a6s = a6_checks()
    summary = {"A1": a1s, "A2": {**a2s, **defs}, "A3": a3s, "A4": a4s, "A6": a6s,
               "plan_sha256": (ROOT / "analysis_plan" / "ANALYSIS_PLAN_R1.sha256").read_text().split()[0]}
    json.dump(summary, open(OUT / "summary.json", "w"), indent=2, default=float)
    print(json.dumps(summary, indent=1, default=float))


if __name__ == "__main__":
    main()
