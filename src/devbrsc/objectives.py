"""Five objectives, BPV/WPV normalisation and scalarisation.

Implements Table 4, Eq. (9) [normalisation], Eq. (10) [augmented Chebyshev] and
Eq. (11) [linear comparator] of the manuscript.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Sequence, Tuple

import numpy as np

from . import params as P
from .flowlp import FlowLP, FlowSolution

OBJECTIVES = ("cost", "ghg", "soc", "nres", "resp")
# True where a larger raw value is better.
MAXIMISE = {"cost": False, "ghg": False, "soc": True, "nres": False, "resp": False}


@dataclass
class Outcome:
    cost: float
    ghg: float
    soc: float
    nres: float
    resp: float
    collected: float
    uncollected: float
    feasible: bool
    mandate_ok: bool
    label: str

    def vector(self) -> Tuple[float, ...]:
        return (self.cost, self.ghg, self.soc, self.nres, self.resp)


def evaluate(cfg: P.Configuration, period: int, sol: Optional[FlowSolution] = None,
             theta: Optional[Dict[str, float]] = None,
             forecast=None, demand=None, allow_on: bool = True,
             disabled: Tuple[str, ...] = (),
             sl_stock: Optional[Dict[str, float]] = None) -> Outcome:
    """Compute the five objectives for one configuration in one period."""
    if sol is None:
        lp = FlowLP(cfg, period, forecast=forecast, demand=demand, theta=theta,
                    allow_on=allow_on, disabled=disabled, sl_stock=sl_stock)
        sol = lp.solve()
    if not sol.feasible:
        return Outcome(np.inf, np.inf, 0.0, np.inf, np.inf, 0, 0, False, False,
                       cfg.label())

    s = (theta or {})
    sc = lambda k: s.get(k, 1.0)

    # --- facility-level terms -------------------------------------------
    fix = ghg_fac = jobs = 0.0
    for h, lv in cfg.active_h():
        cap, fc, gh, jb = P.BCC[(h, lv)]
        fix += fc * sc("CFAC"); ghg_fac += gh * sc("EFAC"); jobs += jb * sc("JOBS")
    for m in cfg.active_m():
        cap, fc, gh, jb = P.BEC[m]
        fix += fc * sc("CFAC"); ghg_fac += gh * sc("EFAC"); jobs += jb * sc("JOBS")
    for n, lv in cfg.active_n():
        cap, fc, gh, jb = P.BRP[(n, lv)]
        fix += fc * sc("CFAC"); ghg_fac += gh * sc("EFAC"); jobs += jb * sc("JOBS")
    if sol.second_life > 1e-9:
        cap, fc, gh, jb = P.SL["o1"]
        fix += fc * sc("CFAC"); ghg_fac += gh * sc("EFAC"); jobs += jb * sc("JOBS")

    # --- cost -------------------------------------------------------------
    cost = fix + sol.proc_cost + sol.trans_cost + sol.import_cost + sol.uncollected_cost

    # --- GHG --------------------------------------------------------------
    tech = dict(cfg.active_n())
    ghg_proc = 0.0
    for name, val in sol.flows.items():
        p = name.split("|")
        if p[0] in ("Qmn", "Qon"):
            ghg_proc += P.ERCY[(p[3], tech[p[2]])] * val * sc("ERCY")
        elif p[0] == "Qmo":
            ghg_proc += P.ESL * val * sc("ERCY")
    # Transport emissions, instantiated as a declared multiple of transport
    # cost (Sec. 6.8). P.INCLUDE_ETRANS = False reproduces the exclusion
    # ablation.
    ghg_trans = (P.ETRANS_FACTOR * sol.trans_cost) if P.INCLUDE_ETRANS else 0.0
    ghg = ghg_fac + ghg_proc + ghg_trans

    # --- social -----------------------------------------------------------
    soc = jobs

    # --- resilience: node complexity + node criticality -------------------
    complexity = P.PARTIAL * cfg.n_facilities()
    criticality = 0.0
    for node, thr in sol.node_throughput.items():
        tier = node[0]
        if tier in P.UPSILON and thr >= P.UPSILON[tier] - 1e-9:
            criticality += P.THETA_CRIT[tier]
    nres = complexity + criticality

    # --- responsiveness: shortfall below the committed service level ------
    dm = demand or P.DEMAND[period]
    resp = 0.0
    for q, theta_q in zip(P.Q, cfg.mkt):
        need = theta_q * dm[q]
        got = sol.recovered.get(q, 0.0)
        if need > 1e-12:
            resp += max(0.0, (need - got) / need)

    return Outcome(cost, ghg, soc, nres, resp, sol.collected, sol.uncollected,
                   True, sol.uncollected <= 1e-6, cfg.label())


# --------------------------------------------------------------------------
# Normalisation and scalarisation
# --------------------------------------------------------------------------
@dataclass
class Bounds:
    bpv: Dict[str, float]
    wpv: Dict[str, float]

    def mu(self, out: Outcome) -> Dict[str, float]:
        """Eq. (9): membership in [0,1], 1 = best."""
        raw = dict(zip(OBJECTIVES, out.vector()))
        m = {}
        for j in OBJECTIVES:
            b, w = self.bpv[j], self.wpv[j]
            if abs(b - w) < 1e-12:
                m[j] = 1.0
            elif MAXIMISE[j]:
                m[j] = np.clip((raw[j] - w) / (b - w), 0.0, 1.0)
            else:
                m[j] = np.clip((w - raw[j]) / (w - b), 0.0, 1.0)
        return m


def chebyshev(mu: Dict[str, float], lam: Sequence[float],
              eps: float = 1e-3, rho: float = 1.0, mu_min: float = 0.0,
              z_ref: Optional[float] = None) -> float:
    """Eq. (10): augmented weighted Chebyshev achievement function, returned in
    larger-is-better orientation.

        R(lambda) = -max_j lambda_j (z_ref - mu_j)
                    + eps * sum_j lambda_j mu_j
                    - rho * sum_j max(0, mu_min - mu_j)

    z_ref defaults to the UTOPIAN point P.CHEB_ZREF = 1 + eta, which strictly
    dominates the ideal point (1,...,1) of the [0,1] normalisation. This is the
    condition under which every Pareto-optimal point is optimal for some weight
    vector; z_ref = 0 (the nadir) does not satisfy it. See chebyshev_nadir for
    that ablation.
    """
    zr = P.CHEB_ZREF if z_ref is None else z_ref
    w = dict(zip(OBJECTIVES, lam))
    core = -max(w[j] * (zr - mu[j]) for j in OBJECTIVES)
    aug = eps * sum(w[j] * mu[j] for j in OBJECTIVES)
    floor = rho * sum(max(0.0, mu_min - mu[j]) for j in OBJECTIVES)
    return core + aug - floor


def chebyshev_nadir(mu: Dict[str, float], lam: Sequence[float],
                    eps: float = 1e-3, rho: float = 1.0,
                    mu_min: float = 0.0) -> float:
    """The z_ref = 0 (nadir) max-min form. Retained only so that Sec. 6.5's
    reference-point ablation is reproducible."""
    w = dict(zip(OBJECTIVES, lam))
    core = min(w[j] * mu[j] for j in OBJECTIVES)
    aug = eps * sum(w[j] * mu[j] for j in OBJECTIVES)
    floor = rho * sum(max(0.0, mu_min - mu[j]) for j in OBJECTIVES)
    return core + aug - floor


def linear(mu: Dict[str, float], lam: Sequence[float],
           rho: float = 1.0, mu_min: float = 0.0) -> float:
    """Eq. (11): linear scalarisation comparator."""
    w = dict(zip(OBJECTIVES, lam))
    return (sum(w[j] * mu[j] for j in OBJECTIVES)
            - rho * sum(max(0.0, mu_min - mu[j]) for j in OBJECTIVES))


def mean_attainment(mu: Dict[str, float]) -> float:
    return float(np.mean([mu[j] for j in OBJECTIVES]))


def supported_efficient(Mu: np.ndarray, pareto_idx: Sequence[int],
                        tol: float = 1e-9) -> list:
    """Exact test for which Pareto points are SUPPORTED, i.e. optimal for some
    non-negative weighted sum.

    Point i is supported iff there exists lambda >= 0, sum lambda = 1, with
    lambda . (mu_i - mu_k) >= 0 for every k. This is a linear feasibility
    problem, solved here exactly rather than by sampling weight vectors, so the
    count does not depend on how many weightings happen to be drawn.

    Returns the sub-list of pareto_idx that is supported. The complement is the
    set of NON-SUPPORTED efficient solutions -- the ones no linear scalarisation
    can reach at any weighting, which is the quantity Sec. 6.5 reports.
    """
    from scipy.optimize import linprog
    n_obj = Mu.shape[1]
    out = []
    for i in pareto_idx:
        # variables: [lambda_1..lambda_m, t];  maximise t
        # constraints: lambda.(mu_k - mu_i) + t <= 0  for all k
        D = Mu - Mu[i]                       # rows: mu_k - mu_i
        A_ub = np.hstack([D, np.ones((len(Mu), 1))])
        b_ub = np.zeros(len(Mu))
        A_eq = np.hstack([np.ones((1, n_obj)), np.zeros((1, 1))])
        c = np.zeros(n_obj + 1); c[-1] = -1.0          # maximise t
        bnds = [(0.0, 1.0)] * n_obj + [(-1.0, 1.0)]
        r = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=[1.0],
                    bounds=bnds, method="highs")
        if r.status == 0 and (-r.fun) >= -tol:
            out.append(int(i))
    return out


def epsilon_constraint(Mu: np.ndarray, primary: int = 0, n_levels: int = 6,
                       tol: float = 1e-9) -> set:
    """Epsilon-constraint sweep over a finite alternative set.

    Maximise objective `primary` subject to mu_j >= e_j for the remaining
    objectives, over a grid of levels e. Unlike any weighted sum, this reaches
    non-supported efficient solutions, so it serves as an independent
    reference standard. Returns the set of indices attained.
    """
    import itertools
    n_obj = Mu.shape[1]
    others = [j for j in range(n_obj) if j != primary]
    grids = []
    for j in others:
        lo, hi = float(Mu[:, j].min()), float(Mu[:, j].max())
        grids.append(np.linspace(lo, hi, n_levels))
    reached = set()
    for lev in itertools.product(*grids):
        mask = np.ones(len(Mu), dtype=bool)
        for j, e in zip(others, lev):
            mask &= (Mu[:, j] >= e - tol)
        if not mask.any():
            continue
        cand = np.where(mask)[0]
        best = cand[np.argmax(Mu[cand, primary])]
        reached.add(int(best))
    return reached


def pareto_front(points: Sequence[Tuple[float, ...]]) -> list:
    """Indices of non-dominated points; all coordinates larger-is-better."""
    idx = []
    A = np.asarray(points, dtype=float)
    for i in range(len(A)):
        dominated = np.all(A >= A[i], axis=1) & np.any(A > A[i], axis=1)
        if not dominated.any():
            idx.append(i)
    return idx
