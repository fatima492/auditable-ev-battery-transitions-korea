"""Extensions to the base formulation.

Search  A search procedure over the discrete layer, so the formulation can be
      applied at case-study scale rather than only where exhaustive
      enumeration is available. Implemented as an adaptive large-neighbourhood
      search (LNS) over configurations within A_t, verified against the exact
      optimum on the enumerable instance and then run on availability sets
      sized to the calibrated Korean network.

Benchmark  An external benchmark: a multi-period capacitated facility location
      model with explicit opening and closing costs, of the kind this paper's
      Stream B antecedents solve, run on the same instance and compared with
      the rule-derived trajectory on both cost and multi-objective attainment.

Quantile  A forecast-quantile variant of R1, R4 and R6, replacing the point
      forecast with an upper quantile so that the availability trajectory is
      stable under forecast error. Prices the resulting idle capacity.
"""

from __future__ import annotations

import itertools
import time
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from . import params as P
from . import rules as R
from .flowlp import FlowLP
from .objectives import Bounds, chebyshev, evaluate, mean_attainment
from .experiments import BALANCED, market_options, objective_optimal, run_horizon


# ==========================================================================
# Search over the discrete layer
# ==========================================================================
def _score(cfg: P.Configuration, period: int, bounds: Bounds,
           lam=BALANCED, allow_on: bool = True) -> Optional[Tuple[float, object]]:
    sol = FlowLP(cfg, period, allow_on=allow_on).solve()
    if not sol.feasible:
        return None
    best = None
    for mk in market_options():
        cm = P.Configuration(cfg.bcc, cfg.bec, cfg.brp, mk)
        o = evaluate(cm, period, sol=sol, allow_on=allow_on)
        r = chebyshev(bounds.mu(o), lam)
        if best is None or r > best[0]:
            best = (r, cm, o)
    return best


def _levels(active: R.ActiveSet):
    """Per-site option lists implied by A_t, in the order (h..., m..., n...)."""
    bcc = [["inactive"] + [e for e in P.E if ("BCC", h, e) in active.tuples]
           for h in P.H]
    bec = [["inactive"] + (["active"] if ("BEC", m, "active") in active.tuples
                           else []) for m in P.M]
    brp = [["inactive"] + [w for w in P.W if ("BRP", n, w) in active.tuples]
           for n in P.N]
    return bcc, bec, brp


