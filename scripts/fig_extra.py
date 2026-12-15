"""fig_extra.py -- the conceptual research framework and two results plots.

Kept in its own module so that make_figures.py stays readable. Each function
takes the `save` helper from make_figures so styling and output paths stay in
one place.

    framework(save)   Figure 2  -- problem, gap, method, evidence
    supply(save)      Figure 8  -- EOL supply and the availability it drives
    robustness(save)  Figure 11 -- uncertainty and disruption outcomes
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

import icons

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
REPORTED = ROOT / "data" / "reported"

GREY = "#4a4a4a"
C_REF, C_GREEDY, C_ORACLE = "#2f6fb5", "#d98032", "#6b6b6b"


# ===========================================================================
# Figure 2 -- conceptual research framework
# ===========================================================================
def framework(save):
    """Conceptual framework, laid out as four stages with an explicit spine.

    Design rules applied here: one accent colour per stage carried through the
    badge, the rule and the cell borders; a left spine that makes the stage
    order readable at a glance; connective verbs on the transitions so the
    logic is stated rather than implied; a right-hand gutter naming the section
    where each stage is developed; and every cell sized from its own text
    through the matplotlib bbox, so nothing can overflow its frame.
    """
    fig, ax = plt.subplots(figsize=(7.2, 5.3))
    ax.set_xlim(0, 1); ax.set_ylim(0, .955)
    ax.axis("off"); ax.grid(False)

    SPINE = .052                     # x of the stage spine
    LEFT, RIGHT = .105, .845         # content column
    STAGES = [
        (.752, .180, "#2f6fb5", "1", "THE PROBLEM", "Sec. 1",
         "Existing formulations carry every structural option in every period,\n"
         "constrained to zero when unused",
         ["Multi-period reverse\nlogistics network design",
          "Facilities open, close and\nbecome legally eligible",
          "An operator must explain\nwhy structure changed"]),
        (.517, .180, "#b8860b", "2", "THE GAP", "Sec. 2.2",
         "so the only account of what changed is a difference of two solutions",
         ["G1  the decision-variable\nset cannot change",
          "G2  where a formalism exists,\nwhat drives it does not",
          "G3  structural change is not\nseparable from flow"]),
        (.237, .225, "#6b4fa0", "3", "THE FORMULATION", "Sec. 3\u20135",
         "availability $\\rightarrow$ selection $\\rightarrow$ flow $\\rightarrow$ "
         "a register in which every change carries its rule",
         ["Active set $A_t$   (G1)",
          "Deterministic rules\nR1\u2013R6   (G2)",
          "Embedded flow\nprogramme, Eq. (8)",
          "Transition register\n$\\Delta\\mu_t(e)$   (G3)"]),
        (.010, .172, "#2e7d32", "4", "THE EVIDENCE", "Sec. 6\u20137",
         "verified by enumeration, then applied to a network solved by others",
         ["324 configurations\nenumerated exactly",
          "15 of 16 constraints\nadmit the published solution",
          "4 of 11 openings are\neligibility, not structural"]),
    ]
    LINKS = [(.752, "leaves"), (.517, "answered by"), (.237, "evidenced by")]

    ax.plot([SPINE, SPINE], [.020, .915], color="#d5dce4", lw=2.4,
            solid_capstyle="round", zorder=0)

    for y, h, col, num, title, sec, note, cells in STAGES:
        ax.add_patch(FancyBboxPatch((LEFT - .028, y), RIGHT - LEFT + .056, h,
                                    boxstyle="round,pad=0.004,rounding_size=0.014",
                                    fc="white", ec=col, lw=1.1, zorder=1))
        ax.add_patch(FancyBboxPatch((LEFT - .028, y + h - .040),
                                    RIGHT - LEFT + .056, .040,
                                    boxstyle="square,pad=0", fc=col, ec="none",
                                    zorder=2))
        ax.text(LEFT - .012, y + h - .020, title, ha="left", va="center",
                fontsize=8.0, weight="bold", color="white", zorder=3)
        ax.text(RIGHT + .028 - .012, y + h - .020, sec, ha="right", va="center",
                fontsize=6.6, color="white", alpha=.92, zorder=3)
        ax.add_patch(mpatches.Circle((SPINE, y + h - .020), .022, fc=col,
                                     ec="white", lw=1.6, zorder=4))
        ax.text(SPINE, y + h - .020, num, ha="center", va="center",
                fontsize=8.2, weight="bold", color="white", zorder=5)

        n = len(cells)
        gap = .016
        cw = (RIGHT - LEFT - (n - 1) * gap) / n
        cy = y + h - .040 - .058
        for i, txt in enumerate(cells):
            cx = LEFT + i * (cw + gap) + cw / 2
            ax.text(cx, cy, txt, ha="center", va="center", fontsize=6.3,
                    color="#22303f", linespacing=1.45, zorder=3,
                    bbox=dict(boxstyle="round,pad=0.36", fc="#fbfcfd", ec=col,
                              lw=.7))
        ax.text((LEFT + RIGHT) / 2, y + .030, note, ha="center", va="center",
                fontsize=6.2, style="italic", color=col, linespacing=1.4,
                zorder=3)

    # Link arrows sit wholly inside the 0.040 gutter between stages, clear of
    # both panel borders, with the verb set beside rather than under them.
    # A FancyArrowPatch shorter than its own head renders as a floating
    # triangle with no shaft. The gutter is 0.055 and the head at scale 8 is
    # about 0.021 axes units, which leaves a visible shaft.
    for y, verb in LINKS:
        top, bot = y - .008, y - .048
        ax.add_patch(FancyArrowPatch(((LEFT + RIGHT) / 2, top),
                                     ((LEFT + RIGHT) / 2, bot),
                                     arrowstyle="-|>", mutation_scale=8,
                                     lw=1.4, color="#8d99a6", zorder=3))
        ax.text((LEFT + RIGHT) / 2 + .022, (top + bot) / 2, verb, ha="left",
                va="center", fontsize=6.2, style="italic", color="#7b8794")

    # arrows between the four cells of the formulation stage
    y3, h3 = .237, .225
    cw3 = (RIGHT - LEFT - 3 * .016) / 4
    for i in range(3):
        x = LEFT + (i + 1) * cw3 + i * .016 + .008
        ax.add_patch(FancyArrowPatch((x - .006, y3 + h3 - .098),
                                     (x + .010, y3 + h3 - .098),
                                     arrowstyle="-|>", mutation_scale=10,
                                     lw=1.0, color="#8d7bb0", zorder=4))

    AR = 7.2 / 5.3
    icons.zone(ax, .905, .812, .019, "#2f6fb5", ar=AR)
    icons.funnel(ax, .905, .587, .021, "#b8860b", ar=AR)
    icons.gear(ax, .905, .310, .019, "#6b4fa0", ar=AR)
    icons.ledger(ax, .905, .088, .019, "#2e7d32", ar=AR)

    save(fig, "fig2_research_framework")


# ===========================================================================
# Figure 8 -- supply and the availability it drives
# ===========================================================================
def _tier_counts():
    """|A_t| decomposed by tier, computed from the rules themselves.

    trajectory.csv records the sites the rules consider RELEVANT, which is not
    the same as the tuples that survive R3 and R5; labelling the fourth period
    with the relevant sites contradicts its own |A_t|. Reading the active set
    directly avoids that inconsistency.
    """
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from devbrsc import rules as R
    rows = []
    for a in R.run_rules():
        c = {"BCC": 0, "BEC": 0, "BRP": 0, "SL": 0, "MKT": 0}
        for tup in a.tuples:
            c[tup[0]] += 1
        c["period"] = a.period
        c["total"] = a.size()
        rows.append(c)
    return pd.DataFrame(rows)


def supply(save):
    """(a) end-of-life supply derived from the registration series;
    (b) the active set the rules derive, decomposed by tier."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 3.0),
                               gridspec_kw={"width_ratios": [1.12, 1.0]})

    # ---- (a) EOL supply ---------------------------------------------------
    f = pd.read_csv(RESULTS / "casestudy" / "eol_forecast.csv")
    f = f[f.year.between(2018, 2036)]
    obs, proj = f[f.observed_inflow], f[~f.observed_inflow]
    a.bar(obs.year, obs.eol_tonnes_total / 1e3, .78, color="#2f6fb5",
          label="from observed vehicle cohorts")
    a.bar(proj.year, proj.eol_tonnes_total / 1e3, .78, color="#a9c4e0",
          label="from projected cohorts")
    a.axvline(obs.year.max() + .5, color="#b03a2e", lw=1.0, ls=(0, (4, 3)))
    # Launched from the low-bar region to the left of the divider: a leader
    # from the right would have to cross the 2027-2028 bars to reach it.
    a.annotate("registration series ends here;\nlater cohorts are projected",
               xy=(obs.year.max() + .45, 16.0),
               xytext=(obs.year.min() + 0.15, 23.5),
               fontsize=6.1, color="#b03a2e", ha="left", va="center",
               arrowprops=dict(arrowstyle="-|>", color="#b03a2e", lw=.9))
    a.set_xticks(range(2018, 2037, 3))
    a.set_xlabel("year")
    a.set_ylabel("end-of-life batteries (kt)")
    a.set_title("(a) Supply derived from the registration series", loc="left",
                weight="bold", fontsize=8.3)
    a.legend(frameon=False, fontsize=6.4, loc="upper left")
    a.grid(axis="x", visible=False)
    a.text(.98, .03, "cohort\u2013survival model, Eq. (14)", transform=a.transAxes,
           ha="right", fontsize=6.1, style="italic", color="#7b8794")

    # ---- (b) active set by tier -------------------------------------------
    tc = _tier_counts()
    x = np.arange(len(tc))
    tiers = [("MKT", "market", "#c9d1d9"), ("SL", "second life", "#f0d3a0"),
             ("BRP", "recycling", "#a8cdb0"), ("BEC", "evaluation", "#b9c9dd"),
             ("BCC", "collection", "#8e7cb8")]
    bottom = np.zeros(len(tc))
    for key, lbl, col in tiers:
        b.bar(x, tc[key], .62, bottom=bottom, label=lbl, color=col,
              edgecolor="white", lw=.6)
        for xi, (v, bo) in enumerate(zip(tc[key], bottom)):
            if v:
                b.text(xi, bo + v / 2, str(int(v)), ha="center", va="center",
                       fontsize=6.2, color="#2b3440")
        bottom = bottom + tc[key].to_numpy()
    for xi, tot in zip(x, tc.total):
        b.annotate(f"$|A_t|={tot}$", (xi, tot), textcoords="offset points",
                   xytext=(0, 4), ha="center", fontsize=7.0, weight="bold",
                   color="#4a3a70")
    # Straight, and launched from the right of the t3 bar, so the leader
    # clears every bar top instead of crossing the t3 stack.
    # A straight vertical leader directly above the bar cannot collide with
    # the centred total label, which sits below where the leader stops.
    b.text(3.66, 20.0, "R3 withdraws three sites,\nR5 withdraws second life",
           fontsize=6.1, color="#b03a2e", ha="right", va="bottom")
    b.annotate("", xy=(3.0, 12.6), xytext=(3.0, 19.6),
               arrowprops=dict(arrowstyle="-|>", color="#b03a2e", lw=1.0,
                               mutation_scale=10))
    b.set_xlim(-.55, 3.72)
    # period-over-period change, which is what the panel is really about
    for xi in range(1, len(tc)):
        d = int(tc.total.iloc[xi] - tc.total.iloc[xi - 1])
        col = "#2e7d32" if d > 0 else "#b03a2e"
        b.annotate(f"{d:+d}", ((xi - .5), 2.6), ha="center", va="center",
                   fontsize=6.6, weight="bold", color=col)
        b.annotate("", xy=(xi - .22, 2.0), xytext=(xi - .78, 2.0),
                   arrowprops=dict(arrowstyle="-|>", color=col, lw=.9,
                                   mutation_scale=8))
    b.set_xticks(x)
    b.set_xticklabels([f"$t_{i+1}$" for i in x])
    b.set_ylabel("tuples available")
    b.set_ylim(0, 25.5)
    b.set_title("(b) The active set $A_t$, by tier", loc="left",
                weight="bold", fontsize=8.3)
    b.legend(frameon=False, fontsize=6.2, ncol=3, loc="lower center",
             bbox_to_anchor=(.5, -.30), columnspacing=1.0, handlelength=1.1)
    b.grid(axis="x", visible=False)
    fig.tight_layout()
    save(fig, "fig8_supply_and_availability")


