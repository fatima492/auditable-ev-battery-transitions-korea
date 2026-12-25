"""Regression tests for the Revision-1 analyses (scripts/energy_economics.py)."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from devbrsc import energy as E  # noqa: E402

RES = ROOT / "results" / "energy"


@pytest.fixture(scope="module")
def summary():
    p = RES / "summary.json"
    if not p.exists():
        pytest.skip("run scripts/energy_economics.py first")
    return json.load(open(p))


def test_plan_hash_matches_file(summary):
    h = hashlib.sha256((ROOT / "analysis_plan" / "ANALYSIS_PLAN_R1.md").read_bytes()).hexdigest()
    assert summary["plan_sha256"] == h, "analysis plan was edited after hashing"


def test_cathode_fractions_sum_to_one():
    for chem in E.CATHODES:
        assert abs(sum(E.cathode_mass_fractions(chem).values()) - 1) < 1e-12


def test_nmc622_metal_ratio_matches_stoichiometry():
    f = E.cathode_mass_fractions("NMC622")
    tot = f["Ni"] + f["Co"] + f["Mn"]
    # Revision 1 corrects the submission's 60.9:20.4:19.0 (which sums to 100.3)
    # to the value computed from IUPAC atomic weights, 60.7:20.3:19.0
    assert abs(100 * f["Ni"] / tot - 60.7) < 0.05
    assert abs(100 * f["Co"] / tot - 20.3) < 0.05
    assert abs(100 * f["Mn"] / tot - 19.0) < 0.06


def test_cathode_share_of_pack_is_plausible(summary):
    # cell-level cathode share is 22-25 wt% (Thompson et al. 2020); a pack is lighter in cathode
    assert summary["A2"]["cam_fraction_max"] <= 0.30


def test_service_years_reaches_threshold():
    p = E.FadeParams(soh0=0.78, soh_end=0.55, n80=1500, efc_per_year=300, f_cal=0.01, kappa=2.0)
    tau = E.service_years(p)
    s = E.soh_path(p, np.array([tau - 1e-6, tau + 1e-6]))
    assert abs(s[0] - p.soh_end) < 1e-4 and abs(s[1] - p.soh_end) < 1e-9


def test_throughput_matches_numeric_integral():
    p = E.FadeParams(soh0=0.75, soh_end=0.6, n80=4000, efc_per_year=320, f_cal=0.008, kappa=1.7)
    tau = E.service_years(p)
    t = np.linspace(0, tau, 200001)
    num = np.trapezoid(E.soh_path(p, t), t) * p.efc_per_year
    assert abs(num - E.throughput_per_nominal_kWh(p)) / num < 1e-6


def test_lfp_outlasts_nmc_in_every_draw(summary):
    assert summary["A1"]["share_draws_LFP_outlasts_NMC"] == 1.0


def test_entry_capacity_inside_envelope(summary):
    a = summary["A1"]
    # corners of the declared ranges: NMC 120-180 and LFP 90-130 kWh/t, NMC share
    # 0.50-0.80, state of health 0.70-0.80 (DEVIATIONS.md D6)
    assert 4.68 <= a["entry_GWh_min"] and a["entry_GWh_max"] <= 8.67


def test_rank_correlation_reproduces_submission(summary):
    s = pd.read_csv(ROOT / "results" / "casestudy" / "eol_lhs_sensitivity.csv")
    sub = s[s.parameter == "weibull_scale_years"].set_index("year").spearman_rho
    assert abs(summary["A4"]["scale_rho_2030"] - sub[2030]) < 1e-9
    assert abs(summary["A4"]["scale_rho_2040"] - sub[2040]) < 1e-9


def test_r5_arcs_sum_to_discharge(summary):
    a = summary["A6"]
    assert a["r5_arc_sum_t"] == 63715.0 == a["t2_discharge_t"]
    assert a["max_node_abs_diff_t"] <= 1.0


def test_chemistry_shift_constant_scenario_has_constant_value(summary):
    a = summary["A3"]
    assert abs(a["S0_2030_value_usd_per_t"] - a["S0_2040_value_usd_per_t"]) < 1e-6
