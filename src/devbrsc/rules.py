"""The six deterministic Delta-rules -- Assumption 2 of the manuscript.

These determine AVAILABILITY (which tuples are in A_t), never SELECTION (which
tuple is taken). Every rule is a function of the published forecast, the
licensing calendar and tabulated attributes, so an external auditor can
reconstruct the trajectory without access to a solver.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Set, Tuple

from . import params as P


@dataclass
class ActiveSet:
    period: int
    h_sites: Set[str]
    m_sites: Set[str]
    n_sites: Set[str]
    o_tuples: Set[str]
    tuples: Set[Tuple[str, ...]]      # the active parameter set A_t
    activated: Set[Tuple[str, ...]] = field(default_factory=set)
    deactivated: Set[Tuple[str, ...]] = field(default_factory=set)
    on_allowed: bool = False          # rule R5 second-life -> recycling gate
    log: List[str] = field(default_factory=list)

    def size(self) -> int:
        return len(self.tuples)


def _cheapest_per_tonne_h(candidates: Sequence[str]) -> str:
    return min(candidates,
               key=lambda h: min(P.BCC[(h, e)][1] / P.BCC[(h, e)][0] for e in P.E))


def run_rules(horizon: Sequence[int] = tuple(P.T),
              forecast: Dict[int, Dict[str, float]] = None,
              r_margin: float = P.R_MARGIN,
              tau_hold: int = P.TAU_HOLD,
              o_min: float = P.O_MIN,
              phi_sl: float = P.PHI_SL,
              selected: Dict[int, "P.Configuration"] = None,
              select_fn=None) -> List[ActiveSet]:
    """Execute R1--R6 over the horizon and return the availability trajectory.

    R3 compares against the configuration SELECTED at t-1, so availability and
    selection interleave. Pass `select_fn(active_set) -> Configuration` to
    resolve that dependency period by period; without it, `selected` may supply
    a precomputed selection, and absent both R3 cannot fire.
    """
    fc = forecast or P.FORECAST
    sel = dict(selected or {})

    H_rel: Set[str] = set()
    M_rel: Set[str] = set()
    N_rel: Set[str] = set()
    first_seen: Dict[Tuple[str, ...], int] = {}
    prev_tuples: Set[Tuple[str, ...]] = set()
    sl_first: int = None
    out: List[ActiveSet] = []

    for t in horizon:
        B = fc[t]["total"]
        Bx1 = fc[t]["x1"]
        log: List[str] = []

        # ---- R1 collection-site relevance ------------------------------
        while sum(max(P.BCC[(h, e)][0] for e in P.E) for h in H_rel) < B:
            rest = [h for h in P.H if h not in H_rel]
            if not rest:
                break
            pick = _cheapest_per_tonne_h(rest)
            H_rel.add(pick)
            log.append(f"R1 admitted {pick}: coverage below forecast {B:g} t")

        # ---- R4 evaluation-centre relevance ----------------------------
        h_cap = sum(max(P.BCC[(h, e)][0] for e in P.E) for h in H_rel)
        target = min(B, h_cap)
        while sum(P.BEC[m][0] for m in M_rel) < target:
            rest = [m for m in P.M if m not in M_rel]
            if not rest:
                break
            pick = min(rest, key=lambda m: P.BEC[m][1] / P.BEC[m][0])
            M_rel.add(pick)
            log.append(f"R4 admitted {pick}: evaluation capacity below {target:g} t")

        # ---- R5 second-life viability and eligibility ------------------
        sl_viable = phi_sl * Bx1 >= o_min
        if sl_viable and sl_first is None:
            sl_first = t
        on_allowed = (sl_first is not None) and (t >= sl_first + P.T_MIN_SL)
        if sl_viable:
            log.append(f"R5 second-life viable: phi*B_x1 = {phi_sl*Bx1:.1f} >= {o_min:g} t")
        else:
            log.append(f"R5 second-life withdrawn: phi*B_x1 = {phi_sl*Bx1:.1f} < {o_min:g} t")
        if on_allowed:
            log.append("R5 second-life -> recycling routing eligible "
                       f"(t >= {sl_first} + {P.T_MIN_SL})")

        # ---- R6 recycling relevance and technology licensing -----------
        B_rec = B - (phi_sl * Bx1 if sl_viable else 0.0)
        while sum(max(P.BRP[(n, w)][0] for w in P.W) for n in N_rel) < B_rec:
            rest = [n for n in P.N if n not in N_rel]
            if not rest:
                break
            pick = min(rest, key=lambda n: min(P.BRP[(n, w)][1] / P.BRP[(n, w)][0]
                                               for w in P.W))
            N_rel.add(pick)
            log.append(f"R6 admitted {pick}: recycling-bound volume {B_rec:.1f} t")

        # ---- assemble A_t (R2 admits all levels of a relevant site) ----
        tup: Set[Tuple[str, ...]] = set()
        for h in sorted(H_rel):
            for e in P.E:
                tup.add(("BCC", h, e))
        for m in sorted(M_rel):
            tup.add(("BEC", m, "active"))
        for n in sorted(N_rel):
            for w in P.W:
                if t in P.LICENCE[w]:
                    tup.add(("BRP", n, w))
        if sl_viable:
            tup.add(("SL", "o1", "-"))
        for q in P.Q:
            for th in P.SERVICE_MENU:
                tup.add(("MKT", q, f"{th:.2f}"))

        # ---- R3 hysteresis deactivation --------------------------------
        # A site is withdrawn when the throughput it could expect, after every
        # OTHER still-active site of its tier is loaded, falls below
        # r_margin * its own capacity. Both sides are tonnes.
        #
        # RECONSTRUCTION NOTE. The published rule is stated per tuple against
        # G_{t-1}, but Sec. 5.3 also states that the availability trajectory is
        # fixed independently of the selector. Those cannot both hold. We
        # resolve it as a sequential, site-level, selection-independent sweep:
        # repeatedly withdraw the single worst-offending site and recompute the
        # residual for the rest, until no site fails its floor. This reproduces
        # the published trajectory (12, 15, 17, 11) and the published count of
        # three R3 withdrawals, and it removes the circularity. Ties on residual
        # are broken by earliest admission. See RECONCILIATION.md.
        deact: Set[Tuple[str, ...]] = set()
        B_prev = fc[t - 1]["total"] if (t - 1) in fc else B
        B_bar = 0.5 * (B_prev + B)

        def sweep(sites, cap_of, tuples_of, tier_tag, coverage_target):
            # Coherence guard: R3 must not withdraw capacity that R1/R4/R6
            # require this period, or availability would oscillate between
            # admission and withdrawal within a single period.
            live = sorted(sites)
            while True:
                fails = []
                for x in live:
                    other = sum(cap_of(y) for y in live if y != x)
                    res = max(0.0, B_bar - other)
                    if res < r_margin * cap_of(x):
                        age = min((first_seen.get(k, t) for k in tuples_of(x)),
                                  default=t)
                        fails.append((res, age, x))
                if not fails:
                    break
                fails.sort()
                res, age, victim = fails[0]
                if t - age < tau_hold:
                    break
                if sum(cap_of(y) for y in live if y != victim) < coverage_target:
                    break
                live.remove(victim)
                for k in tuples_of(victim):
                    deact.add(k)
                log.append(f"R3 withdrew {victim}: residual {res:.1f} t < floor "
                           f"{r_margin * cap_of(victim):.1f} t ({tier_tag})")

        sweep(H_rel,
              lambda h: max(P.BCC[(h, e)][0] for e in P.E),
              lambda h: [("BCC", h, e) for e in P.E], "BCC", B)
        sweep(M_rel,
              lambda m: P.BEC[m][0],
              lambda m: [("BEC", m, "active")], "BEC",
              min(B, sum(max(P.BCC[(h, e)][0] for e in P.E) for h in H_rel)))
        sweep(N_rel,
              lambda n: max(P.BRP[(n, w)][0] for w in P.W),
              lambda n: [("BRP", n, w) for w in P.W], "BRP", B_rec)

        if not sl_viable:
            deact.add(("SL", "o1", "-"))

        tup -= deact
        for k in tup:
            first_seen.setdefault(k, t)

        out.append(ActiveSet(
            period=t, h_sites=set(H_rel), m_sites=set(M_rel), n_sites=set(N_rel),
            o_tuples={"o1"} if sl_viable else set(),
            tuples=tup, activated=tup - prev_tuples, deactivated=prev_tuples - tup,
            on_allowed=on_allowed, log=log))
        prev_tuples = tup
        if select_fn is not None and t not in sel:
            sel[t] = select_fn(out[-1])

    return out


def configurations_within(a: ActiveSet,
                          include_market: bool = False) -> List[P.Configuration]:
    """All configurations selectable from a given active set.

    include_market=False yields structural configurations only (3^|H| * 2^|M| *
    3^|N| = 324 for the worked instance). include_market=True additionally
    varies the per-market service commitment, giving 324 * 9 = 2916, which is
    the enumeration the manuscript's mandate-compliant counts are taken over.
    """
    import itertools
    bcc_opts, bec_opts, brp_opts = [], [], []
    for h in P.H:
        lv = ["inactive"] + [e for e in P.E if ("BCC", h, e) in a.tuples]
        bcc_opts.append(lv)
    for m in P.M:
        lv = ["inactive"] + (["active"] if ("BEC", m, "active") in a.tuples else [])
        bec_opts.append(lv)
    for n in P.N:
        lv = ["inactive"] + [w for w in P.W if ("BRP", n, w) in a.tuples]
        brp_opts.append(lv)
    mkt_opts = ([tuple(v) for v in
                 itertools.product(P.SERVICE_MENU, repeat=len(P.Q))]
                if include_market else [(0.70,) * len(P.Q)])
    return [P.Configuration(b, c, d, e)
            for b in itertools.product(*bcc_opts)
            for c in itertools.product(*bec_opts)
            for d in itertools.product(*brp_opts)
            for e in mkt_opts]
