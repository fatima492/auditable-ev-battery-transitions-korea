#!/usr/bin/env python3
"""Figures for the Revision-1 analyses (reads results/energy/*.csv only).

    python scripts/fig_energy.py   -> figures/{pdf,png,svg}/second_life_energy_economics.*
                                      figures/{pdf,png,svg}/rank_correlation_by_year.*
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import flourish_style as S                                    # noqa: E402  (sets rcParams)
import matplotlib.pyplot as plt                               # noqa: E402

RES = ROOT / "results" / "energy"
FIG = ROOT / "figures"
NMC_C, LFP_C, NA_C = S.ENV, S.SOLVE, S.GATE
PB_C = S.NEUTRAL


def _title(ax, letter, text):
    ax.set_title(r"$\bf{" + letter + "}$  " + text, loc="left", fontsize=8.5)


def energy_economics_figure():
    traj = pd.read_csv(RES / "a1_capacity_trajectory.csv")
    rel = pd.read_csv(RES / "a1_release_timing.csv")
    val = pd.read_csv(RES / "a2_recoverable_value.csv")
    chem = pd.read_csv(RES / "a3_chemistry_shift.csv")
    summ = json.load(open(RES / "summary.json", encoding="utf-8"))

    fig, axs = plt.subplots(2, 2, figsize=(6.0, 4.9))
    fig.subplots_adjust(hspace=0.62, wspace=0.40)

    # (a) usable capacity of the stock over its second life
    ax = axs[0, 0]
    t = traj.years_since_entry
    m = t <= 14
    ax.fill_between(t[m], traj.p05_GWh[m], traj.p95_GWh[m],
                    color=S.TINT[S.ENV], lw=0, zorder=1)
    ax.plot(t[m], traj.median_GWh[m], color=S.ENV, lw=1.6, zorder=3)
    S.ygrid(ax)
    ax.set_xlim(0, 14); ax.set_ylim(0, 10)
    ax.set_xlabel("Years since entry to second life")
    ax.set_ylabel("Usable capacity in service (GWh)")
    _title(ax, "(a)", "Stock capacity fades, then leaves")
    ax.text(5.6, 7.9, "median and 5th–95th\npercentile of 2,000 draws", fontsize=7, color=S.MUTED, va="center")

    # (b) release to recycling by chemistry
    ax = axs[0, 1]
    a1 = summ["A1"]
    xmax_b = float(rel[rel.share_of_draws_released < 1].years_since_entry.max()) + 1
    for c, col in (("NMC", NMC_C), ("LFP", LFP_C)):
        r = rel[(rel.chem == c) & (rel.years_since_entry <= xmax_b)]
        ax.plot(r.years_since_entry, 100 * r.share_of_draws_released, color=col, lw=1.6)
    S.ygrid(ax)
    ax.set_ylim(0, 104); ax.set_xlim(0, xmax_b)
    ax.set_xlabel("Years since entry to second life")
    ax.set_ylabel("Draws released to recycling (%)")
    _title(ax, "(b)", "NMC returns to recycling before LFP")
    ax.text(8.6, 22, f"\u2014 NMC, median {a1['service_years_NMC_median']:.1f} yr",
            color=NMC_C, fontsize=7, va="center", ha="left")
    ax.text(8.6, 10, f"\u2014 LFP, median {a1['service_years_LFP_median']:.1f} yr",
            color=LFP_C, fontsize=7, va="center", ha="left")

    # (c) recoverable value per tonne of pack
    ax = axs[1, 0]
    items = [("NMC622", "hydro", "NMC622, hydro", NMC_C), ("NMC622", "pyro", "NMC622, pyro", NMC_C),
             ("NMC811", "hydro", "NMC811, hydro", NMC_C), ("LFP", "hydro", "LFP, hydro", LFP_C),
             ("LFP", "pyro", "LFP, pyro", LFP_C), ("Lead-acid", "smelting", "Lead-acid", PB_C)]
    v = val.set_index(["chemistry", "route", "price_scenario"])
    for i, (c, r, lab, col) in enumerate(items):
        y = len(items) - 1 - i
        lo = v.loc[(c, r, "low"), "value_usd_per_t_mid"] / 1000
        hi = v.loc[(c, r, "high"), "value_usd_per_t_mid"] / 1000
        ce = v.loc[(c, r, "central"), "value_usd_per_t_mid"] / 1000
        ax.plot([lo, hi], [y, y], color=col, lw=1.2, alpha=0.6, solid_capstyle="round")
        mk = "o" if c != "Lead-acid" else "s"
        ax.plot([ce], [y], mk, color=col, ms=5, zorder=3, mfc=col if r != "pyro" else "white", mew=1.2)
        ax.text(-0.25, y, lab, ha="right", va="center", fontsize=7.5, color=S.INK)
    S.xgrid(ax)
    ax.set_yticks([]); ax.set_xlim(-0.25, 10); ax.set_ylim(-0.7, len(items) - 0.3)
    ax.set_xlabel("Recoverable metal value (thousand US$ per t of pack)")
    _title(ax, "(c)", "NMC carries several times LFP's value")
    ax.text(9.9, 0.05, "dot: 2021–25 mean prices\nline: 2025 to 2022 prices", ha="right",
            va="bottom", fontsize=7, color=S.MUTED)

    # (d) value per tonne of the retirement stream under chemistry scenarios
    ax = axs[1, 1]
    lab = {"S0": "constant mix", "S1": "LFP shift", "S2": "LFP + sodium-ion"}
    col = {"S0": S.INK, "S1": LFP_C, "S2": NA_C}
    for s in ("S0", "S1", "S2"):
        d = chem[(chem.scenario == s) & (chem.year >= 2025)]
        ax.plot(d.year, d.value_usd_per_t / 1000, color=col[s], lw=1.6)
        off = {"S0": 0.0, "S1": 0.09, "S2": -0.09}[s]
        ax.text(2040.4, float(d.value_usd_per_t.iloc[-1]) / 1000 + off, lab[s], color=col[s],
                fontsize=7, va="center")
    S.ygrid(ax)
    ax.set_xlim(2025, 2040); ax.set_ylim(2.5, 4.2)
    ax.set_xticks([2025, 2030, 2035, 2040])
    ax.set_xlabel("Year of retirement")
    ax.set_ylabel("Value of arisings\n(thousand US$ per t)")
    yr = summ["A3"]["first_year_S1_value_per_t_10pct_below_S0"]
    _title(ax, "(d)", f"LFP shift cuts value 10% only from {yr}")
    return fig


def rank_figure():
    d = pd.read_csv(RES / "a4_rank_correlation_by_year.csv")
    summ = json.load(open(RES / "summary.json", encoding="utf-8"))["A4"]
    names = {"weibull_scale_years": "Weibull scale (lifetime)", "weibull_shape": "Weibull shape",
             "pack_mass_t_nmc": "NMC pack mass", "pack_mass_t_lfp": "LFP pack mass",
             "share_nmc": "NMC share"}
    cols = {"weibull_scale_years": S.ENV, "weibull_shape": S.DEC, "pack_mass_t_nmc": S.SOLVE,
            "pack_mass_t_lfp": S.GATE, "share_nmc": S.NEUTRAL}
    fig, ax = plt.subplots(figsize=(5.6, 2.9))
    ends = {}
    for k, nm in names.items():
        g = d[d.parameter == k]
        ax.plot(g.year, g.spearman_rho, color=cols[k], lw=1.8 if k == "weibull_scale_years" else 1.1,
                marker="o", ms=2.5)
        ends[k] = float(g.spearman_rho.iloc[-1])
    # stagger end labels so that none overlap (minimum gap 0.13 in rho units)
    order = sorted(ends, key=ends.get)
    pos, last = {}, -9.0
    for k in order:
        pos[k] = max(ends[k], last + 0.13); last = pos[k]
    for k in order:
        ax.text(2045.4, pos[k], names[k], color=cols[k], fontsize=7, va="center")
    ax.axhline(0, color=S.FAINT, lw=0.8)
    ax.axvline(summ["observed_cohort_eol_peak_year"], color=S.MUTED, lw=0.8, ls="--")
    ax.text(summ["observed_cohort_eol_peak_year"] + 0.3, -0.98,
            f"peak of observed-cohort\narisings ({summ['observed_cohort_eol_peak_year']})",
            ha="left", va="bottom", fontsize=7, color=S.MUTED)
    S.ygrid(ax)
    ax.set_xlim(2026, 2045); ax.set_ylim(-1.05, 1.05)
    ax.set_xticks([2026, 2030, 2035, 2040, 2045])
    ax.set_xlabel("Year")
    ax.set_ylabel("Spearman rank correlation\nwith end-of-life tonnes")
    ax.set_title("Longer lifetimes lower arisings before the peak, raise them after it",
                 loc="left", fontsize=8.5)
    return fig


def emit(fig, stem):
    for sub in ("png",):
        (FIG / sub).mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / "png" / f"{stem}.png", dpi=600)


def main():
    f = energy_economics_figure(); emit(f, "second_life_energy_economics"); plt.close(f)
    f = rank_figure(); emit(f, "rank_correlation_by_year"); plt.close(f)


if __name__ == "__main__":
    main()
