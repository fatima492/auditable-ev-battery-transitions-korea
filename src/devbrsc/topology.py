"""
devb_topology.py
================
Topology loader and flow reconciliation for the South Korean DEVB-RSC instance,
built from the archive `Data_for_paper_EVB_paper.zip`.

Produces the objects a DH-MARL implementation needs:

    Topology     node sets K, H, M, O, N, Q(=G), and the arc set
    FlowSet      a reconciled period flow table (from, to, tonnes)
    Demand       DRM^recov_{y,q,t}: per-manufacturer, per-mineral demand
    Forecast     Bhat_t and Bhat^{x1}_t derived from vehicle registrations

WHAT THIS MODULE DOES NOT PROVIDE
---------------------------------
Fixed costs, GHG coefficients, job coefficients, OPRC, ORCY, SLC, ERCY, IMPC,
ULC, transport rates, criticality thresholds and penalties, and BPV/WPV bounds
are NOT in the archive. They are inputs to the source MILP, not outputs, and
must be transcribed from Habib et al. (2026), Energy Conversion and Management
364, 121651. Every such field is exposed here as `None` so that a downstream
model fails loudly rather than silently using a placeholder.

Author: generated for M. Saeed, DH-MARL manuscript, Stage 4 preparation.
"""

from __future__ import annotations

import json
import re
import warnings
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

# --------------------------------------------------------------------------
# 1. Node registry
# --------------------------------------------------------------------------

TIER_NAMES = {
    "k": "demand zone",
    "h": "collection centre (BCC)",
    "m": "evaluation centre (BEC)",
    "o": "second-life market",
    "n": "recycling plant (BRP)",
    "g": "EVB manufacturer / mineral market",
}

MINERALS = ["Ni", "Co", "Mn", "Cu", "Li"]

# Canonical site universe, read from the legend block (cols B:C) of the
# "Sankey Decision Tables" sheet. Codes are lower-cased throughout; the source
# file mixes "K10"/"k10" and relabels some sites between sheets (see
# LOCATION_ALIASES below).
SITE_UNIVERSE: Dict[str, str] = {
    # demand zones
    "k1": "Incheon-Seoul", "k2": "Gyeonggi", "k3": "Gangwon", "k4": "Chungnam",
    "k5": "Chungbuk", "k6": "Gyeongsangbuk", "k7": "Gyeongsangnam",
    "k8": "Jeollanam", "k9": "Jeollabuk", "k10": "Busan-Ulsan",
    # collection centres
    "h1": "Suwon", "h2": "Sejong", "h3": "Daegu",
    "h4": "Jeonju", "h5": "Gwangju", "h6": "Changwon",
    # evaluation centres
    "m1": "Incheon-Seoul", "m2": "Sejong", "m3": "Chuncheon",
    "m4": "Changwon", "m5": "Daegu",
    # second-life markets
    "o1": "Seoul", "o2": "Busan", "o3": "Daejeon", "o4": "Daegu",
    # recycling plants
    "n1": "Chuncheon (Gangwon)", "n2": "Daejeon", "n3": "Changwon", "n4": "Daegu",
    # manufacturers / mineral markets
    "g1": "EVB manufacturer_A", "g2": "EVB manufacturer_B", "g3": "EVB manufacturer_C",
}

# The MO_Answers sheet relabels three sites relative to the Decision Tables
# sheet. The CODE is authoritative; the location string is not. Recorded here
# so the discrepancy is documented rather than silently normalised away.
LOCATION_ALIASES: Dict[str, List[str]] = {
    "m5": ["Daegu", "Gyeongsangbuk"],
    "o4": ["Daegu", "Gyeongsangbuk"],
    "n4": ["Daegu", "Gyeongsangbuk"],
    "o1": ["Seoul", "Incheon-Seoul"],
    "h1": ["Suwon", "Gyeonggi"],
}

MANUFACTURER_CODE = {"A": "g1", "B": "g2", "C": "g3"}


