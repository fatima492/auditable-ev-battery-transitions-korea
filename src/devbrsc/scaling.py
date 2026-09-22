"""Structured flow-LP scaling harness.

This module builds a flow programme with exactly the constraint topology of
Eq. (8) at arbitrary dimensions and times it, so every row of the manuscript's
timing table comes from a run rather than from a description.

The programmes are STRUCTURED, not random: the same variable families, the same
conservation, capacity, recovery and mandate rows, and the same sparsity
pattern. Only the dimensions change.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix


@dataclass
class Scale:
    label: str
    K: int
    H: int
    M: int
    O: int
    N: int
    Q: int
    X: int
    Y: int


def build(s: Scale, seed: int = 20260827):
    """Assemble the LP. Returns (c, A_ub, b_ub, A_eq, b_eq, n_var, n_con)."""
    rng = np.random.default_rng(seed)
    idx: Dict[Tuple, int] = {}

    def add(name):
        idx[name] = len(idx)

    for k in range(s.K):
        for h in range(s.H):
            for x in range(s.X):
                add(("kh", k, h, x))
    for h in range(s.H):
        for m in range(s.M):
            for x in range(s.X):
                add(("hm", h, m, x))
    for m in range(s.M):
        for o in range(s.O):
            for x in range(s.X):
                add(("mo", m, o, x))
    for m in range(s.M):
        for n in range(s.N):
            for x in range(s.X):
                add(("mn", m, n, x))
    for o in range(s.O):
        for n in range(s.N):
            for x in range(s.X):
                add(("on", o, n, x))
    for n in range(s.N):
        for q in range(s.Q):
            for y in range(s.Y):
                add(("nq", n, q, y))
    for k in range(s.K):
        for x in range(s.X):
            add(("U", k, x))
    for q in range(s.Q):
        for y in range(s.Y):
            add(("SRM", q, y))

    nv = len(idx)
    c = np.zeros(nv)
    for key, j in idx.items():
        fam = key[0]
        c[j] = {"kh": 5_000.0, "hm": 4.0, "mo": 1_000.0, "mn": 2_000.0,
                "on": 2_000.0, "nq": 4.0, "U": 12_000.0,
                "SRM": 15_000.0}[fam]

    eq_r, eq_c, eq_v, b_eq = [], [], [], []
    ub_r, ub_c, ub_v, b_ub = [], [], [], []
    row_eq = row_ub = 0
    lam = 0.12

    # (1) supply balance: sum_h Qkh + U = B_hat, per (k, x)
    for k in range(s.K):
        for x in range(s.X):
            for h in range(s.H):
                eq_r.append(row_eq); eq_c.append(idx[("kh", k, h, x)]); eq_v.append(1.0)
            eq_r.append(row_eq); eq_c.append(idx[("U", k, x)]); eq_v.append(1.0)
            b_eq.append(100.0 + 10.0 * ((k + x) % 5))
            row_eq += 1

    # (2) collection-tier conservation, per (h, x)
    for h in range(s.H):
        for x in range(s.X):
            for k in range(s.K):
                eq_r.append(row_eq); eq_c.append(idx[("kh", k, h, x)]); eq_v.append(1.0)
            for m in range(s.M):
                eq_r.append(row_eq); eq_c.append(idx[("hm", h, m, x)]); eq_v.append(-1.0)
            b_eq.append(0.0)
            row_eq += 1

    # (3) evaluation-tier conservation, per (m, x)
    for m in range(s.M):
        for x in range(s.X):
            for h in range(s.H):
                eq_r.append(row_eq); eq_c.append(idx[("hm", h, m, x)]); eq_v.append(1.0)
            for o in range(s.O):
                eq_r.append(row_eq); eq_c.append(idx[("mo", m, o, x)]); eq_v.append(-1.0)
            for n in range(s.N):
                eq_r.append(row_eq); eq_c.append(idx[("mn", m, n, x)]); eq_v.append(-1.0)
            b_eq.append(0.0)
            row_eq += 1

    # (4) second-life discharge bound, per (o, x)
    for o in range(s.O):
        for x in range(s.X):
            for n in range(s.N):
                ub_r.append(row_ub); ub_c.append(idx[("on", o, n, x)]); ub_v.append(1.0)
            for m in range(s.M):
                ub_r.append(row_ub); ub_c.append(idx[("mo", m, o, x)]); ub_v.append(-1.0)
            b_ub.append(0.0)
            row_ub += 1

    # (5) recovery / mineral demand, per (q, y)
    for q in range(s.Q):
        for y in range(s.Y):
            for n in range(s.N):
                ub_r.append(row_ub); ub_c.append(idx[("nq", n, q, y)]); ub_v.append(-1.0)
            ub_r.append(row_ub); ub_c.append(idx[("SRM", q, y)]); ub_v.append(-1.0)
            b_ub.append(-(8.0 + (q + y) % 4))
            row_ub += 1

    # (6) recovery consistency at each recycling plant, per (n, y)
    for n in range(s.N):
        for y in range(s.Y):
            for q in range(s.Q):
                ub_r.append(row_ub); ub_c.append(idx[("nq", n, q, y)]); ub_v.append(1.0)
            for m in range(s.M):
                for x in range(s.X):
                    ub_r.append(row_ub); ub_c.append(idx[("mn", m, n, x)]); ub_v.append(-lam)
            for o in range(s.O):
                for x in range(s.X):
                    ub_r.append(row_ub); ub_c.append(idx[("on", o, n, x)]); ub_v.append(-lam)
            b_ub.append(0.0)
            row_ub += 1

    # (7) capacity at each collection, evaluation and recycling site
    for h in range(s.H):
        for m in range(s.M):
            for x in range(s.X):
                ub_r.append(row_ub); ub_c.append(idx[("hm", h, m, x)]); ub_v.append(1.0)
        b_ub.append(400.0 * s.K / max(s.H, 1))
        row_ub += 1
    for m in range(s.M):
        for h in range(s.H):
            for x in range(s.X):
                ub_r.append(row_ub); ub_c.append(idx[("hm", h, m, x)]); ub_v.append(1.0)
        b_ub.append(400.0 * s.K / max(s.M, 1))
        row_ub += 1
    for n in range(s.N):
        for m in range(s.M):
            for x in range(s.X):
                ub_r.append(row_ub); ub_c.append(idx[("mn", m, n, x)]); ub_v.append(1.0)
        b_ub.append(400.0 * s.K / max(s.N, 1))
        row_ub += 1

    A_eq = coo_matrix((eq_v, (eq_r, eq_c)), shape=(row_eq, nv)).tocsr()
    A_ub = coo_matrix((ub_v, (ub_r, ub_c)), shape=(row_ub, nv)).tocsr()
    return c, A_ub, np.array(b_ub), A_eq, np.array(b_eq), nv, row_eq + row_ub


SCALES: List[Scale] = [
    Scale("Instance of Sec. 6", 2, 2, 2, 1, 2, 2, 2, 1),
    Scale("Mid-scale projection", 10, 6, 3, 2, 3, 4, 3, 3),
    Scale("Regional projection", 20, 12, 6, 3, 5, 8, 3, 4),
    Scale("Large projection", 40, 24, 12, 5, 10, 16, 4, 5),
]


def time_scales(reps: int = 15) -> List[dict]:
    out = []
    for s in SCALES:
        c, A_ub, b_ub, A_eq, b_eq, nv, nc = build(s)
        ts = []
        status = 0
        for _ in range(reps):
            t0 = time.perf_counter()
            r = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                        bounds=(0, None), method="highs")
            ts.append((time.perf_counter() - t0) * 1000.0)
            status = r.status
        out.append({"instance": s.label,
                    "dims_khmo": f"{s.K}, {s.H}, {s.M}, {s.O}",
                    "dims_nqxy": f"{s.N}, {s.Q}, {s.X}, {s.Y}",
                    "variables": nv, "constraints": nc,
                    "median_ms": float(np.median(ts)),
                    "status": int(status)})
    return out