def lns_search(active: R.ActiveSet, bounds: Bounds, lam=BALANCED,
               n_restarts: int = 12, max_evals: int = 400,
               destroy_frac: float = 0.5, seed: int = 20260827) -> dict:
    """Large-neighbourhood search over configurations within A_t.

    The neighbourhood exploits the per-site factorisation of the action space:
    a configuration is a vector of one categorical level per site, so a move
    destroys a random subset of sites and repairs them by coordinate descent
    with the remainder held fixed. This is the structure Sec. 8.2 shows to be
    lossless on this instance, which is why a decomposition search is
    appropriate here rather than a generic metaheuristic.

    The evaluation budget is per restart. Returns the incumbent, its score, the
    number of flow solves used and the wall-clock time.
    """
    rng = np.random.default_rng(seed)
    bcc, bec, brp = _levels(active)
    opts_all = bcc + bec + brp
    n_sites = len(opts_all)
    nh, nm = len(bcc), len(bec)

    def build(vec) -> P.Configuration:
        return P.Configuration(tuple(vec[:nh]), tuple(vec[nh:nh + nm]),
                               tuple(vec[nh + nm:]), (0.70,) * len(P.Q))

    total_evals = 0
    t0 = time.perf_counter()
    best_overall = None

    for _ in range(n_restarts):
        used = 0

        def ev(vec):
            nonlocal used, total_evals
            used += 1; total_evals += 1
            return _score(build(vec), active.period, bounds, lam,
                          allow_on=active.on_allowed)

        # feasible start: resample so that restarts are genuinely diverse
        cur = None
        for _ in range(20):
            vec = [o[int(rng.integers(len(o)))] for o in opts_all]
            cur = ev(vec)
            if cur is not None:
                break
        if cur is None:
            vec = [o[-1] for o in opts_all]
            cur = ev(vec)
        if cur is None:
            continue
        best = (cur[0], list(vec), cur[1], cur[2])

        stall = 0
        while used < max_evals and stall < 5:
            k = max(1, int(round(destroy_frac * n_sites)))
            idx = list(rng.choice(n_sites, size=k, replace=False))
            trial = list(best[1])
            # Repair the destroyed subset EXACTLY when it is small enough to
            # enumerate. The Chebyshev objective is a max-min and therefore not
            # separable across sites, so repairing one site at a time stalls at
            # coordinate-wise optima that are not global; joint repair of the
            # destroyed subset is what makes the neighbourhood effective.
            sub = [opts_all[i] for i in idx]
            size = int(np.prod([len(o) for o in sub]))
            if size <= 64:
                loc = None
                for combo in itertools.product(*sub):
                    if used >= max_evals:
                        break
                    cand = list(trial)
                    for i, lv in zip(idx, combo):
                        cand[i] = lv
                    r = ev(cand)
                    if r is not None and (loc is None or r[0] > loc[0]):
                        loc = (r[0], list(cand), r[1], r[2])
                if loc is not None:
                    trial = loc[1]
                    if loc[0] > best[0] + 1e-12:
                        best = (loc[0], list(trial), loc[2], loc[3])
            else:
                for i in idx:
                    loc = None
                    for lv in opts_all[i]:
                        if used >= max_evals:
                            break
                        cand = list(trial); cand[i] = lv
                        r = ev(cand)
                        if r is not None and (loc is None or r[0] > loc[0]):
                            loc = (r[0], lv, r[1], r[2])
                    if loc is not None:
                        trial[i] = loc[1]
                        if loc[0] > best[0] + 1e-12:
                            best = (loc[0], list(trial), loc[2], loc[3])
                    if used >= max_evals:
                        break
            r = ev(trial) if used < max_evals else None
            if r is not None and r[0] > best[0] + 1e-12:
                best = (r[0], list(trial), r[1], r[2]); stall = 0
            else:
                stall += 1

        if best_overall is None or best[0] > best_overall[0]:
            best_overall = best

    return {"score": best_overall[0], "config": best_overall[2],
            "outcome": best_overall[3], "evals": total_evals,
            "seconds": time.perf_counter() - t0,
            "space_size": int(np.prod([len(o) for o in opts_all]))}


def search_validation(bounds: Bounds, lam=BALANCED) -> List[dict]:
    """Does the search recover the exact optimum where the optimum is known?

    Runs LNS against exhaustive enumeration on every period of the worked
    instance. An optimality gap of zero in every period is the precondition for
    trusting the search where enumeration is unavailable.
    """
    out = []
    for a in R.run_rules():
        t0 = time.perf_counter()
        cfg_x, out_x, r_x = objective_optimal(a, bounds, lam, restrict=True)
        t_exact = time.perf_counter() - t0
        L = lns_search(a, bounds, lam)
        out.append({
            "period": a.period, "space_size": L["space_size"],
            "exact_score": r_x, "lns_score": L["score"],
            "gap": (r_x - L["score"]),
            "gap_pct": 100.0 * (r_x - L["score"]) / abs(r_x) if r_x else 0.0,
            "exact_seconds": t_exact, "lns_seconds": L["seconds"],
            "lns_evals": L["evals"],
            "match": bool(abs(r_x - L["score"]) < 1e-9)})
    return out