def parse_node(label: str) -> Tuple[str, Optional[str], Optional[str]]:
    """Parse a raw node label into (code, tier, mineral).

    'Daegu (h3)'                  -> ('h3', 'h', None)
    'EVB manufacturer_A (Ni)'     -> ('g1', 'g', 'Ni')
    'EVB manufacturer_C (g3)'     -> ('g3', 'g', None)
    'EVB manufacturer_B'          -> ('g2', 'g', None)
    """
    label = str(label).strip()

    m_min = re.search(r"manufacturer_([ABC])\s*\((%s)\)" % "|".join(MINERALS), label)
    if m_min:
        return MANUFACTURER_CODE[m_min.group(1)], "g", m_min.group(2)

    m_mfr = re.search(r"manufacturer_([ABC])", label)
    if m_mfr:
        return MANUFACTURER_CODE[m_mfr.group(1)], "g", None

    m_code = re.search(r"\(\s*([A-Za-z]+\d+)\s*\)", label)
    if m_code:
        code = m_code.group(1).lower()
        return code, code[0], None

    raise ValueError(f"unparseable node label: {label!r}")


# --------------------------------------------------------------------------
# 2. Flow tables
# --------------------------------------------------------------------------

@dataclass
class Repair:
    """A single documented edit applied to the raw flow data."""
    sheet: str
    period: str
    action: str
    detail: str
    tonnes: float


@dataclass
class FlowSet:
    """A period's material flows, with provenance and repair log."""
    period: str
    source_sheet: str
    arcs: pd.DataFrame           # columns: src, dst, src_tier, dst_tier, mineral, tonnes
    repairs: List[Repair] = field(default_factory=list)
    canonical: bool = True
    notes: List[str] = field(default_factory=list)

    @property
    def total_tonnes(self) -> float:
        return float(self.arcs.tonnes.sum())

    def balance(self) -> pd.DataFrame:
        """Per-node inflow/outflow/delta."""
        inflow = self.arcs.groupby("dst").tonnes.sum()
        outflow = self.arcs.groupby("src").tonnes.sum()
        nodes = sorted(set(inflow.index) | set(outflow.index))
        rows = []
        for n in nodes:
            i, o = float(inflow.get(n, 0.0)), float(outflow.get(n, 0.0))
            rows.append({"node": n, "tier": n[0], "inflow": i,
                         "outflow": o, "delta": o - i})
        return pd.DataFrame(rows)

    def stage_flows(self) -> pd.DataFrame:
        return (self.arcs.groupby(["src_tier", "dst_tier"])
                .agg(tonnes=("tonnes", "sum"), arcs=("tonnes", "size"))
                .reset_index().sort_values("tonnes", ascending=False))


def _read_triplets(df: pd.DataFrame, c_src: int, c_dst: int, c_qty: int) -> pd.DataFrame:
    s = df[[c_src, c_dst, c_qty]].dropna()
    s.columns = ["src_raw", "dst_raw", "tonnes"]
    s = s[pd.to_numeric(s.tonnes, errors="coerce").notna()].copy()
    s["tonnes"] = s.tonnes.astype(float)
    return s.reset_index(drop=True)


def _annotate(raw: pd.DataFrame) -> pd.DataFrame:
    recs = []
    for _, r in raw.iterrows():
        s_code, s_tier, _ = parse_node(r.src_raw)
        d_code, d_tier, mineral = parse_node(r.dst_raw)
        recs.append({"src": s_code, "dst": d_code, "src_tier": s_tier,
                     "dst_tier": d_tier, "mineral": mineral,
                     "tonnes": r.tonnes,
                     "src_raw": r.src_raw, "dst_raw": r.dst_raw})
    return pd.DataFrame(recs)


# ---- repairs --------------------------------------------------------------

def _repair_duplicate_h2_m2(fs: FlowSet) -> FlowSet:
    """T2 defect: Sejong (h2) ships 9,000 t against 7,500 t received, while
    Sejong (m2) receives 4,500 t and ships 3,000 t. The h2 -> m2 arc appears
    three times at 1,500 t. Dropping ONE occurrence balances BOTH nodes
    simultaneously (h2: 7,500/7,500; m2: 3,000/3,000), which is why a duplicated
    row is the parsimonious explanation. Documented, reversible, and applied
    only when the signature matches exactly.
    """
    a = fs.arcs
    mask = (a.src == "h2") & (a.dst == "m2") & (np.isclose(a.tonnes, 1500.0))
    if mask.sum() < 3:
        return fs

    bal = fs.balance().set_index("node")
    h2_gap = bal.loc["h2", "delta"] if "h2" in bal.index else 0.0
    m2_gap = bal.loc["m2", "delta"] if "m2" in bal.index else 0.0
    if not (np.isclose(h2_gap, 1500.0, atol=5) and np.isclose(m2_gap, -1500.0, atol=5)):
        return fs

    drop_idx = a[mask].index[-1]
    fs.arcs = a.drop(index=drop_idx).reset_index(drop=True)
    fs.repairs.append(Repair(
        sheet=fs.source_sheet, period=fs.period,
        action="drop_duplicate_arc",
        detail="h2 -> m2 appeared 3x at 1,500 t; one occurrence removed. "
               "Balances h2 (9,000->7,500 out) and m2 (4,500->3,000 in) at once.",
        tonnes=1500.0))
    return fs


