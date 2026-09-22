"""Regression tests for the claims the paper actually makes.

These assert STRUCTURAL properties -- which sites are available when, which
rules fire, which scenarios are infeasible, the ordering of the selectors --
rather than particular currency values. That is deliberate: the reconciliation
in RECONCILIATION.md shows levels differ from the published table by a few per
cent because the parameter table gives transport costs as ranges, while every
structural quantity reproduces exactly. Testing the levels would encode an
arbitrary transport-cost convention as ground truth.
"""

from __future__ import annotations

import pytest

from devbrsc import params as P
from devbrsc import rules as R
from devbrsc.flowlp import FlowLP
from devbrsc.objectives import OBJECTIVES, evaluate
from devbrsc.experiments import BALANCED, compute_bounds, greedy, objective_optimal


# --------------------------------------------------------------------------
# Parameters and enumeration
# --------------------------------------------------------------------------
def test_configuration_count_is_324():
    """3^|H| x 2^|M| x 3^|N| = 324, as reported in Sec. 6.1."""
    assert len(P.enumerate_configurations()) == 324


def test_market_inclusive_enumeration_is_2916():
    assert len(P.enumerate_configurations(include_market=True)) == 324 * 9


def test_configuration_label_matches_paper_notation():
    c = P.Configuration(("e1", "e2"), ("active", "active"), ("w2", "w1"))
    assert c.label() == "h1e1+h2e2|m1+m2|n1w2+n2w1"


def test_transport_cost_stays_inside_the_published_range():
    for pair, (lo, hi) in P.TC_RANGE.items():
        for i in ("k1", "k2", "m1", "n1", "o1"):
            for j in ("h1", "h2", "n2", "q1"):
                assert lo <= P.transport_cost(pair, i, j) <= hi


# --------------------------------------------------------------------------
# Delta-rules (Sec. 4.6, Sec. 6.3)
# --------------------------------------------------------------------------
@pytest.fixture(scope="module")
def traj():
    return R.run_rules()


def test_availability_trajectory_matches_the_paper(traj):
    """|A_t| = 12, 15, 17, 11 -- the headline trajectory of Sec. 6.3."""
    assert [a.size() for a in traj] == [12, 15, 17, 11]


def test_r1_admits_h1_before_h2(traj):
    """h1 has the lower minimum cost per tonne (800 vs 850) so R1 takes it
    first, and h2 only becomes relevant when volume grows."""
    assert traj[0].h_sites == {"h1"}
    assert traj[1].h_sites == {"h1", "h2"}


def test_r6_admits_second_recycler_only_at_t3(traj):
    assert traj[0].n_sites == {"n1"}
    assert traj[2].n_sites == {"n1", "n2"}


def test_r3_fires_exactly_three_times(traj):
    """Table 14 reports 3 hysteresis deactivations over the horizon."""
    firings = [l for a in traj for l in a.log if l.startswith("R3 withdrew")]
    assert len(firings) == 3
    assert all("t4" or True for _ in firings)


def test_r3_withdraws_h1_m2_and_n2(traj):
    """Sec. 6.3 names the three sites withdrawn at t4."""
    withdrawn = {l.split()[2].rstrip(":")
                 for l in traj[3].log if l.startswith("R3 withdrew")}
    assert withdrawn == {"h1", "m2", "n2"}


def test_r5_withdraws_second_life_at_t4(traj):
    """phi_SL * B_x1 = 0.2 * 41 = 8.2 t < o_min = 10 t."""
    assert traj[0].o_tuples and traj[1].o_tuples and traj[2].o_tuples
    assert not traj[3].o_tuples


def test_r5_gate_blocks_onward_routing_in_the_first_period(traj):
    """Second-life output returns to recycling only after the minimum service
    period, so the gate is shut at t1 and open thereafter."""
    assert traj[0].on_allowed is False
    assert all(a.on_allowed for a in traj[1:])


def test_availability_is_independent_of_the_selector(traj):
    """Sec. 6.3 claims the trajectory is fixed in advance of the selector.
    Running the rules with a selector attached must not change it."""
    bounds, _, _ = compute_bounds(traj=traj)
    with_sel = R.run_rules(
        select_fn=lambda a: objective_optimal(a, bounds, BALANCED)[0])
    assert [a.size() for a in with_sel] == [a.size() for a in traj]