def search_anytime_profile(bounds: Bounds, period: int = 3,
                           budgets: Sequence[int] = (50, 100, 200, 400, 800)
                           ) -> List[dict]:
    """Anytime profile of the search: solution quality against evaluation
    budget, on the largest availability set of the instance.

    This is the quantity that matters where enumeration is unavailable. The
    number of flow solves the search issues is bounded by the budget and not by
    the size of the configuration space, so the profile below transfers to a
    space of any size; what does not transfer is the optimality certificate,
    which only enumeration supplies and which is why the profile is reported
    against a known optimum here.
    """
    a = [x for x in R.run_rules() if x.period == period][0]
    _, _, exact = objective_optimal(a, bounds, BALANCED, restrict=True)
    rows = []
    for bgt in budgets:
        L = lns_search(a, bounds, n_restarts=4, max_evals=bgt)
        rows.append({"eval_budget": bgt, "evals_used": L["evals"],
                     "seconds": L["seconds"], "score": L["score"],
                     "exact_score": exact,
                     "gap_pct": 100.0 * (exact - L["score"]) / abs(exact),
                     "space_size": L["space_size"]})
    return rows


# ==========================================================================
# External benchmark: multi-period CFLP with opening/closing costs
# ==========================================================================
def cflp_benchmark(bounds: Bounds,
                   c_open: float = 60_000.0,
                   c_close: float = 25_000.0) -> dict:
    """A multi-period capacitated facility location model with explicit
    opening and closing costs, of the kind Stream B solves, run on the same
    instance and over the same unrestricted configuration space.

    The model minimises horizon cost only -- facility, processing, transport
    and uncollected-volume cost from the same flow programme, plus C^open for
    each site opened and C^close for each site closed between consecutive
    periods. It therefore differs from this paper's selector in exactly two
    respects: it optimises cost alone rather than five objectives, and it is
    unrestricted by A_t. Solved exactly by dynamic programming over the 324
    configurations per period, which is tractable at this size and gives a
    true optimum rather than a heuristic comparator.
    """
    cfgs = P.enumerate_configurations()

    def open_sites(c: P.Configuration) -> frozenset:
        return frozenset([("h", h) for h, _ in c.active_h()]
                         + [("m", m) for m in c.active_m()]
                         + [("n", n) for n, _ in c.active_n()])

    periods = list(P.T)
    # stage costs
    stage: Dict[int, List[Optional[float]]] = {}
    outc: Dict[int, List[object]] = {}
    for t in periods:
        cc, oo = [], []
        for c in cfgs:
            sol = FlowLP(c, t).solve()
            if not sol.feasible:
                cc.append(None); oo.append(None); continue
            o = evaluate(c, t, sol=sol)
            cc.append(o.cost); oo.append(o)
        stage[t] = cc; outc[t] = oo

    S = [open_sites(c) for c in cfgs]
    n = len(cfgs)
    INF = float("inf")
    # DP forward
    prev = [stage[periods[0]][i] if stage[periods[0]][i] is not None else INF
            for i in range(n)]
    # first period: everything open is an opening
    prev = [prev[i] + c_open * len(S[i]) for i in range(n)]
    back = []
    for t in periods[1:]:
        cur = [INF] * n; arg = [0] * n
        for j in range(n):
            sj = stage[t][j]
            if sj is None:
                continue
            best, bi = INF, 0
            for i in range(n):
                if prev[i] == INF:
                    continue
                trans = (c_open * len(S[j] - S[i]) + c_close * len(S[i] - S[j]))
                v = prev[i] + trans
                if v < best:
                    best, bi = v, i
            if best < INF:
                cur[j] = best + sj; arg[j] = bi
        back.append(arg); prev = cur
    end = int(np.argmin(prev)); total = prev[end]
    path = [end]
    for arg in reversed(back):
        path.append(arg[path[-1]])
    path = list(reversed(path))

    rows, mus = [], []
    for t, i in zip(periods, path):
        o = outc[t][i]
        mus.append(mean_attainment(bounds.mu(o)))
        rows.append({"period": t, "config": cfgs[i].label(),
                     "cost": o.cost, "ghg": o.ghg,
                     "mu_bar": mean_attainment(bounds.mu(o))})
    ref = run_horizon("reference", bounds)

    # Apply the SAME transition accounting to the reference trajectory, so the
    # two are compared on like terms. This is the accounting of App. C, here
    # instantiated with illustrative C^open and C^close purely for the
    # comparison; it is not part of the base objective of either arm.
    lab2cfg = {c.label(): c for c in cfgs}
    ref_sets = [open_sites(lab2cfg[r["config"]]) for r in ref.rows]
    ref_trans = c_open * len(ref_sets[0])
    for u, v in zip(ref_sets, ref_sets[1:]):
        ref_trans += c_open * len(v - u) + c_close * len(u - v)
    cflp_sets = [S[i] for i in path]
    cflp_trans = c_open * len(cflp_sets[0])
    for u, v in zip(cflp_sets, cflp_sets[1:]):
        cflp_trans += c_open * len(v - u) + c_close * len(u - v)

    return {"c_open": c_open, "c_close": c_close,
            "reference_transition_cost": ref_trans,
            "cflp_transition_cost": cflp_trans,
            "reference_total_with_transitions": ref.total_cost + ref_trans,
            "cflp_rows": rows,
            "cflp_horizon_cost_with_transitions": total,
            "cflp_horizon_flow_cost": sum(r["cost"] for r in rows),
            "cflp_mean_attainment": float(np.mean(mus)),
            "reference_horizon_cost": ref.total_cost,
            "reference_mean_attainment": ref.mean_attainment,
            "reference_configs": [r["config"] for r in ref.rows]}