def load_flows(xlsx: Path) -> Dict[str, FlowSet]:
    """Load all three flow tables in the workbook, repair, and label."""
    dt = pd.read_excel(xlsx, sheet_name="Sankey Decision Tables", header=None)
    mo = pd.read_excel(xlsx, sheet_name="MO_Answers", header=None)

    out: Dict[str, FlowSet] = {}

    t1 = FlowSet("T1", "Sankey Decision Tables",
                 _annotate(_read_triplets(dt, 3, 4, 5)))
    t1.notes.append("Upstream half of the horizon: k->h->m, m->o, m->n, n->minerals. "
                    "No o->n arcs; the o tier is a sink in T1 by construction.")
    out["T1"] = t1

    t2 = FlowSet("T2", "Sankey Decision Tables",
                 _annotate(_read_triplets(dt, 7, 8, 9)))
    t2 = _repair_duplicate_h2_m2(t2)
    t2.notes.append("o->n arcs discharge the second-life stock accumulated in T1, "
                    "implementing the minimum-service-period gate (rule R5).")
    out["T2"] = t2

    alt = FlowSet("T2", "MO_Answers", _annotate(_read_triplets(mo, 31, 32, 33)),
                  canonical=False)
    alt.notes.append("NON-CANONICAL. Disagrees with the Decision Tables T2 on nearly "
                     "every arc, relabels m5/o4/n4 from Daegu to Gyeongsangbuk, and "
                     "contains no T1 companion table, so its o1 outflow (40,000 t "
                     "against 1,402 t received) cannot be sourced from carried stock. "
                     "Retained for comparison only; not repairable from the archive.")
    out["T2_alt"] = alt

    return out


# --------------------------------------------------------------------------
# 3. Second-life carry-over check (validates rule R5 against the data)
# --------------------------------------------------------------------------

def second_life_carryover(t1: FlowSet, t2: FlowSet) -> pd.DataFrame:
    """For each second-life node, compare stock accumulated in T1 against
    the volume discharged to recycling in T2."""
    rows = []
    o_nodes = sorted({n for n in set(t1.arcs.dst) | set(t2.arcs.src)
                      if n.startswith("o")})
    for o in o_nodes:
        t1_in = float(t1.arcs.loc[t1.arcs.dst == o, "tonnes"].sum())
        t1_out = float(t1.arcs.loc[t1.arcs.src == o, "tonnes"].sum())
        t2_in = float(t2.arcs.loc[t2.arcs.dst == o, "tonnes"].sum())
        t2_out = float(t2.arcs.loc[t2.arcs.src == o, "tonnes"].sum())
        stock = t1_in - t1_out
        rows.append({"node": o, "site": SITE_UNIVERSE.get(o, "?"),
                     "T1_in": t1_in, "T1_out": t1_out, "T1_stock": stock,
                     "T2_in": t2_in, "T2_out": t2_out,
                     "closing_stock": stock + t2_in - t2_out,
                     "T2_out_minus_T1_stock": t2_out - stock})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# 4. Mineral demand  DRM^recov_{y,q,t}
# --------------------------------------------------------------------------

def mineral_demand(flows: Dict[str, FlowSet]) -> pd.DataFrame:
    """Per-manufacturer, per-mineral delivered tonnage. These are the only
    genuinely calibrated demand figures recoverable from the archive."""
    rows = []
    for key in ("T1", "T2"):
        fs = flows[key]
        m = fs.arcs[fs.arcs.mineral.notna()]
        for (q, y), grp in m.groupby(["dst", "mineral"]):
            rows.append({"period": fs.period, "q": q,
                         "manufacturer": SITE_UNIVERSE[q].replace("EVB manufacturer_", ""),
                         "mineral": y, "tonnes": float(grp.tonnes.sum())})
    df = pd.DataFrame(rows)
    return df.sort_values(["period", "q", "mineral"]).reset_index(drop=True)


