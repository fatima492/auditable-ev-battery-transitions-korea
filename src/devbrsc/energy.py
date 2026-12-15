"""Second-life energy and recovered-material economics (Revision 1).

Pure functions only; every number that enters is an argument or a named
constant below with its source. The analysis plan is
analysis_plan/ANALYSIS_PLAN_R1.md (hashed before these functions were run).

Units: tonnes of battery pack (t), kWh per tonne (= Wh/kg), GWh, US$.
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np

# ---------------------------------------------------------------- constants
# Standard atomic weights (IUPAC), g/mol.
AW = {"Li": 6.94, "Ni": 58.693, "Co": 58.933, "Mn": 54.938,
      "Fe": 55.845, "P": 30.974, "O": 15.999, "C": 12.011}
M_LI2CO3 = 2 * AW["Li"] + AW["C"] + 3 * AW["O"]     # 73.89 g/mol
LI_TO_LI2CO3 = M_LI2CO3 / (2 * AW["Li"])            # kg Li2CO3 per kg Li
LB_PER_T = 2204.62                                   # pounds per metric ton

# Cathode stoichiometry: moles of each element per formula unit.
CATHODES = {
    "NMC622": {"Li": 1, "Ni": 0.6, "Mn": 0.2, "Co": 0.2, "O": 2},
    "NMC811": {"Li": 1, "Ni": 0.8, "Mn": 0.1, "Co": 0.1, "O": 2},
    "LFP":    {"Li": 1, "Fe": 1, "P": 1, "O": 4},
}
VALUED = ("Li", "Ni", "Co", "Mn")

# USGS Mineral Commodity Summaries 2026 (doi:10.3133/mcs2026), annual averages.
USGS_YEARS = (2021, 2022, 2023, 2024, 2025)
USGS = {
    "Li2CO3_usd_per_t": (11_700, 63_700, 39_000, 11_800, 9_000),
    "Co_usd_per_lb":    (24.21, 30.78, 17.20, 16.77, 21.0),
    "Ni_usd_per_t":     (18_476, 25_815, 21_495, 16_812, 15_000),
    "Pb_cents_per_lb":  (113.0, 116.5, 114.1, 108.8, 106.0),
}
MN_USD_PER_KG = 3.1   # product form; Lander et al. 2021 (doi:10.1016/j.isci.2021.102787)


def price_scenarios() -> dict[str, dict[str, float]]:
    """US$/kg of contained element (Li priced as Li2CO3 equivalent).

    low = 2025, high = 2022, central = mean 2021-2025 (plan, A2)."""
    idx = {"low": [USGS_YEARS.index(2025)], "high": [USGS_YEARS.index(2022)],
           "central": list(range(len(USGS_YEARS)))}
    out = {}
    for name, ii in idx.items():
        m = lambda k: float(np.mean([USGS[k][i] for i in ii]))
        out[name] = {
            "Li": m("Li2CO3_usd_per_t") / 1000.0 * LI_TO_LI2CO3,
            "Co": m("Co_usd_per_lb") * LB_PER_T / 1000.0,
            "Ni": m("Ni_usd_per_t") / 1000.0,
            "Mn": MN_USD_PER_KG,
            "Pb": m("Pb_cents_per_lb") / 100.0 * LB_PER_T / 1000.0,
        }
    return out


def cathode_mass_fractions(chem: str) -> dict[str, float]:
    f = CATHODES[chem]
    mw = sum(n * AW[e] for e, n in f.items())
    return {e: n * AW[e] / mw for e, n in f.items()}


def metal_content_kg_per_t(chem: str, q_mAh_g: float, v_nom: float,
                           e_kWh_t: float) -> tuple[dict[str, float], float]:
    """Element mass (kg) per tonne of pack, and cathode mass fraction of pack.

    Cathode active material per kWh = 1 / (q * V) kg/kWh (q in Ah/kg = mAh/g)."""
    cam_kg_per_kWh = 1000.0 / (q_mAh_g * v_nom)
    cam_kg_per_t = cam_kg_per_kWh * e_kWh_t
    fr = cathode_mass_fractions(chem)
    return ({e: cam_kg_per_t * fr.get(e, 0.0) for e in VALUED},
            cam_kg_per_t / 1000.0)


def recoverable_value_usd_per_t(content: dict[str, float],
                                eta: dict[str, float],
                                price: dict[str, float]) -> float:
    return float(sum(content[e] * eta.get(e, 0.0) * price[e] for e in VALUED))


# ---------------------------------------------------------- capacity fade
@dataclass(frozen=True)
class FadeParams:
    soh0: float          # state of health at entry to second life
    soh_end: float       # end-of-second-life threshold
    n80: float           # equivalent full cycles to 20% capacity loss (cell tests)
    efc_per_year: float  # equivalent full cycles per year in service
    f_cal: float         # calendar fade, fraction of nominal per year
    kappa: float         # rate multiplier below the knee
    soh_knee: float = 0.65

    @property
    def rate(self) -> float:
        """Pre-knee fade, fraction of nominal capacity per year."""
        return 0.20 / self.n80 * self.efc_per_year + self.f_cal


def soh_path(p: FadeParams, years: np.ndarray) -> np.ndarray:
    """Piecewise-linear SoH(t); clipped at soh_end (service ends there)."""
    r1, r2 = p.rate, p.rate * p.kappa
    knee = max(p.soh_knee, p.soh_end)
    t_knee = max(0.0, (p.soh0 - knee) / r1) if p.soh0 > knee else 0.0
    s = np.where(years <= t_knee,
                 p.soh0 - r1 * years,
                 min(p.soh0, knee) - r2 * (years - t_knee))
    return np.maximum(s, p.soh_end)


def service_years(p: FadeParams) -> float:
    r1, r2 = p.rate, p.rate * p.kappa
    knee = max(p.soh_knee, p.soh_end)
    if p.soh0 <= p.soh_end:
        return 0.0
    if p.soh0 > knee:
        t1 = (p.soh0 - knee) / r1
        return t1 + (knee - p.soh_end) / r2
    return (p.soh0 - p.soh_end) / r2


def throughput_per_nominal_kWh(p: FadeParams) -> float:
    """Energy delivered over the service life per kWh of nominal capacity.

    Integral of SoH(t) * EFC/yr dt from 0 to service end (trapezoids exact for
    piecewise-linear SoH)."""
    r1, r2 = p.rate, p.rate * p.kappa
    knee = max(p.soh_knee, p.soh_end)
    tot = 0.0
    if p.soh0 > knee:
        t1 = (p.soh0 - knee) / r1
        tot += t1 * (p.soh0 + knee) / 2.0
        t2 = (knee - p.soh_end) / r2
        tot += t2 * (knee + p.soh_end) / 2.0
    else:
        t2 = (p.soh0 - p.soh_end) / r2
        tot += t2 * (p.soh0 + p.soh_end) / 2.0
    return tot * p.efc_per_year


def pv_loss_fraction(years: float, rate: float) -> float:
    """Share of present value lost by receiving a sum `years` later."""
    return 1.0 - (1.0 + rate) ** (-years)
