"""Selectors, instance-local bounds, the ULC* threshold, and the experiments
reported in the manuscript's numerical study.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from . import params as P
from . import rules as R
from .flowlp import FlowLP
from .objectives import (OBJECTIVES, Bounds, Outcome, chebyshev,
                         chebyshev_nadir, epsilon_constraint, evaluate,
                         linear, mean_attainment, pareto_front,
                         supported_efficient)

BALANCED = tuple([0.2] * 5)


def market_options():
    """The nine per-market service-level commitments."""
    import itertools
    return [tuple(v) for v in itertools.product(P.SERVICE_MENU, repeat=len(P.Q))]


# --------------------------------------------------------------------------
# Instance-local BPV/WPV bounds
# --------------------------------------------------------------------------
def compute_bounds(configs: Optional[Sequence[P.Configuration]] = None,
                   periods: Sequence[int] = tuple(P.T),
                   traj: Optional[List[R.ActiveSet]] = None
                   ) -> Tuple[Bounds, int, int]:
    """Enumerate all configurations at all periods; retain mandate-compliant
    (configuration, period) pairs; take the extreme attained value per
    objective. Returns (bounds, n_pairs_total, n_pairs_compliant)."""
    configs = list(configs or P.enumerate_configurations())
    on = {a.period: a.on_allowed for a in (traj or R.run_rules())}
    vals = {j: [] for j in OBJECTIVES}
    total = compliant = 0
    mkts = market_options()
    for t in periods:
        for c in configs:
            # The market commitment does not enter the flow programme, so the
            # LP is solved once per structural configuration and reused across
            # the nine service-level combinations.
            sol = FlowLP(c, t, allow_on=on.get(t, True)).solve()
            for mk in mkts:
                total += 1
                o = evaluate(P.Configuration(c.bcc, c.bec, c.brp, mk), t,
                             sol=sol, demand=P.DEMAND[t])
                if not (o.feasible and o.mandate_ok):
                    continue
                compliant += 1
                for j, v in zip(OBJECTIVES, o.vector()):
                    vals[j].append(v)
    bpv, wpv = {}, {}
    for j in OBJECTIVES:
        arr = np.array(vals[j])
        if j == "soc":
            bpv[j], wpv[j] = float(arr.max()), float(arr.min())
        else:
            bpv[j], wpv[j] = float(arr.min()), float(arr.max())
    return Bounds(bpv, wpv), total, compliant


# --------------------------------------------------------------------------
# Selectors
# --------------------------------------------------------------------------
def objective_optimal(active: R.ActiveSet, bounds: Bounds,
                      lam: Sequence[float] = BALANCED,
                      restrict: bool = True,
                      theta: Optional[Dict[str, float]] = None,
                      forecast=None, demand=None,
                      disabled: Tuple[str, ...] = ()) -> Tuple[P.Configuration, Outcome, float]:
    """Best configuration by augmented Chebyshev objective.

    restrict=True  -> search within A_t          (objective-optimal reference)
    restrict=False -> search all configurations  (unrestricted oracle)
    """
    pool = (R.configurations_within(active) if restrict
            else P.enumerate_configurations())
    best = None
    for c in pool:
        sol = FlowLP(c, active.period, forecast=forecast, demand=demand,
                     theta=theta, allow_on=active.on_allowed,
                     disabled=disabled).solve()
        if not sol.feasible:
            continue
        for mk in market_options():
            cm = P.Configuration(c.bcc, c.bec, c.brp, mk)
            o = evaluate(cm, active.period, sol=sol, theta=theta,
                         forecast=forecast, demand=demand,
                         allow_on=active.on_allowed, disabled=disabled)
            r = chebyshev(bounds.mu(o), lam)
            if best is None or r > best[2]:
                best = (cm, o, r)
    return best


def greedy(active: R.ActiveSet, bounds: Bounds,
           theta: Optional[Dict[str, float]] = None,
           forecast=None, demand=None,
           disabled: Tuple[str, ...] = ()) -> Tuple[P.Configuration, Outcome, float]:
    """Myopic non-learning rule: open the cheapest sufficient capacity, no
    objective optimisation. Cheapest per tonne at each tier, admitting sites
    until forecast coverage is met; cheapest technology at the recycling tier."""
    t = active.period
    fc = forecast or P.FORECAST[t]
    need = fc["total"]

    bcc = ["inactive"] * len(P.H)
    got = 0.0
    cand = sorted(
        [(h, e) for h in sorted(active.h_sites) for e in P.E
         if ("BCC", h, e) in active.tuples and h not in disabled],
        key=lambda he: P.BCC[he][1] / P.BCC[he][0])
    used = set()
    for h, e in cand:
        if got >= need:
            break
        if h in used:
            continue
        used.add(h)
        bcc[P.H.index(h)] = e
        got += P.BCC[(h, e)][0]
    # ensure sufficiency: upgrade to the largest level if still short
    if got < need:
        for h in sorted(active.h_sites):
            if h in disabled:
                continue
            best_e = max([e for e in P.E if ("BCC", h, e) in active.tuples],
                         key=lambda e: P.BCC[(h, e)][0], default=None)
            if best_e and bcc[P.H.index(h)] != best_e:
                got += P.BCC[(h, best_e)][0] - (
                    P.BCC[(h, bcc[P.H.index(h)])][0]
                    if bcc[P.H.index(h)] != "inactive" else 0)
                bcc[P.H.index(h)] = best_e
            if got >= need:
                break

    bec = ["inactive"] * len(P.M)
    got = 0.0
    for m in sorted(active.m_sites, key=lambda m: P.BEC[m][1] / P.BEC[m][0]):
        if got >= need or m in disabled:
            continue
        if ("BEC", m, "active") in active.tuples:
            bec[P.M.index(m)] = "active"
            got += P.BEC[m][0]

    brp = ["inactive"] * len(P.N)
    got = 0.0
    cand_n = sorted(
        [(n, w) for n in sorted(active.n_sites) for w in P.W
         if ("BRP", n, w) in active.tuples and n not in disabled],
        key=lambda nw: P.BRP[nw][1] / P.BRP[nw][0])
    used = set()
    for n, w in cand_n:
        if got >= need:
            break
        if n in used:
            continue
        used.add(n)
        brp[P.N.index(n)] = w
        got += P.BRP[(n, w)][0]

    c = P.Configuration(tuple(bcc), tuple(bec), tuple(brp))
    o = evaluate(c, t, theta=theta, forecast=forecast, demand=demand,
                 allow_on=active.on_allowed, disabled=disabled)
    return c, o, chebyshev(bounds.mu(o), BALANCED)


# --------------------------------------------------------------------------
# Horizon runs
# --------------------------------------------------------------------------
@dataclass
class HorizonResult:
    rows: List[dict]
    mean_attainment: float
    total_cost: float


def run_horizon(selector: str, bounds: Bounds, lam=BALANCED,
                theta: Optional[Dict[str, float]] = None,
                forecast: Optional[Dict[int, Dict[str, float]]] = None,
                demand: Optional[Dict[int, Dict[str, float]]] = None,
                disabled_at: Optional[Dict[int, Tuple[str, ...]]] = None
                ) -> HorizonResult:
    fc = forecast or P.FORECAST
    dm = demand or P.DEMAND
    dis = disabled_at or {}
    traj = R.run_rules(forecast=fc)
    rows, mus, cost = [], [], 0.0
    for a in traj:
        d = dis.get(a.period, ())
        if selector == "oracle":
            c, o, r = objective_optimal(a, bounds, lam, restrict=False,
                                        theta=theta, forecast=fc[a.period],
                                        demand=dm[a.period], disabled=d)
        elif selector == "reference":
            c, o, r = objective_optimal(a, bounds, lam, restrict=True,
                                        theta=theta, forecast=fc[a.period],
                                        demand=dm[a.period], disabled=d)
        elif selector == "greedy":
            c, o, r = greedy(a, bounds, theta=theta, forecast=fc[a.period],
                             demand=dm[a.period], disabled=d)
        else:
            raise ValueError(selector)
        mu = bounds.mu(o)
        mbar = mean_attainment(mu)
        mus.append(mbar)
        cost += o.cost
        rows.append({"period": a.period, "selector": selector,
                     "config": c.label(), "cost": o.cost, "ghg": o.ghg,
                     "jobs": o.soc, "nres": o.nres, "resp": o.resp,
                     "mu_bar": mbar, "R_t": r, "A_t": a.size(),
                     "mandate_ok": o.mandate_ok})
    return HorizonResult(rows, float(np.mean(mus)), cost)


# --------------------------------------------------------------------------
# ULC* threshold (Proposition 1 / Sec. 6.2)
# --------------------------------------------------------------------------
def ulc_bound_flow() -> float:
    """The analytic bound of Proposition 1 on the FLOW-level threshold:

        ULC*_flow <= max_x [ OPRC_x + max_w ORCY_{x,w} + sum of arc transport
                             costs on the most expensive collect-and-process
                             path ]

    This bounds the penalty at which U = 0 in every optimal basis of the flow
    programme for a FIXED configuration with sufficient capacity. It does NOT
    bound the selection-level threshold ULC*_sel, which is a property of the
    discrete layer; the two are distinct quantities and are kept under separate
    symbols.
    """
    path = (max(P.transport_cost("kh", k, h) for k in P.K for h in P.H)
            + max(P.transport_cost("hm", h, m) for h in P.H for m in P.M)
            + max(P.transport_cost("mn", m, n) for m in P.M for n in P.N)
            + max(P.transport_cost("nq", n, q) for n in P.N for q in P.Q))
    return max(P.OPRC[x] + max(P.ORCY[(x, w)] for w in P.W) for x in P.X) + path


def ulc_threshold_flow(lo: float = 0.0, hi: float = 60_000.0,
                       tol: float = 1.0) -> float:
    """Smallest penalty at which the FLOW programme collects all volume, for
    every capacity-sufficient configuration. This is the quantity Proposition 1
    bounds, and it is computed here so the bound can be checked numerically."""
    original = P.ULC

    def sufficient(c, t) -> bool:
        """Capacity-sufficient at EVERY tier, not only at collection.

        Requiring only that COLLECTION capacity cover B_hat is too weak:
        conservation forces collected volume downstream, so a configuration
        with ample collection capacity but a short evaluation or recycling tier
        leaves U > 0 at any finite penalty, and no threshold exists. Bisecting
        under the weak hypothesis returns NaN. The hypothesis used here is
        capacity-sufficiency at every tier, as stated in the manuscript.
        """
        B = P.FORECAST[t]["total"]
        h_cap = sum(P.BCC[(h, lv)][0] for h, lv in c.active_h())
        m_cap = sum(P.BEC[m][0] for m in c.active_m())
        n_cap = sum(P.BRP[(n, lv)][0] for n, lv in c.active_n())
        return (h_cap >= B - 1e-9 and m_cap >= B - 1e-9
                and n_cap >= B * (1.0 - P.PHI_SL * P.FORECAST[t]["x1"] / B) - 1e-9)

    cfgs = [c for c in P.enumerate_configurations()
            if all(sufficient(c, t) for t in P.T)]

    def collects_all(u: float) -> bool:
        P.ULC = u
        for t in P.T:
            for c in cfgs:
                s = FlowLP(c, t).solve()
                if (not s.feasible) or s.uncollected > 1e-6:
                    return False
        return True

    try:
        if not collects_all(hi):
            return float("nan")
        while hi - lo > tol:
            mid = 0.5 * (lo + hi)
            if collects_all(mid):
                hi = mid
            else:
                lo = mid
        return hi
    finally:
        P.ULC = original


def ulc_threshold(bounds: Bounds, lo: float = 0.0, hi: float = 60_000.0,
                  tol: float = 1.0) -> float:
    """ULC*_sel: the smallest penalty at which the objective-optimal SELECTION
    collects all volume in every period. Strictly a discrete-layer quantity and
    not the one Proposition 1 bounds."""
    import copy
    original = P.ULC

    def collects_all(u: float) -> bool:
        P.ULC = u
        traj = R.run_rules()
        for a in traj:
            c, o, r = objective_optimal(a, bounds, BALANCED, restrict=True)
            if o.uncollected > 1e-6:
                return False
        return True

    try:
        if not collects_all(hi):
            return float("nan")
        while hi - lo > tol:
            mid = 0.5 * (lo + hi)
            if collects_all(mid):
                hi = mid
            else:
                lo = mid
        return hi
    finally:
        P.ULC = original


# --------------------------------------------------------------------------
# Scalarisation study (Sec. 6.5)
# --------------------------------------------------------------------------
def scalarisation_study(bounds: Bounds, period: int = 3, n_draws: int = 6000,
                        seed: int = 20260827) -> dict:
    rng = np.random.default_rng(seed)
    traj = R.run_rules()
    a = [x for x in traj if x.period == period][0]
    pool = R.configurations_within(a)

    mus, keep = [], []
    for c in pool:
        sol = FlowLP(c, period, allow_on=a.on_allowed).solve()
        if not sol.feasible:
            continue
        for mk in market_options():
            cm = P.Configuration(c.bcc, c.bec, c.brp, mk)
            o = evaluate(cm, period, sol=sol, demand=P.DEMAND[period])
            if o.feasible and o.mandate_ok:
                m = bounds.mu(o)
                mus.append([m[j] for j in OBJECTIVES])
                keep.append(cm.label() + "|" + "/".join(f"{v:.2f}" for v in mk))
    Mu = np.array(mus)
    pf = pareto_front([tuple(r) for r in Mu])

    def sweep(weights, fn):
        reached = set()
        for w in weights:
            d = dict(zip(OBJECTIVES, w))
            scores = [fn({j: Mu[i][k] for k, j in enumerate(OBJECTIVES)}, w)
                      for i in range(len(Mu))]
            reached.add(int(np.argmax(scores)))
        return reached

    dense = rng.dirichlet(np.ones(5), size=n_draws)
    grid = rng.dirichlet(np.ones(5), size=15)

    r_grid = sweep(grid, linear)
    r_lin = sweep(dense, linear)
    r_cheb = sweep(dense, chebyshev)              # utopian reference point
    r_cheb0 = sweep(dense, chebyshev_nadir)       # z_ref = 0 ablation
    r_eps = epsilon_constraint(Mu) & set(pf)
    pfs = set(pf)

    # Exact partition of the efficient set into supported and non-supported,
    # by linear feasibility rather than by sampling weights.
    sup = set(supported_efficient(Mu, pf))
    nonsup = pfs - sup

    def hv(reached):
        """Monte Carlo hypervolume as a share of the full front's, nadir ref."""
        R_ = rng.random((20000, 5)) * Mu[pf].max(axis=0)
        dom = lambda S: np.mean([np.any(np.all(Mu[list(S)] >= p, axis=1))
                                 for p in R_]) if S else 0.0
        return dom(reached) / max(dom(pfs), 1e-12)

    return {
        "n_configs": len(Mu), "n_pareto": len(pf),
        "n_supported": len(sup), "n_nonsupported": len(nonsup),
        "supported_share": len(sup) / max(len(pfs), 1),
        "grid_solutions": len(r_grid), "grid_pareto": len(r_grid & pfs),
        "grid_hv": hv(r_grid),
        "linear_solutions": len(r_lin), "linear_pareto": len(r_lin & pfs),
        "linear_hv": hv(r_lin),
        "cheb_solutions": len(r_cheb), "cheb_pareto": len(r_cheb & pfs),
        "cheb_hv": hv(r_cheb),
        "cheb0_solutions": len(r_cheb0), "cheb0_pareto": len(r_cheb0 & pfs),
        "cheb0_hv": hv(r_cheb0),
        "eps_pareto": len(r_eps), "eps_hv": hv(r_eps),
        # How much of the NON-SUPPORTED set each method recovers. The linear
        # arms recover none of it by construction; that is the theorem, not a
        # finding. What is a finding is how large the non-supported set is and
        # how much of it the corrected Chebyshev sweep actually reaches.
        "cheb_recovers_nonsupported": len(nonsup & r_cheb),
        "cheb0_recovers_nonsupported": len(nonsup & r_cheb0),
        "eps_recovers_nonsupported": len(nonsup & r_eps),
        "linear_reaches_nonsupported": len(nonsup & r_lin),
        "unreachable_linear": len(pfs - r_lin),
        "cheb_recovers": len((pfs - r_lin) & r_cheb),
        "mu_matrix": Mu, "pareto_idx": pf,
        "supported_idx": sorted(sup), "nonsupported_idx": sorted(nonsup),
        "reached_linear": r_lin, "reached_cheb": r_cheb, "reached_grid": r_grid,
        "reached_cheb0": r_cheb0, "reached_eps": r_eps,
    }