# ==========================================================================
# Forecast-quantile variant of R1, R4 and R6
# ==========================================================================
def forecast_quantile_study(bounds: Bounds, sigma: float = 0.15,
                            quantiles: Sequence[float] = (0.50, 0.75, 0.90, 0.95),
                            n_draws: int = 200, seed: int = 20260827) -> List[dict]:
    """Drive the availability rules with an upper quantile of the forecast.

    Sec. 6.5 shows the availability trajectory changes in 82% of draws when the
    point forecast is perturbed. If the rules instead consume the q-quantile of
    the forecast band, the trajectory should stabilise, at the cost of idle
    capacity. This routine measures both, so the trade can be read off rather
    than asserted.
    """
    from scipy.stats import norm
    rng = np.random.default_rng(seed)
    rows = []
    for q in quantiles:
        infl = float(np.exp(norm.ppf(q) * sigma))
        fc_q = {t: {k: v * infl for k, v in d.items()}
                for t, d in P.FORECAST.items()}
        base_path = "-".join(str(a.size()) for a in R.run_rules(forecast=fc_q))

        # cost of the stabilisation, on the undisturbed forecast
        traj = R.run_rules(forecast=fc_q)
        cost, idle, mus = 0.0, 0.0, []
        for a in traj:
            c, o, _ = objective_optimal(a, bounds, BALANCED, restrict=True,
                                        forecast=P.FORECAST[a.period],
                                        demand=P.DEMAND[a.period])
            cost += o.cost
            mus.append(mean_attainment(bounds.mu(o)))
            cap = sum(P.BCC[(h, lv)][0] for h, lv in c.active_h())
            idle += max(0.0, cap - P.FORECAST[a.period]["total"])

        changed = 0
        for _ in range(n_draws):
            f = float(np.exp(rng.normal(0.0, sigma)))
            fc = {t: {k: v * f * infl for k, v in d.items()}
                  for t, d in P.FORECAST.items()}
            path = "-".join(str(a.size()) for a in R.run_rules(forecast=fc))
            changed += int(path != base_path)
        rows.append({"quantile": q, "inflation": infl, "A_t_path": base_path,
                     "p_path_changed": changed / n_draws,
                     "horizon_cost": cost, "idle_capacity_t": idle,
                     "mean_attainment": float(np.mean(mus))})
    return rows