def recovery_ratio(flows: Dict[str, FlowSet]) -> pd.DataFrame:
    """Aggregate mineral yield at the recycling tier. Cannot be split by
    technology w: the archive does not record which plant ran pyro vs hydro."""
    rows = []
    for key in ("T1", "T2"):
        fs = flows[key]
        into_n = fs.arcs.loc[fs.arcs.dst_tier == "n", "tonnes"].sum()
        out_min = fs.arcs.loc[fs.arcs.mineral.notna(), "tonnes"].sum()
        m = fs.arcs[fs.arcs.mineral.notna()]
        split = m.groupby("mineral").tonnes.sum()
        ncm = split.reindex(["Ni", "Co", "Mn"]).fillna(0.0)
        rows.append({
            "period": fs.period,
            "into_recycling_t": float(into_n),
            "minerals_out_t": float(out_min),
            "aggregate_yield": float(out_min / into_n) if into_n else np.nan,
            **{f"{k}_t": float(split.get(k, 0.0)) for k in MINERALS},
            "Ni_share_of_NCM": float(ncm["Ni"] / ncm.sum()) if ncm.sum() else np.nan,
            "Co_share_of_NCM": float(ncm["Co"] / ncm.sum()) if ncm.sum() else np.nan,
            "Mn_share_of_NCM": float(ncm["Mn"] / ncm.sum()) if ncm.sum() else np.nan,
        })
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# 5. Topology
# --------------------------------------------------------------------------

@dataclass
class Topology:
    K: List[str]
    H: List[str]
    M: List[str]
    O: List[str]
    N: List[str]
    Q: List[str]
    minerals: List[str]
    arcs_observed: List[Tuple[str, str]]

    def dims(self) -> Dict[str, int]:
        return {"K": len(self.K), "H": len(self.H), "M": len(self.M),
                "O": len(self.O), "N": len(self.N), "Q": len(self.Q),
                "Y": len(self.minerals)}

    def configuration_space(self, bcc_levels: int = 3, bec_levels: int = 2,
                            brp_levels: int = 3, mkt_levels: int = 3) -> int:
        """|A_max| under the action encoding of Section 4.4:
        {inactive,e1,e2} per h, {inactive,active} per m,
        {inactive,pyro,hydro} per n, and a service level per market."""
        return (bcc_levels ** len(self.H) * bec_levels ** len(self.M)
                * brp_levels ** len(self.N) * mkt_levels ** len(self.Q))

    def lp_variable_count(self, X: int = 2) -> int:
        """Flow-LP variable count under the arc topology of Eq. (8):
        k->h, h->m, m->o, m->n, o->n by battery type; n->q by mineral;
        plus uncollected volume U_kx and shortfall SRM_yq."""
        Y = len(self.minerals)
        return (len(self.K) * len(self.H) * X + len(self.H) * len(self.M) * X
                + len(self.M) * len(self.O) * X + len(self.M) * len(self.N) * X
                + len(self.O) * len(self.N) * X + len(self.N) * len(self.Q) * Y
                + len(self.K) * X + len(self.Q) * Y)


def build_topology(flows: Dict[str, FlowSet]) -> Topology:
    tiers = {t: [] for t in "khmong"}
    for code in SITE_UNIVERSE:
        tiers[code[0]].append(code)
    key = lambda c: (c[0], int(c[1:]))
    observed = set()
    for k in ("T1", "T2"):
        for _, r in flows[k].arcs.iterrows():
            observed.add((r.src, r.dst))
    return Topology(
        K=sorted(tiers["k"], key=key), H=sorted(tiers["h"], key=key),
        M=sorted(tiers["m"], key=key), O=sorted(tiers["o"], key=key),
        N=sorted(tiers["n"], key=key), Q=sorted(tiers["g"], key=key),
        minerals=list(MINERALS), arcs_observed=sorted(observed))


# --------------------------------------------------------------------------
# 6. Demand-zone coverage against the registration series
# --------------------------------------------------------------------------