# --------------------------------------------------------------------------
# Reserve margin in R1
# --------------------------------------------------------------------------
def reserve_margin_sweep(bounds: Bounds,
                         values: Sequence[float] = (0.0, 0.05, 0.10, 0.15,
                                                    0.20, 0.25, 0.30),
                         scenarios: Optional[dict] = None) -> List[dict]:
    """Sweep the reserve margin r_res in R1 and report, for each value, the
    horizon cost, the idle capacity carried, and how many of the disruption
    scenarios admit a mandate-compliant configuration.

    Sec. 6.7 identifies r_res as the single remedy for the two infeasible
    disruption scenarios. Sweeping it converts that limitation into a stated
    resilience-versus-idle-capacity trade-off rather than leaving it as an
    unquantified remark.
    """
    from .rules import run_rules
    scen = scenarios or {
        "D1 forced BRP deactivation (n1, t3)": {"disabled_at": {3: ("n1",)}},
        "D2 demand shock +30% (t3,t4)": {"demand": {3: 1.30, 4: 1.30}},
        "D3 demand shock +50% (t3,t4)": {"demand": {3: 1.50, 4: 1.50}},
        "D4 supply shock -25% at t3": {"supply": {3: 0.75}},
        "D5 supply shock +25% at t3": {"supply": {3: 1.25}},
    }
    out = []
    for r_res in values:
        fc_res = {t: {k: v * (1.0 + r_res) for k, v in d.items()}
                  for t, d in P.FORECAST.items()}
        # R1/R4/R6 are driven by the inflated coverage target; the flow
        # programme still faces the true forecast.
        traj = run_rules(forecast=fc_res)
        traj_true = []
        for a in traj:
            a.period = a.period
            traj_true.append(a)

        rows, mus, cost, idle = [], [], 0.0, 0.0
        for a in traj_true:
            c, o, r = objective_optimal(a, bounds, BALANCED, restrict=True,
                                        forecast=P.FORECAST[a.period],
                                        demand=P.DEMAND[a.period])
            mus.append(mean_attainment(bounds.mu(o)))
            cost += o.cost
            cap = sum(P.BCC[(h, lv)][0] for h, lv in c.active_h())
            idle += max(0.0, cap - P.FORECAST[a.period]["total"])

        n_feas = 0
        for name, spec in scen.items():
            fc = {t: dict(v) for t, v in P.FORECAST.items()}
            for t, s in spec.get("supply", {}).items():
                for kk in fc[t]:
                    fc[t][kk] *= s
            dmd = {t: dict(v) for t, v in P.DEMAND.items()}
            for t, s in spec.get("demand", {}).items():
                for kk in dmd[t]:
                    dmd[t][kk] *= s
            dis = spec.get("disabled_at") or {}
            fc_r = {t: {k: v * (1.0 + r_res) for k, v in d.items()}
                    for t, d in fc.items()}
            ok = True
            for a in run_rules(forecast=fc_r):
                d = dis.get(a.period, ())
                if not any(evaluate(cc, a.period, forecast=fc[a.period],
                                    demand=dmd[a.period],
                                    allow_on=a.on_allowed,
                                    disabled=d).mandate_ok
                           for cc in R.configurations_within(a)):
                    ok = False
                    break
            n_feas += int(ok)

        out.append({"r_res": r_res,
                    "A_t_path": "-".join(str(a.size()) for a in traj_true),
                    "mean_attainment": float(np.mean(mus)),
                    "horizon_cost": cost,
                    "idle_capacity_t": idle,
                    "scenarios_feasible": n_feas,
                    "scenarios_total": len(scen)})
    return out