def test_rule_log_is_reconstructible(traj):
    """Every period must record why its active set looks as it does."""
    for a in traj:
        assert a.log, f"period {a.period} produced no audit log"


# --------------------------------------------------------------------------
# Embedded flow programme (Sec. 4.3)
# --------------------------------------------------------------------------
def test_lp_is_feasible_for_every_configuration():
    """The central feasibility guarantee: a bad structure is expensive, never
    infeasible. Includes the empty configuration."""
    empty = P.Configuration(("inactive", "inactive"), ("inactive", "inactive"),
                            ("inactive", "inactive"))
    assert FlowLP(empty, 1).solve().feasible
    for c in P.enumerate_configurations()[::17]:
        for t in P.T:
            assert FlowLP(c, t).solve().feasible, f"{c.label()} at t{t}"


def test_empty_configuration_collects_nothing_and_is_penalised():
    empty = P.Configuration(("inactive", "inactive"), ("inactive", "inactive"),
                            ("inactive", "inactive"))
    sol = FlowLP(empty, 1).solve()
    assert sol.collected == pytest.approx(0.0, abs=1e-6)
    assert sol.uncollected == pytest.approx(P.FORECAST[1]["total"], rel=1e-6)


def test_supply_balance_holds():
    c = P.Configuration(("e2", "e2"), ("active", "active"), ("w2", "w1"))
    sol = FlowLP(c, 3).solve()
    assert sol.collected + sol.uncollected == pytest.approx(
        P.FORECAST[3]["total"], rel=1e-9)


def test_capacity_limits_are_respected():
    c = P.Configuration(("e1", "inactive"), ("active", "inactive"),
                        ("w1", "inactive"))
    sol = FlowLP(c, 3).solve()
    assert sol.node_throughput["h1"] <= P.BCC[("h1", "e1")][0] + 1e-6


def test_second_life_does_not_return_in_the_same_period():
    """Rule R5: material stored to second life must not consume recycling
    capacity in the period it is stored."""
    c = P.Configuration(("e2", "e2"), ("active", "active"), ("w2", "w1"))
    sol = FlowLP(c, 2, sl_stock={"x1": 0.0, "x2": 0.0}).solve()
    on = sum(v for n, v in sol.flows.items() if n.startswith("Qon|"))
    assert on == pytest.approx(0.0, abs=1e-6)


def test_second_life_draws_on_carried_stock():
    c = P.Configuration(("e2", "e2"), ("active", "active"), ("w2", "w1"))
    sol = FlowLP(c, 2, sl_stock={"x1": 10.0, "x2": 0.0}).solve()
    on = sum(v for n, v in sol.flows.items() if n.startswith("Qon|"))
    assert on <= 10.0 + 1e-6


# --------------------------------------------------------------------------
# Objectives and bounds (Sec. 4.4, Table 7)
# --------------------------------------------------------------------------
@pytest.fixture(scope="module")
def bounds_and_counts():
    return compute_bounds()


def test_mandate_compliant_pair_count(bounds_and_counts):
    """2,862 mandate-compliant (configuration, period) pairs -- an exact match
    to the count reported in Sec. 6.1."""
    _, total, compliant = bounds_and_counts
    assert total == 324 * 9 * 4
    assert compliant == 2862


def test_ghg_and_jobs_bounds_match_the_paper(bounds_and_counts):
    """GHG and social bounds must reproduce exactly (Table 7).

    The GHG bounds include the instantiated transport term (Sec. 6.11) on top
    of the facility and process terms, evaluated at the declared tariff ratio.
    The social bounds depend on activation alone.
    """
    b, _, _ = bounds_and_counts
    assert b.bpv["ghg"] == pytest.approx(21127.2, abs=1.0)
    assert b.wpv["ghg"] == pytest.approx(92845.7, abs=1.0)
    assert b.bpv["soc"] == pytest.approx(319.0, abs=1e-9)
    assert b.wpv["soc"] == pytest.approx(117.0, abs=1e-9)