KO2EN = {"서울": "Seoul", "부산": "Busan", "대구": "Daegu", "인천": "Incheon",
         "광주": "Gwangju", "대전": "Daejeon", "울산": "Ulsan", "세종": "Sejong",
         "경기": "Gyeonggi", "강원": "Gangwon", "충북": "Chungbuk", "충남": "Chungnam",
         "전북": "Jeollabuk", "전남": "Jeollanam", "경북": "Gyeongsangbuk",
         "경남": "Gyeongsangnam", "제주": "Jeju"}

# Which administrative regions each demand zone aggregates.
ZONE_TO_REGIONS: Dict[str, List[str]] = {
    "k1": ["Seoul", "Incheon"], "k2": ["Gyeonggi"], "k3": ["Gangwon"],
    "k4": ["Chungnam"], "k5": ["Chungbuk"], "k6": ["Gyeongsangbuk"],
    "k7": ["Gyeongsangnam"], "k8": ["Jeollanam"], "k9": ["Jeollabuk"],
    "k10": ["Busan", "Ulsan"],
}


def load_registrations(xls: Path) -> pd.DataFrame:
    raw = pd.read_excel(xls, engine="xlrd", header=None)
    df = raw.iloc[4:].copy()
    df.columns = raw.iloc[3]
    first = df.columns[0]
    df = df[df[first].astype(str).str.match(r"\d{4}-\d{2}")].copy()
    df["date"] = pd.to_datetime(df[first], format="%Y-%m")
    df = df.rename(columns=KO2EN)
    cols = list(KO2EN.values()) + ["National Total"]
    for c in cols:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df[["date"] + cols].sort_values("date").reset_index(drop=True)


def zone_coverage(reg: pd.DataFrame) -> pd.DataFrame:
    last = reg.iloc[-1]
    total = float(last["National Total"])
    mapped = {r for rs in ZONE_TO_REGIONS.values() for r in rs}
    rows = []
    for z, regs in ZONE_TO_REGIONS.items():
        v = float(sum(last[r] for r in regs))
        rows.append({"zone": z, "site": SITE_UNIVERSE[z], "regions": "+".join(regs),
                     "stock": v, "share_pct": 100 * v / total, "mapped": True})
    for r in KO2EN.values():
        if r not in mapped:
            v = float(last[r])
            rows.append({"zone": "-", "site": r, "regions": r,
                         "stock": v, "share_pct": 100 * v / total, "mapped": False})
    return pd.DataFrame(rows).sort_values(["mapped", "share_pct"],
                                          ascending=[False, False]).reset_index(drop=True)


# --------------------------------------------------------------------------
# 7. EOL forecast
# --------------------------------------------------------------------------

@dataclass
class EOLAssumptions:
    """Every number here is an ASSUMPTION, not archive data. Stated explicitly
    so it can be varied in sensitivity analysis and defended in the paper."""
    weibull_shape: float = 3.0        # k
    weibull_scale_years: float = 11.0 # lambda, first-life to EOL
    pack_mass_t_nmc: float = 0.45
    pack_mass_t_lfp: float = 0.40
    share_nmc: float = 0.70           # x1 fraction; x2 = LFP
    note: str = ("Registration series is a STOCK of live vehicles. Net monthly "
                 "additions are used as a proxy for new registrations; they "
                 "understate gross inflow by the deregistration rate, which the "
                 "archive does not report.")