# --------------------------------------------------------------------------
# Forecast-error propagation
# --------------------------------------------------------------------------
def forecast_error_study(bounds: Bounds, n_draws: int = 200,
                         sigma: float = 0.15, seed: int = 20260827) -> dict:
    """Perturb the forecast B_hat that DRIVES R1-R6 and report how often the
    availability trajectory changes.

    This is a different uncertainty from the parameter-value fuzziness of
    Sec. 6.6: that varies costs and yields with the trajectory held fixed,
    whereas this varies the single quantity every rule is a function of. It is
    therefore the uncertainty to which the availability layer is actually
    exposed.
    """
    from .rules import run_rules
    rng = np.random.default_rng(seed)
    base = "-".join(str(a.size()) for a in run_rules())
    paths, n_changed, mand = {}, 0, 0
    for _ in range(n_draws):
        fc = {}
        for t, d in P.FORECAST.items():
            f = float(np.exp(rng.normal(0.0, sigma)))
            fc[t] = {k: v * f for k, v in d.items()}
        traj = run_rules(forecast=fc)
        path = "-".join(str(a.size()) for a in traj)
        paths[path] = paths.get(path, 0) + 1
        n_changed += int(path != base)
        ok = True
        for a in traj:
            if not any(evaluate(c, a.period, forecast=fc[a.period],
                                demand=P.DEMAND[a.period],
                                allow_on=a.on_allowed).mandate_ok
                       for c in R.configurations_within(a)):
                ok = False
                break
        mand += int(ok)
    return {"sigma": sigma, "n_draws": n_draws, "base_path": base,
            "p_path_changed": n_changed / n_draws,
            "p_mandate_reachable": mand / n_draws,
            "distinct_paths": len(paths),
            "path_counts": dict(sorted(paths.items(), key=lambda kv: -kv[1]))}


