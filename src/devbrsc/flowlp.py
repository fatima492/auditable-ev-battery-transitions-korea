"""Embedded flow programme -- Eq. (8) of the manuscript.

Given a fixed structural configuration, this solves the continuous allocation
exactly. The programme is feasible for every configuration, including the empty
one, because unmet mineral demand is coverable by import at IMPC and uncollected
volume is admissible at ULC. That property is what makes a badly chosen
structure expensive rather than infeasible.

Variables (all continuous, >= 0):
    Qkh[k,h,x]   collection flow, demand zone -> collection centre
    Qhm[h,m,x]   collection centre -> evaluation centre
    Qmo[m,o,x]   evaluation centre -> second-life market
    Qmn[m,n,x]   evaluation centre -> recycling plant
    Qon[o,n,x]   second-life market -> recycling plant (gated by rule R5)
    Gnq[n,q]     recovered mineral, recycling plant -> mineral market
    U[k,x]       uncollected volume
    S[q]         mineral shortfall covered by import
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy.optimize import linprog

from . import params as P


@dataclass
class FlowSolution:
    status: str
    feasible: bool
    objective: float                 # LP objective value (processing + transport + penalties)
    flows: Dict[str, float]          # variable name -> value
    collected: float
    uncollected: float
    shortfall: float
    node_throughput: Dict[str, float]
    recovered: Dict[str, float]      # per market q
    second_life: float
    proc_cost: float
    trans_cost: float
    import_cost: float
    uncollected_cost: float


class FlowLP:
    """Builds and solves the period flow programme for one configuration."""

    def __init__(self, cfg: P.Configuration, period: int,
                 forecast: Optional[Dict[str, float]] = None,
                 demand: Optional[Dict[str, float]] = None,
                 theta: Optional[Dict[str, float]] = None,
                 allow_on: bool = True,
                 disabled: Tuple[str, ...] = (),
                 sl_stock: Optional[Dict[str, float]] = None):
        self.cfg = cfg
        self.t = period
        self.fc = forecast or P.FORECAST[period]
        self.dm = demand or P.DEMAND[period]
        self.theta = theta or {}
        self.allow_on = allow_on          # rule R5 second-life -> recycling gate
        self.disabled = set(disabled)
        # Second-life stock carried in from earlier periods, by battery type.
        # Material routed to second life in period t is STORED; it returns to
        # the recycling stream only after the minimum service period (R5), so
        # it must not consume recycling capacity in the period it is stored.
        self.sl_stock = sl_stock or {x: 0.0 for x in P.X}

        self.act_h = [(h, lv) for h, lv in cfg.active_h() if h not in self.disabled]
        self.act_m = [m for m in cfg.active_m() if m not in self.disabled]
        self.act_n = [(n, lv) for n, lv in cfg.active_n() if n not in self.disabled]
        self.act_o = P.O if (self.act_m and allow_on is not None) else []

        self._build()

    # -- helpers ---------------------------------------------------------
    def _s(self, key: str, default: float = 1.0) -> float:
        """Fuzzy scaling factor for parameter family `key` (1.0 if undisturbed)."""
        return self.theta.get(key, default)

    def _add(self, name: str) -> int:
        self.names.append(name)
        return len(self.names) - 1

    # -- model -----------------------------------------------------------
    def _build(self) -> None:
        self.names: List[str] = []
        self.idx: Dict[str, int] = {}

        def V(n):
            self.idx[n] = self._add(n)

        for k in P.K:
            for h, _ in self.act_h:
                for x in P.X:
                    V(f"Qkh|{k}|{h}|{x}")
            for x in P.X:
                V(f"U|{k}|{x}")
        for h, _ in self.act_h:
            for m in self.act_m:
                for x in P.X:
                    V(f"Qhm|{h}|{m}|{x}")
        for m in self.act_m:
            for o in self.act_o:
                for x in P.X:
                    V(f"Qmo|{m}|{o}|{x}")
            for n, _ in self.act_n:
                for x in P.X:
                    V(f"Qmn|{m}|{n}|{x}")
        if self.allow_on:
            for o in self.act_o:
                for n, _ in self.act_n:
                    for x in P.X:
                        V(f"Qon|{o}|{n}|{x}")
        for n, _ in self.act_n:
            for q in P.Q:
                V(f"Gnq|{n}|{q}")
        for q in P.Q:
            V(f"S|{q}")

        nv = len(self.names)
        c = np.zeros(nv)
        A_eq, b_eq, A_ub, b_ub = [], [], [], []

        tech = dict(self.act_n)

        # ---- objective -------------------------------------------------
        for name in self.names:
            j = self.idx[name]
            p = name.split("|")
            if p[0] == "Qkh":
                _, k, h, x = p
                c[j] += (P.OPRC[x] * self._s("OPRC")
                         + P.transport_cost("kh", k, h) * self._s("TC"))
            elif p[0] == "Qhm":
                _, h, m, x = p
                c[j] += P.transport_cost("hm", h, m) * self._s("TC")
            elif p[0] == "Qmo":
                _, m, o, x = p
                c[j] += (P.SLC * self._s("SLC")
                         + P.transport_cost("mo", m, o) * self._s("TC"))
            elif p[0] == "Qmn":
                _, m, n, x = p
                c[j] += (P.ORCY[(x, tech[n])] * self._s("ORCY")
                         + P.transport_cost("mn", m, n) * self._s("TC"))
            elif p[0] == "Qon":
                _, o, n, x = p
                c[j] += (P.ORCY[(x, tech[n])] * self._s("ORCY")
                         + P.transport_cost("mn", "m1", n) * self._s("TC"))
            elif p[0] == "Gnq":
                _, n, q = p
                c[j] += P.transport_cost("nq", n, q) * self._s("TC")
            elif p[0] == "U":
                c[j] += P.ULC
            elif p[0] == "S":
                c[j] += P.IMPC * self._s("IMPC")

        def row():
            return np.zeros(nv)

        # ---- supply balance: collected + uncollected = forecast --------
        for k in P.K:
            for x in P.X:
                r = row()
                for h, _ in self.act_h:
                    r[self.idx[f"Qkh|{k}|{h}|{x}"]] = 1.0
                r[self.idx[f"U|{k}|{x}"]] = 1.0
                A_eq.append(r)
                b_eq.append(self.fc[x] * P.ZONE_SHARE[k] * self._s("DEMAND"))

        # ---- conservation at collection centres ------------------------
        for h, _ in self.act_h:
            for x in P.X:
                r = row()
                for k in P.K:
                    r[self.idx[f"Qkh|{k}|{h}|{x}"]] = 1.0
                for m in self.act_m:
                    r[self.idx[f"Qhm|{h}|{m}|{x}"]] = -1.0
                A_eq.append(r); b_eq.append(0.0)

        # ---- conservation at evaluation centres, with SOH split --------
        # x1 (NMC) splits PHI_SL to second life, remainder to recycling;
        # x2 (LFP) routes entirely to recycling.
        for m in self.act_m:
            for x in P.X:
                r = row()
                for h, _ in self.act_h:
                    r[self.idx[f"Qhm|{h}|{m}|{x}"]] = 1.0
                for o in self.act_o:
                    r[self.idx[f"Qmo|{m}|{o}|{x}"]] = -1.0
                for n, _ in self.act_n:
                    r[self.idx[f"Qmn|{m}|{n}|{x}"]] = -1.0
                A_eq.append(r); b_eq.append(0.0)

            if self.act_o and P.O:
                # second-life share of the eligible type
                r = row()
                for o in self.act_o:
                    r[self.idx[f"Qmo|{m}|{o}|x1"]] = 1.0
                for h, _ in self.act_h:
                    r[self.idx[f"Qhm|{h}|{m}|x1"]] = -P.PHI_SL
                A_eq.append(r); b_eq.append(0.0)
            # LFP never routes to second life
            for o in self.act_o:
                r = row(); r[self.idx[f"Qmo|{m}|{o}|x2"]] = 1.0
                A_eq.append(r); b_eq.append(0.0)

        # ---- second-life market: capacity, and onward routing ----------
        for o in self.act_o:
            cap = P.SL[o][0] * self._s("CAP")
            r = row()
            for m in self.act_m:
                for x in P.X:
                    r[self.idx[f"Qmo|{m}|{o}|{x}"]] = 1.0
            A_ub.append(r); b_ub.append(cap)

            if self.allow_on:
                # Onward routing draws on stock carried in, NOT on this
                # period's second-life intake (rule R5).
                for x in P.X:
                    r = row()
                    for n, _ in self.act_n:
                        r[self.idx[f"Qon|{o}|{n}|{x}"]] = 1.0
                    A_ub.append(r); b_ub.append(self.sl_stock.get(x, 0.0))

        # ---- recovery at recycling plants ------------------------------
        for n, lv in self.act_n:
            r = row()
            for q in P.Q:
                r[self.idx[f"Gnq|{n}|{q}"]] = 1.0
            for m in self.act_m:
                for x in P.X:
                    r[self.idx[f"Qmn|{m}|{n}|{x}"]] = -P.LAMBDA[(x, lv)] * self._s("LAMBDA")
            if self.allow_on:
                for o in self.act_o:
                    for x in P.X:
                        r[self.idx[f"Qon|{o}|{n}|{x}"]] = -P.LAMBDA[(x, lv)] * self._s("LAMBDA")
            A_ub.append(r); b_ub.append(0.0)

        # ---- capacity limits -------------------------------------------
        for h, lv in self.act_h:
            r = row()
            for k in P.K:
                for x in P.X:
                    r[self.idx[f"Qkh|{k}|{h}|{x}"]] = 1.0
            A_ub.append(r); b_ub.append(P.BCC[(h, lv)][0] * self._s("CAP"))
        for m in self.act_m:
            r = row()
            for h, _ in self.act_h:
                for x in P.X:
                    r[self.idx[f"Qhm|{h}|{m}|{x}"]] = 1.0
            A_ub.append(r); b_ub.append(P.BEC[m][0] * self._s("CAP"))
        for n, lv in self.act_n:
            r = row()
            for m in self.act_m:
                for x in P.X:
                    r[self.idx[f"Qmn|{m}|{n}|{x}"]] = 1.0
            if self.allow_on:
                for o in self.act_o:
                    for x in P.X:
                        r[self.idx[f"Qon|{o}|{n}|{x}"]] = 1.0
            A_ub.append(r); b_ub.append(P.BRP[(n, lv)][0] * self._s("CAP"))

        # ---- mineral demand: delivery + import >= demand ---------------
        for q in P.Q:
            r = row()
            for n, _ in self.act_n:
                r[self.idx[f"Gnq|{n}|{q}"]] = -1.0
            r[self.idx[f"S|{q}"]] = -1.0
            A_ub.append(r); b_ub.append(-self.dm[q] * self._s("DEMAND"))

        self.c = c
        self.A_eq = np.array(A_eq) if A_eq else None
        self.b_eq = np.array(b_eq) if b_eq else None
        self.A_ub = np.array(A_ub) if A_ub else None
        self.b_ub = np.array(b_ub) if b_ub else None
        self.nv = nv

    # -- solve -----------------------------------------------------------
    def solve(self) -> FlowSolution:
        res = linprog(self.c, A_ub=self.A_ub, b_ub=self.b_ub,
                      A_eq=self.A_eq, b_eq=self.b_eq,
                      bounds=[(0, None)] * self.nv, method="highs")
        if not res.success:
            return FlowSolution("infeasible", False, float("inf"), {}, 0, 0, 0,
                                {}, {}, 0, 0, 0, 0, 0)

        v = {n: float(res.x[self.idx[n]]) for n in self.names}
        g = lambda pre: sum(val for n, val in v.items() if n.startswith(pre + "|"))

        thr: Dict[str, float] = {}
        for h, _ in self.act_h:
            thr[h] = sum(val for n, val in v.items()
                         if n.startswith("Qkh|") and n.split("|")[2] == h)
        for m in self.act_m:
            thr[m] = sum(val for n, val in v.items()
                         if n.startswith("Qhm|") and n.split("|")[2] == m)
        for n_, _ in self.act_n:
            thr[n_] = sum(val for n, val in v.items()
                          if n.startswith(("Qmn|", "Qon|")) and n.split("|")[2] == n_)

        proc = trans = 0.0
        tech = dict(self.act_n)
        for n, val in v.items():
            p = n.split("|")
            if p[0] == "Qkh":
                proc += P.OPRC[p[3]] * val
                trans += P.transport_cost("kh", p[1], p[2]) * val
            elif p[0] == "Qhm":
                trans += P.transport_cost("hm", p[1], p[2]) * val
            elif p[0] == "Qmo":
                proc += P.SLC * val
                trans += P.transport_cost("mo", p[1], p[2]) * val
            elif p[0] == "Qmn":
                proc += P.ORCY[(p[3], tech[p[2]])] * val
                trans += P.transport_cost("mn", p[1], p[2]) * val
            elif p[0] == "Qon":
                proc += P.ORCY[(p[3], tech[p[2]])] * val
                trans += P.transport_cost("mn", "m1", p[2]) * val
            elif p[0] == "Gnq":
                trans += P.transport_cost("nq", p[1], p[2]) * val

        return FlowSolution(
            status="optimal", feasible=True, objective=float(res.fun), flows=v,
            collected=g("Qkh"), uncollected=g("U"), shortfall=g("S"),
            node_throughput=thr,
            recovered={q: sum(val for n, val in v.items()
                              if n.startswith("Gnq|") and n.split("|")[2] == q)
                       for q in P.Q},
            second_life=g("Qmo"),
            proc_cost=proc, trans_cost=trans,
            import_cost=P.IMPC * g("S"), uncollected_cost=P.ULC * g("U"),
        )