def eol_forecast(reg: pd.DataFrame, asm: EOLAssumptions = EOLAssumptions(),
                 horizon_years: int = 12) -> pd.DataFrame:
    """Convolve inferred vehicle inflow with a Weibull retirement hazard to get
    an annual EOL battery flow in tonnes, split into NMC (x1) and LFP (x2)."""
    reg = reg.copy()
    reg["net"] = reg["National Total"].diff()
    annual_in = reg.groupby(reg.date.dt.year)["net"].sum().dropna()
    annual_in = annual_in[annual_in.index >= 2014]

    k, lam = asm.weibull_shape, asm.weibull_scale_years
    surv = lambda a: float(np.exp(-((max(a, 0.0) / lam) ** k)))
    # P(retire in year a of life) = S(a-1) - S(a)
    pdf = {a: surv(a - 1) - surv(a) for a in range(1, horizon_years + 41)}

    last_year = int(reg.date.dt.year.max())
    end = last_year + horizon_years
    retire = {y: 0.0 for y in range(2014, end + 1)}
    for cohort, n in annual_in.items():
        for a, p in pdf.items():
            y = int(cohort) + a
            if y in retire:
                retire[y] += float(n) * p

    pm = asm.share_nmc * asm.pack_mass_t_nmc + (1 - asm.share_nmc) * asm.pack_mass_t_lfp
    rows = []
    for y, veh in retire.items():
        tot = veh * pm
        rows.append({"year": y, "eol_vehicles": veh,
                     "eol_tonnes_total": tot,
                     "eol_tonnes_x1_nmc": tot * asm.share_nmc,
                     "eol_tonnes_x2_lfp": tot * (1 - asm.share_nmc),
                     "observed_inflow": bool(y <= last_year)})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# 8. Parameters the archive does not contain
# --------------------------------------------------------------------------

MISSING_PARAMETERS: Dict[str, str] = {
    "Cap(h,e), Cap(m), Cap(n,w)": "facility throughput capacity by level",
    "C_fac": "fixed activation cost per facility-capacity tuple",
    "E_fac": "facility GHG per tuple",
    "SI_jobs": "job coefficient per tuple",
    "OPRC_x": "purchase cost per battery type",
    "ORCY_{x,w}": "recycling cost by type and technology",
    "SLC": "second-life processing cost",
    "ESL": "second-life emission factor",
    "lambda_{x,y,w}": "mineral recovery rate by type, mineral, technology",
    "ERCY_{x,w}": "process GHG by type and technology",
    "IMPC_y": "import cost for mineral shortfall",
    "ULC": "uncollected-volume penalty",
    "CRV, DEVC": "contract credit and deviation penalty",
    "TC_{..}": "transport cost per tier pair",
    "Upsilon_{h,m,n}": "node-criticality thresholds",
    "vartheta, partial": "criticality and complexity penalties",
    "phi_SL": "SOH-based second-life routing fraction",
    "BPV_j, WPV_j": "objective normalisation bounds",
    "L_w": "technology licensing calendar",
}


def missing_parameter_table() -> pd.DataFrame:
    return pd.DataFrame(
        [{"symbol": k, "meaning": v,
          "source": "Habib et al. (2026), ECM 364:121651 — NOT in this archive"}
         for k, v in MISSING_PARAMETERS.items()])


# --------------------------------------------------------------------------
# 9. Instance assembly
# --------------------------------------------------------------------------

@dataclass
class Instance:
    topology: Topology
    flows: Dict[str, FlowSet]
    demand: pd.DataFrame
    forecast: pd.DataFrame
    coverage: pd.DataFrame
    carryover: pd.DataFrame
    recovery: pd.DataFrame

    def summary(self) -> Dict:
        d = self.topology.dims()
        return {
            "dimensions": d,
            "configuration_space": self.topology.configuration_space(),
            "lp_variables": self.topology.lp_variable_count(),
            "observed_arcs": len(self.topology.arcs_observed),
            "periods_in_archive": ["T1", "T2"],
            "canonical_T2_sheet": "Sankey Decision Tables",
            "repairs_applied": [asdict(r) for fs in self.flows.values()
                                for r in fs.repairs],
            "unmapped_registration_share_pct": float(
                self.coverage.loc[~self.coverage.mapped, "share_pct"].sum()),
            "missing_parameter_count": len(MISSING_PARAMETERS),
        }


def load_instance(data_dir: str | Path) -> Instance:
    d = Path(data_dir)
    xlsx = d / "Sankey diagrams.xlsx"
    xls = d / "2014-2025 Electric vehicles registration in Korea.xls"

    flows = load_flows(xlsx)
    topo = build_topology(flows)
    reg = load_registrations(xls)

    return Instance(
        topology=topo,
        flows=flows,
        demand=mineral_demand(flows),
        forecast=eol_forecast(reg),
        coverage=zone_coverage(reg),
        carryover=second_life_carryover(flows["T1"], flows["T2"]),
        recovery=recovery_ratio(flows),
    )


if __name__ == "__main__":
    inst = load_instance("Data for paper")
    print(json.dumps(inst.summary(), indent=2))