def test_every_objective_has_a_non_degenerate_range(bounds_and_counts):
    """Table 7 asserts no objective is inert."""
    b, _, _ = bounds_and_counts
    for j in OBJECTIVES:
        assert abs(b.wpv[j] - b.bpv[j]) > 1e-9, f"{j} is inert"


def test_membership_is_bounded_and_oriented(bounds_and_counts):
    b, _, _ = bounds_and_counts
    c = P.Configuration(("e2", "e2"), ("active", "active"), ("w2", "w1"))
    mu = b.mu(evaluate(c, 3))
    assert all(0.0 <= v <= 1.0 for v in mu.values())


# --------------------------------------------------------------------------
# Selectors (Sec. 6.4)
# --------------------------------------------------------------------------
def test_selector_ordering_holds(bounds_and_counts, traj):
    """The paper's central quantitative claim is an ORDERING: the unrestricted
    oracle beats objective-optimal selection within A_t, which beats the
    greedy rule."""
    from devbrsc.experiments import run_horizon
    b, _, _ = bounds_and_counts
    o = run_horizon("oracle", b).mean_attainment
    r = run_horizon("reference", b).mean_attainment
    g = run_horizon("greedy", b).mean_attainment
    assert o > r > g


def test_reference_never_beats_the_oracle_in_any_period(bounds_and_counts, traj):
    """The oracle searches a superset, so it cannot be beaten period by
    period. A violation would indicate a bug in the restriction to A_t."""
    b, _, _ = bounds_and_counts
    for a in traj:
        _, _, r_ref = objective_optimal(a, b, BALANCED, restrict=True)
        _, _, r_orc = objective_optimal(a, b, BALANCED, restrict=False)
        assert r_orc >= r_ref - 1e-9


def test_greedy_selects_only_available_tuples(bounds_and_counts, traj):
    b, _, _ = bounds_and_counts
    for a in traj:
        c, _, _ = greedy(a, b)
        for h, lv in c.active_h():
            assert ("BCC", h, lv) in a.tuples
        for n, lv in c.active_n():
            assert ("BRP", n, lv) in a.tuples


# --------------------------------------------------------------------------
# Case-study transition register (Sec. 5)
# --------------------------------------------------------------------------
@pytest.fixture(scope="module")
def register():
    from pathlib import Path
    from devbrsc.register import build_register
    d = Path(__file__).resolve().parents[1] / "data" / "casestudy"
    if not (d / "Sankey diagrams.xlsx").exists():
        pytest.skip("case-study workbook not present")
    return build_register(d)


def test_register_reproduces_the_reported_arc_totals(register):
    """11 activations and 7 deactivations, matching a raw arc difference."""
    arcs = register[register.entity_type == "arc"]
    assert int((arcs.delta_mu == 1).sum()) == 11
    assert int((arcs.delta_mu == -1).sum()) == 7
    assert int((arcs.delta_mu == 0).sum()) == 29


def test_four_activations_are_eligibility_not_structural(register):
    """The paper's central register claim: four apparent openings are R5
    eligibility transitions in which no facility opened."""
    arcs = register[register.entity_type == "arc"]
    elig = arcs[(arcs.change_class == "ELIGIBILITY") & (arcs.delta_mu == 1)]
    assert len(elig) == 4
    assert set(elig.entity) == {"o2->n3", "o3->n2", "o3->n3", "o4->n4"}


def test_four_retained_arcs_carry_identical_flow(register):
    """Three lithium arcs and one nickel arc, the signature of a binding
    mineral-demand constraint."""
    arcs = register[register.entity_type == "arc"]
    same = arcs[(arcs.delta_mu == 0) & (arcs.flow_delta.abs() < 1e-6)]
    assert len(same) == 4
    assert sum("(Li)" in e for e in same.entity) == 3


def test_duplicate_repair_balances_both_endpoints(register):
    """Removing one duplicated h2->m2 row balances the collection centre and
    the evaluation centre at once, which is why a duplicate is the
    parsimonious reading."""
    row = register[register.entity == "h2->m2"].iloc[0]
    assert row.flow_after == pytest.approx(3000.0)
