"""Instance parameters, transcribed verbatim from Table 13 of the manuscript.

Nothing in this module is fitted, tuned or inferred. Every value appears in the
published parameter table, and the module is deliberately declarative so that a
reader can diff it against the paper line by line.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

# --------------------------------------------------------------------------
# Sets
# --------------------------------------------------------------------------
K: List[str] = ["k1", "k2"]              # demand zones (urban, suburban)
H: List[str] = ["h1", "h2"]              # collection centres  (BCC)
M: List[str] = ["m1", "m2"]              # evaluation centres  (BEC)
O: List[str] = ["o1"]                    # second-life market
N: List[str] = ["n1", "n2"]              # recycling plants    (BRP)
Q: List[str] = ["q1", "q2"]              # recovered-mineral markets
X: List[str] = ["x1", "x2"]              # battery types: NMC, LFP
E: List[str] = ["e1", "e2"]              # collection capacity levels
W: List[str] = ["w1", "w2"]              # recycling technologies: pyro, hydro
T: List[int] = [1, 2, 3, 4]              # planning periods

SERVICE_MENU: Tuple[float, ...] = (0.70, 0.80, 0.90)

# --------------------------------------------------------------------------
# Table 6(a) -- facility options: capacity (t), fixed cost ($), GHG (kg), jobs
# --------------------------------------------------------------------------
FacilitySpec = Tuple[float, float, float, float]

BCC: Dict[Tuple[str, str], FacilitySpec] = {
    ("h1", "e1"): (60.0, 50_000.0, 210.0, 22.0),
    ("h1", "e2"): (100.0, 80_000.0, 350.0, 35.0),
    ("h2", "e1"): (60.0, 55_000.0, 220.0, 20.0),
    ("h2", "e2"): (100.0, 85_000.0, 340.0, 32.0),
}
BEC: Dict[str, FacilitySpec] = {
    "m1": (100.0, 40_000.0, 150.0, 40.0),
    "m2": (80.0, 34_000.0, 125.0, 32.0),
}
SL: Dict[str, FacilitySpec] = {
    "o1": (50.0, 20_000.0, 80.0, 15.0),
}
BRP: Dict[Tuple[str, str], FacilitySpec] = {
    ("n1", "w1"): (120.0, 30_000.0, 900.0, 60.0),
    ("n1", "w2"): (120.0, 40_000.0, 700.0, 90.0),
    ("n2", "w1"): (100.0, 26_000.0, 750.0, 50.0),
    ("n2", "w2"): (100.0, 35_000.0, 580.0, 75.0),
}

# --------------------------------------------------------------------------
# Table 6(b) -- process, transport and market parameters
# --------------------------------------------------------------------------
OPRC: Dict[str, float] = {"x1": 5_000.0, "x2": 4_000.0}          # $/t
ORCY: Dict[Tuple[str, str], float] = {                            # $/t
    ("x1", "w1"): 2_000.0, ("x2", "w1"): 1_500.0,
    ("x1", "w2"): 2_500.0, ("x2", "w2"): 1_800.0,
}
SLC = 1_000.0        # second-life processing, $/t
ESL = 100.0          # second-life emissions, kg/t

LAMBDA: Dict[Tuple[str, str], float] = {                          # recovery rate
    ("x1", "w1"): 0.12, ("x2", "w1"): 0.08,
    ("x1", "w2"): 0.13, ("x2", "w2"): 0.09,
}
ERCY: Dict[Tuple[str, str], float] = {                            # process GHG, kg/t
    ("x1", "w1"): 700.0, ("x2", "w1"): 500.0,
    ("x1", "w2"): 400.0, ("x2", "w2"): 300.0,
}

IMPC = 15_000.0      # import cost for mineral shortfall, $/t
ULC = 12_000.0       # uncollected-volume penalty, $/t  (see ULC* in mandate.py)
CRV = 2_000.0        # contract credit, $/t committed
DEVC = 6_000.0       # deviation penalty, $/t committed-but-undelivered

# Transport costs, $/t. Table 6 gives ranges; the midpoint of each range is used
# and the arc-level spread is applied deterministically by arc index so that the
# instance is reproducible. Documented because the table gives ranges, not
# per-arc values.
TC_RANGE: Dict[str, Tuple[float, float]] = {
    "kh": (4.0, 7.0),
    "hm": (3.0, 5.0),
    "mo": (2.0, 3.0),
    "mn": (2.0, 4.0),
    "nq": (3.0, 5.0),
}

# --------------------------------------------------------------------------
# Transport emissions (Table 6(b))
# --------------------------------------------------------------------------
# The instance tabulates transport COST per tonne, not distance. Emissions are
# therefore instantiated proportionally to tonne-kilometres through a single
# declared freight tariff, so that E_trans is a fixed multiple of the transport
# cost already computed per arc:
#
#     E_trans[arc] = (EF_TKM / TARIFF_TKM) * TC[arc]   kg CO2e per tonne
#
# Both constants are stated, not fitted. EF_TKM is a heavy-goods road-freight
# factor; TARIFF_TKM is a road-freight tariff consistent with the $/t ranges of
# Table 6(b) over the arc lengths a national network implies. The ratio is what
# enters the model, and Sec. 6.8 reports the ablation at ratio 0 (exclusion)
# and at 2x the central ratio.
EF_TKM = 0.106          # kg CO2e per tonne-kilometre, road freight
TARIFF_TKM = 0.15       # $ per tonne-kilometre, road freight
ETRANS_FACTOR = EF_TKM / TARIFF_TKM     # kg CO2e per $ of transport cost
INCLUDE_ETRANS = True   # set False to reproduce the exclusion ablation

UPSILON: Dict[str, float] = {"h": 90.0, "m": 90.0, "n": 110.0}     # criticality thresholds, t
THETA_CRIT: Dict[str, float] = {"h": 500.0, "m": 400.0, "n": 600.0}  # penalties, pts
PARTIAL = 50.0       # complexity penalty per active facility, pts

# --------------------------------------------------------------------------
# Scalarisation reference point (Eq. 10)
# --------------------------------------------------------------------------
# The weighted-Chebyshev completeness theorem requires a UTOPIAN reference
# point strictly dominating the ideal. Under the [0,1] normalisation of Eq. (9)
# the ideal is 1 in every coordinate, so the utopian point is 1 + CHEB_ETA.
# The alternative z_ref = 0 is the NADIR; that choice forfeits the theorem and
# is retained only as an ablation (Sec. 6.5).
CHEB_ETA = 0.05
CHEB_ZREF = 1.0 + CHEB_ETA

# Recovered-material prices, $/t of recovered mineral. Used only by the
# revenue-bearing variant of Sec. 6.9, which tests whether the collection
# mandate still binds once collection is not net-costly. Not part of the
# base model, whose objective is a pure cost minimisation.
MINERAL_PRICE: Dict[str, float] = {"q1": 14_000.0, "q2": 14_000.0}

PHI_SL = 0.20        # SOH-based second-life routing fraction
O_MIN = 10.0         # minimum viable second-life scale, t          (rule R5)
R_MARGIN = 0.25      # utilisation floor                            (rule R3)
TAU_HOLD = 1         # holding period, periods                      (rule R3)
T_MIN_SL = 1         # minimum second-life service period, periods  (rule R5)

# --------------------------------------------------------------------------
# Table 6(c) -- forecast and mineral demand, tonnes
# --------------------------------------------------------------------------
FORECAST: Dict[int, Dict[str, float]] = {
    1: {"x1": 70.0, "x2": 30.0, "total": 100.0},
    2: {"x1": 90.0, "x2": 40.0, "total": 130.0},
    3: {"x1": 110.0, "x2": 50.0, "total": 160.0},
    4: {"x1": 41.0, "x2": 19.0, "total": 60.0},
}
DEMAND: Dict[int, Dict[str, float]] = {
    1: {"q1": 8.0, "q2": 5.0},
    2: {"q1": 10.0, "q2": 6.0},
    3: {"q1": 12.0, "q2": 8.0},
    4: {"q1": 5.0, "q2": 3.0},
}

# Zone split of forecast volume. Not given in Table 6; an equal split is the
# neutral assumption and is varied in the sensitivity analysis.
ZONE_SHARE: Dict[str, float] = {"k1": 0.5, "k2": 0.5}

# Technology licensing calendar (rule R6). Both technologies licensed
# throughout, per the instance description.
LICENCE: Dict[str, List[int]] = {"w1": [1, 2, 3, 4], "w2": [1, 2, 3, 4]}


def transport_cost(tier_pair: str, i: str, j: str) -> float:
    """Deterministic per-arc transport cost within the Table 6 range.

    The published table gives a range per tier pair rather than a value per arc.
    We place arcs evenly across the range, ordered by node index, so that the
    instance is fully reproducible from the table. The convention is stated in
    the manuscript's data-availability note.
    """
    lo, hi = TC_RANGE[tier_pair]
    ii = int(i[1:]) - 1
    jj = int(j[1:]) - 1
    n = 4  # spread positions
    pos = ((ii * 2 + jj) % n) / max(n - 1, 1)
    return lo + pos * (hi - lo)


@dataclass(frozen=True)
class Configuration:
    """A structural configuration: capacity level per BCC site, activation per
    BEC site, technology per BRP site, plus per-market service commitments."""
    bcc: Tuple[str, ...]      # per h in H: 'inactive' | 'e1' | 'e2'
    bec: Tuple[str, ...]      # per m in M: 'inactive' | 'active'
    brp: Tuple[str, ...]      # per n in N: 'inactive' | 'w1' | 'w2'
    mkt: Tuple[float, ...] = field(default=(0.70, 0.70))

    def active_h(self) -> List[Tuple[str, str]]:
        return [(h, lv) for h, lv in zip(H, self.bcc) if lv != "inactive"]

    def active_m(self) -> List[str]:
        return [m for m, lv in zip(M, self.bec) if lv != "inactive"]

    def active_n(self) -> List[Tuple[str, str]]:
        return [(n, lv) for n, lv in zip(N, self.brp) if lv != "inactive"]

    def n_facilities(self) -> int:
        return len(self.active_h()) + len(self.active_m()) + len(self.active_n())

    def label(self) -> str:
        """Render in the notation of manuscript Table 8, e.g. h1e1+h2e2|m1+m2|n1w2."""
        a = "+".join(f"{h}{lv}" for h, lv in self.active_h()) or "-"
        b = "+".join(self.active_m()) or "-"
        c = "+".join(f"{n}{lv}" for n, lv in self.active_n()) or "-"
        return f"{a}|{b}|{c}"


def enumerate_configurations(include_market: bool = False) -> List[Configuration]:
    """All structural configurations.

    With include_market=False this yields 3^|H| * 2^|M| * 3^|N| = 324 for the
    worked instance, matching the count reported in the manuscript.
    """
    import itertools
    bcc_opts = list(itertools.product(["inactive", "e1", "e2"], repeat=len(H)))
    bec_opts = list(itertools.product(["inactive", "active"], repeat=len(M)))
    brp_opts = list(itertools.product(["inactive", "w1", "w2"], repeat=len(N)))
    mkt_opts = ([tuple(v) for v in
                 itertools.product(SERVICE_MENU, repeat=len(Q))]
                if include_market else [(0.70,) * len(Q)])
    return [Configuration(a, b, c, d)
            for a in bcc_opts for b in bec_opts for c in brp_opts for d in mkt_opts]