# ===========================================================================
# Figure 11 -- robustness and disruption
# ===========================================================================
def robustness(save):
    """(a) paired attainment over 200 fuzzy draws; (b) regret per scenario."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.9),
                               gridspec_kw={"width_ratios": [1.0, 1.15]})

    mc = pd.read_csv(RESULTS / "montecarlo.csv")
    a.scatter(mc.greedy, mc.reference, s=11, color="#2f6fb5", alpha=.55,
              edgecolors="none", zorder=3)
    lo = min(mc.greedy.min(), mc.reference.min()) - .01
    hi = max(mc.greedy.max(), mc.reference.max()) + .01
    a.plot([lo, hi], [lo, hi], color="#b03a2e", ls=(0, (4, 3)), lw=1.0,
           zorder=2, label="parity")
    a.set_xlim(lo, hi)
    a.set_ylim(lo, hi)
    a.set_xlabel("greedy rule, mean attainment")
    a.set_ylabel("objective-optimal, mean attainment")
    a.set_title("(a) 200 trapezoidal fuzzy draws", loc="left", weight="bold",
                fontsize=8.3)
    a.legend(frameon=False, fontsize=6.6, loc="lower right")
    a.text(.04, .95, f"every draw above parity\n"
           f"mean gap {mc['diff'].mean():.3f}",
           transform=a.transAxes, va="top", fontsize=6.4, color="#2f6fb5")

    d = pd.read_csv(RESULTS / "disruption.csv")
    d = d.dropna(subset=["reference_regret", "greedy_regret"])
    lbl = [s.split(" ", 1)[0] for s in d.scenario]
    y = np.arange(len(d))
    a_h = .34
    b.barh(y + a_h / 2, d.reference_regret, a_h, color=C_REF,
           label="objective-optimal")
    b.barh(y - a_h / 2, d.greedy_regret, a_h, color=C_GREEDY,
           label="greedy rule")
    b.axvline(0, color=GREY, lw=.8)
    b.set_yticks(y)
    b.set_yticklabels(lbl, fontsize=7.4)
    b.set_xlabel("regret  (loss in mean attainment; lower is better)")
    b.set_title("(b) Mid-horizon disruption", loc="left", weight="bold",
                fontsize=8.3)
    b.legend(frameon=False, fontsize=6.6, loc="upper right")
    b.grid(axis="y", visible=False)
    b.text(.02, .04, "negative regret: the shock relaxes a binding constraint",
           transform=b.transAxes, fontsize=6.0, style="italic", color="#7b8794",
           bbox=dict(facecolor="white", edgecolor="none", pad=0.8))
    fig.tight_layout()
    save(fig, "robustness_and_disruption")


# ===========================================================================
# Figure 13 -- graphical analysis of the case study
# ===========================================================================
def casestudy(save):
    """Three views of what the published network data supports.

    (a) how much of the national fleet the demand zones actually reach;
    (b) the mineral demand the solved network delivers, by manufacturer;
    (c) the second-life carry-over that evidences rule R5.
    """
    fig = plt.figure(figsize=(7.2, 3.2))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.05, 1.15, 1.0], wspace=.34)
    a, b, c = (fig.add_subplot(gs[i]) for i in range(3))
    CS = RESULTS / "casestudy"

    # ---- (a) demand-zone coverage ----------------------------------------
    cov = pd.read_csv(CS / "demand_zone_coverage.csv").sort_values("share_pct")
    col = ["#b03a2e" if not m else "#2f6fb5" for m in cov.mapped]
    a.barh(np.arange(len(cov)), cov.share_pct, .72, color=col)
    a.set_yticks(np.arange(len(cov)))
    a.set_yticklabels([r.regions if len(r.regions) < 18 else r.site
                       for r in cov.itertuples()], fontsize=5.8)
    a.set_xlabel("share of national EV fleet (%)")
    a.set_title("(a) Demand-zone coverage", loc="left", weight="bold",
                fontsize=8.2)
    a.grid(axis="y", visible=False)
    unm = cov.loc[~cov.mapped, "share_pct"].sum()
    a.text(.97, .06, f"red: no demand zone\n{unm:.1f}% of the fleet",
           transform=a.transAxes, ha="right", fontsize=6.1, color="#b03a2e")

    # ---- (b) mineral demand ----------------------------------------------
    d = pd.read_csv(CS / "mineral_demand_DRM.csv")
    piv = (d.pivot_table(index="mineral", columns="manufacturer",
                         values="tonnes", aggfunc="sum")
             .reindex(["Ni", "Co", "Mn", "Cu", "Li"]))
    x = np.arange(len(piv))
    w = .26
    for i, (m, colr) in enumerate(zip(piv.columns,
                                      ("#2f6fb5", "#7fa87f", "#d98032"))):
        b.bar(x + (i - 1) * w, piv[m], w, label=f"manufacturer {m}", color=colr)
    b.set_xticks(x)
    b.set_xticklabels(piv.index)
    b.set_ylabel("delivered over $T_1$ and $T_2$ (t)")
    b.set_title("(b) Recovered mineral delivered", loc="left", weight="bold",
                fontsize=8.2)
    b.legend(frameon=False, fontsize=6.0, loc="upper right")
    b.grid(axis="x", visible=False)
    b.set_ylim(0, float(piv.to_numpy().max()) * 1.34)
    b.annotate("Li: identical in both periods,\nthe binding constraint",
               xy=(3.74, float(piv.loc["Li"].max()) * 1.12), xytext=(2.42, 980),
               fontsize=6.0, color="#b03a2e", ha="center",
               arrowprops=dict(arrowstyle="-|>", color="#b03a2e", lw=.9))

    # ---- (c) second-life carry-over --------------------------------------
    co = pd.read_csv(CS / "second_life_carryover.csv")
    co = co[co.T1_stock > 0].sort_values("T1_stock")
    y = np.arange(len(co))
    c.barh(y + .16, co.T1_stock / 1e3, .26, color="#4a90c4",
           label="$T_1$ intake")
    c.barh(y - .16, co.T2_out / 1e3, .26, color="#e39a3c",
           label="$T_2$ discharge")
    c.set_ylim(-.62, len(co) - .38)
    # the Busan node carries 0.6 kt against 35 kt elsewhere, so it needs a
    # printed value to be readable at all
    for yi, r in zip(y, co.itertuples()):
        if r.T1_stock / 1e3 < 2:
            c.text(r.T1_stock / 1e3 + .8, yi, f"{r.T1_stock/1e3:.1f}",
                   va="center", fontsize=5.8, color="#4a90c4")
    c.set_yticks(y)
    c.set_yticklabels([f"${r.node[0]}_{{{r.node[1:]}}}$  {r.site[:9]}"
                       for r in co.itertuples()],
                      fontsize=6.2)
    c.set_xlabel("kt")
    c.set_title("(c) Second-life carry-over", loc="left", weight="bold",
                fontsize=8.2)
    c.legend(frameon=False, fontsize=6.0, loc="lower center",
             bbox_to_anchor=(.5, -.34), ncol=2, columnspacing=1.0,
             handlelength=1.1)
    c.grid(axis="y", visible=False)
    # the R5 agreement is stated in the caption; repeating it here only
    # created a label that no placement kept inside the panel
    fig.subplots_adjust(left=.10, right=.985, top=.90, bottom=.26)
    save(fig, "casestudy_analysis")


# ===========================================================================
# Figure 14 -- policy horizon to 2040
# ===========================================================================
def policy2040(save):
    """Observed supply extended to a 2040 policy horizon under three assumed
    adoption paths, with the recycling-capacity gap and mineral arisings.

    The observed/assumed boundary is drawn explicitly in every panel, because
    the whole value of the exhibit for a policy reader depends on knowing where
    the evidence stops.
    """
    POL = RESULTS / "policy"
    man = json.load(open(POL / "manifest.json", encoding="utf-8"))
    lo = pd.read_csv(POL / "projection_low.csv")
    ce = pd.read_csv(POL / "projection_central.csv")
    hi = pd.read_csv(POL / "projection_high.csv")
    cap = man["assumptions"]["demonstrated_recycling_throughput_t"]
    LAST = man["observed_through"]

    fig, (a, b, c) = plt.subplots(
        1, 3, figsize=(7.4, 2.9), gridspec_kw={"width_ratios": [1.25, 1.0, 1.0]})

    # ---- (a) supply band --------------------------------------------------
    m = ce.year >= 2016
    a.fill_between(ce.year[m], lo.eol_tonnes[m] / 1e3, hi.eol_tonnes[m] / 1e3,
                   color="#a9c4e0", alpha=.55, lw=0, label="low–high adoption")
    a.plot(ce.year[m], ce.eol_tonnes[m] / 1e3, color="#1f4e79", lw=1.6,
           label="central adoption")
    obs = ce[(ce.basis == "observed cohorts") & m]
    a.plot(obs.year, obs.eol_tonnes / 1e3, color="#1f4e79", lw=2.6)
    a.axvline(LAST + .5, color="#b03a2e", lw=1.0, ls=(0, (4, 3)))
    a.axhline(cap / 1e3, color="#2e7d32", lw=1.0, ls=(0, (2, 2)))
    a.text(2016.2, cap / 1e3 + 2.0, "largest single-period recycling throughput (T$_2$)",
           fontsize=5.9, color="#2e7d32", bbox=dict(facecolor="white", edgecolor="none", pad=0.8))
    a.text(LAST + 1.1, 6, "observed  →  assumed", fontsize=5.9,
           color="#b03a2e", rotation=90, va="bottom")
    a.set_xlabel("year")
    a.set_ylabel("end-of-life batteries (kt/yr)")
    a.set_title("(a) Supply to the 2040 horizon", loc="left", weight="bold",
                fontsize=8.2)
    a.legend(frameon=False, fontsize=6.0, loc="upper left")
    a.grid(axis="x", visible=False)

    # ---- (b) arisings against demonstrated throughput -------------------------------------------------
    yrs = [2025, 2030, 2035, 2040]
    util = [float(ce.loc[ce.year == y, "eol_tonnes"].iloc[0]) / cap for y in yrs]
    col = ["#2f6fb5" if u <= 1 else "#b03a2e" for u in util]
    b.bar(range(len(yrs)), [u * 100 for u in util], .62, color=col)
    b.axhline(100, color="#b03a2e", lw=1.0, ls=(0, (3, 2)))
    b.text(-.42, 104, "demonstrated throughput", fontsize=5.9, color="#b03a2e")
    for i, u in enumerate(util):
        b.text(i, u * 100 + 3, f"{u*100:.0f}%", ha="center", fontsize=6.4,
               weight="bold", color="#2b3440", bbox=dict(facecolor="white", edgecolor="none", pad=0.8))
    b.set_xticks(range(len(yrs)))
    b.set_xticklabels(yrs)
    b.set_ylim(0, 155)
    b.set_ylabel("arisings / demonstrated throughput (%)")
    b.set_title("(b) Arisings vs. throughput", loc="left", weight="bold",
                fontsize=8.2)
    b.grid(axis="x", visible=False)
    br = man["throughput_exceedance_year_central"]
    if br:
        b.text(.5, -.19, f"central path exceeds it in {br} (1 period = 1 yr)",
               transform=b.transAxes, ha="center", fontsize=6.0,
               style="italic", color="#7b8794")

    # ---- (c) mineral arisings --------------------------------------------
    mins = ["Ni", "Co", "Mn", "Cu", "Li"]
    v25 = [float(ce.loc[ce.year == 2025, f"{m}_t"].iloc[0]) for m in mins]
    v40 = [float(ce.loc[ce.year == 2040, f"{m}_t"].iloc[0]) for m in mins]
    x = np.arange(len(mins))
    c.bar(x - .19, v25, .38, color="#c9d1d9", label="2025 (observed basis)")
    c.bar(x + .19, v40, .38, color="#2e7d32", label="2040 (assumed basis)")
    c.set_xticks(x)
    c.set_xticklabels(mins)
    c.set_ylabel("recoverable mineral (t/yr)")
    c.set_title("(c) The recovery opportunity", loc="left", weight="bold",
                fontsize=8.2)
    c.legend(frameon=False, fontsize=6.0, loc="upper right")
    c.grid(axis="x", visible=False)
    c.text(.97, .52, f"{v40[0]/v25[0]:.0f}× growth in Ni\nat constant recovery yield",
           transform=c.transAxes, ha="right", fontsize=6.2, color="#2e7d32")
    fig.tight_layout()
    save(fig, "policy_horizon_2040")


# ===========================================================================
# Figure 15 -- the four impact domains, quantified
# ===========================================================================
def impact(save):
    """One panel per domain, each showing the quantity this study determines.

    The panels are deliberately heterogeneous: the domains are not commensurable
    and forcing them onto a common axis would imply a comparison the evidence
    does not support. Each panel instead carries its own units and a note on
    whether the quantity rests on observed, modelled or assumed input.
    """
    POL = RESULTS / "policy"
    man = json.load(open(POL / "manifest.json", encoding="utf-8"))
    ce = pd.read_csv(POL / "projection_central.csv")
    cap = man["assumptions"]["demonstrated_recycling_throughput_t"]
    cum = man["cumulative_2026_2040_t"]

    fig, axes = plt.subplots(2, 2, figsize=(7.2, 4.6))
    (a, b), (c, d) = axes
    tag = dict(fontsize=5.9, style="italic", color="#7b8794")

    # ---- 1. critical mineral security ------------------------------------
    mins = ["Ni", "Co", "Mn", "Cu", "Li"]
    vals = [cum[m] / 1e3 for m in mins]
    a.bar(mins, vals, .62, color=["#2f6fb5"] * 4 + ["#b03a2e"])
    for i, v in enumerate(vals):
        a.text(i, v + .8, f"{v:.1f}", ha="center", fontsize=6.3, weight="bold",
               color="#2b3440")
    a.set_ylabel("cumulative recovery (kt)")
    a.set_ylim(0, max(vals) * 1.30)
    a.set_title("1  Critical mineral security", loc="left", weight="bold",
                fontsize=8.2)
    a.text(.97, .90, "2026\u20132040, central path\nat the T$_1$ ratio (23.2%); "
           "the T$_2$\nratio (5.4%) gives ~1/4 of this", transform=a.transAxes, ha="right", va="top",
           **tag)
    # the head stops on the bar's edge, not inside it: the bar is the same
    # red as the arrow, so a tip landing in the fill disappeared
    a.annotate("Li is the binding\nconstraint in the\npublished solution",
               xy=(3.69, vals[-1] * .80), xytext=(2.82, max(vals) * .73),
               fontsize=5.9, color="#b03a2e", ha="center",
               arrowprops=dict(arrowstyle="-|>", color="#b03a2e", lw=.9,
                               shrinkB=0))
    a.grid(axis="x", visible=False)

    # ---- 2. capacity and siting -------------------------------------------
    yrs = ce[(ce.year >= 2026) & (ce.year <= 2040)]
    util = yrs.eol_tonnes / cap * 100
    b.plot(yrs.year, util, color="#1f4e79", lw=1.8)
    b.fill_between(yrs.year, 0, util, color="#a9c4e0", alpha=.35)
    b.axhline(100, color="#b03a2e", lw=1.0, ls=(0, (3, 2)))
    br = man["throughput_exceedance_year_central"]
    b.axvline(br, color="#b03a2e", lw=.9, ls=(0, (2, 2)))
    # on the curve short of the crossing, not on the crossing itself: two red
    # dashed rules meet there and the head was lost among their dashes
    xh = br - 1.6
    yh = float(np.interp(xh, yrs.year, util))
    b.annotate(f"exceeds demonstrated\nthroughput {br}", xy=(xh, yh),
               xytext=(2026.6, 122), fontsize=6.0, color="#b03a2e",
               arrowprops=dict(arrowstyle="-|>", color="#b03a2e", lw=.9,
                               shrinkB=1))
    b.annotate("decision window:\ncommissioning lead time",
               xy=(2032.5, 42), xytext=(2026.4, 62), fontsize=5.9,
               color="#2e7d32",
               arrowprops=dict(arrowstyle="-|>", color="#2e7d32", lw=.9))
    b.set_ylabel("arisings / demonstrated\nthroughput (%)")
    b.set_ylim(0, 140)
    b.set_title("2  Recycling throughput and timing", loc="left", weight="bold",
                fontsize=8.2)
    b.grid(axis="x", visible=False)

    # ---- 3. climate -------------------------------------------------------
    _bd = pd.read_csv(RESULTS / "bounds.csv").set_index("objective")
    lo, hi = int(round(_bd.loc["ghg", "bpv"])), int(round(_bd.loc["ghg", "wpv"]))
    c.barh([0], [hi - lo], .34, left=[lo], color="#c9d1d9")
    c.plot([lo], [0], "o", color="#2e7d32", ms=7, zorder=3)
    c.plot([hi], [0], "o", color="#b03a2e", ms=7, zorder=3)
    c.text(lo, .30, f"best\n{lo:,} kg", ha="center", fontsize=6.2,
           color="#2e7d32", weight="bold")
    c.text(hi, .30, f"worst\n{hi:,} kg", ha="center", fontsize=6.2,
           color="#b03a2e", weight="bold")
    c.text((lo + hi) / 2, -.30, f"{hi/lo:.1f}\u00d7 spread across mandate-"
           "compliant configurations", ha="center", fontsize=6.2, color="#2b3440")
    c.set_xlim(0, hi * 1.20)
    c.set_ylim(-.6, .7)
    c.set_yticks([])
    c.set_xlabel("per-period emissions, verification instance (kg CO$_2$e)")
    c.set_title("3  Climate and environment", loc="left", weight="bold",
                fontsize=8.2)
    c.text(.5, .02, "avoided virgin-mining burden is outside this model's "
           "boundary", transform=c.transAxes, ha="center", **tag)
    c.grid(axis="y", visible=False)

    # ---- 4. governance ----------------------------------------------------
    d.bar(["as a raw\ndifference", "with the\nregister"], [11, 7], .5,
          color=["#c9d1d9", "#2f6fb5"])
    d.bar(["as a raw\ndifference"], [4], .5, bottom=[7], color="#e39a3c")
    d.text(0, 9, "4 R5-consistent\n(cause unconfirmed)", ha="center",
           fontsize=6.0, color="#7a5a10", weight="bold")
    d.text(0, 3.4, "7 genuine", ha="center", fontsize=6.2, color="#2b3440")
    d.text(1, 3.4, "7 genuine", ha="center", fontsize=6.2, color="white")
    d.set_ylabel("arc activations reported")
    d.set_ylim(0, 14)
    d.set_title("4  Regulatory governance", loc="left", weight="bold",
                fontsize=8.2)
    d.text(.97, .93, "63,715 t of second-life material\ncould be misread "
           "as new capacity", transform=d.transAxes, ha="right", va="top",
           **tag)
    d.grid(axis="x", visible=False)

    fig.tight_layout()
    save(fig, "impact_domains")