# --------------------------------------------------------------------------
# Revenue-bearing variant
# --------------------------------------------------------------------------
def revenue_variant(bounds: Bounds,
                    prices: Optional[Dict[str, float]] = None) -> dict:
    """Does the collection mandate still bind once recovered mineral earns
    revenue?

    Assumption 1 and Proposition 1 both rest on collection being net-costly.
    Subtracting a revenue term reduces the net cost of a collected tonne by
    sum_y lambda_{x,y,w} * price_y, which lowers the flow-level threshold and,
    if the net cost turns negative, removes the need for a mandate at all. We
    compute the net cost per tonne at each (type, technology) and report the
    price at which it changes sign.
    """
    pr = prices or P.MINERAL_PRICE
    p_bar = float(np.mean(list(pr.values())))
    path = (max(P.transport_cost("kh", k, h) for k in P.K for h in P.H)
            + max(P.transport_cost("hm", h, m) for h in P.H for m in P.M)
            + max(P.transport_cost("mn", m, n) for m in P.M for n in P.N)
            + max(P.transport_cost("nq", n, q) for n in P.N for q in P.Q))
    rows = []
    for x in P.X:
        for w in P.W:
            gross = P.OPRC[x] + P.ORCY[(x, w)] + path
            rev = P.LAMBDA[(x, w)] * p_bar
            net = gross - rev
            breakeven = gross / P.LAMBDA[(x, w)]
            rows.append({"type": x, "tech": w, "gross_cost": gross,
                         "revenue": rev, "net_cost": net,
                         "breakeven_price": breakeven})
    return {"mean_price": p_bar, "rows": rows,
            "still_net_costly": all(r["net_cost"] > 0 for r in rows),
            "min_breakeven_price": min(r["breakeven_price"] for r in rows)}
