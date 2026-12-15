# Analysis plan for Revision 1 (APEN-D-26-22715 resubmission)

Status: written and hashed (SHA-256, see `ANALYSIS_PLAN_R1.sha256`) before any of
the new code below was run on the case-study outputs. Departures from this plan
are logged in `DEVIATIONS.md` with a reason; the plan text itself is not edited
after hashing.

Date written: 2026-12-11. Author of the plan: the authors, with drafting support
from Claude (Anthropic); see the manuscript's AI-use declaration.

## Why these analyses

The reviewers' main substantive concerns were that the energy content is a unit
conversion (Reviewer 4, Section 4, option i), that recycling economics are
missing (Reviewer 2), that the evolution of battery chemistry is ignored
(Reviewer 3), and that the sign reversal of the lifetime-scale sensitivity is
unexplained (Reviewer 4, 3a). Each analysis below answers one of these. None of
them changes the published network, the transition register or the controlled
verification instance, whose results are fixed.

## Inputs (all already in the package or cited)

- Second-life stock: `results/casestudy/second_life_carryover.csv` (T2_out summed).
- Registrations and EOL convolution: `data/casestudy/registrations_clean.csv`,
  `devbrsc.topology.eol_forecast`, `scripts/project_2040.py` scenarios.
- Prices: USGS Mineral Commodity Summaries 2026 (doi:10.3133/mcs2026):
  battery-grade Li2CO3 annual average (US$/t) 2021-2025 = 11,700; 63,700; 39,000;
  11,800; 9,000. Cobalt US spot cathode (US$/lb) = 24.21; 30.78; 17.20; 16.77; 21.
  Nickel LME cash (US$/t) = 18,476; 25,815; 21,495; 16,812; 15,000.
  Lead North American (US cents/lb) = 113.0; 116.5; 114.1; 108.8; 106.
  Manganese in product form: 3.1 US$/kg (Lander et al. 2021), all scenarios.
- Price scenarios: low = 2025 values; high = 2022 values; central = arithmetic
  mean 2021-2025. Computed in code, never typed as results.

## A1. Second-life capacity-fade model for the 63,715 t stock (energy result)

Model. Each chemistry x in {NMC, LFP} enters second life at state of health
SoH0. Capacity fades linearly in time at r_x = (0.20 / N80_x) * N_EFC + f_cal
per year until SoH falls to SoH_knee = 0.65, after which the rate is multiplied
by a knee factor kappa (knee behaviour: Attia et al. 2022). Service ends at
SoH_end; the pack is then released to recycling.

Declared ranges (Latin hypercube, n = 2000, seed 20261211):
- pack specific energy e: 120-180 kWh/t (unchanged from the submission)
- SoH0: 0.70-0.80 (unchanged)
- NMC share of the stock: 0.50-0.80 (unchanged EOL range)
- N80_NMC: 1,000-2,500 equivalent full cycles; N80_LFP: 2,500-9,000
  (Preger et al. 2020 report 200-2,500 and 2,500-9,000; the NMC lower part of
  that range comes from full-depth, high-rate tests and is excluded: my pick)
- N_EFC: 250-365 per year (at most one cycle per day: my pick)
- calendar fade f_cal: 0.005-0.015 per year, both chemistries (my pick)
- knee factor kappa: 1-3 (my pick)
- SoH_end: 0.50-0.65 (my pick), constrained below SoH0

Outputs: usable capacity at entry (GWh), capacity trajectory by year since
entry (quantiles), second-life service years by chemistry, cumulative energy
throughput delivered (GWh), capacity at release, tonnes released to recycling
by year since entry. Spearman rank correlation of each input with service
years and throughput.

Pre-stated checks (not fitted): the share of draws whose service years lie in
the published ranges, 1-6 years (Zhuang et al. 2025, module simulation) and
6-30 years (Canals Casals et al. 2019, application-dependent). Expectation
(hypothesis H1): NMC service years fall mostly in 1-6 years and LFP mostly above
6 years. A1 is a scenario envelope, not a calibrated forecast.

## A2. Recoverable value by chemistry and route (economics, Reviewer 2)

Metal content per tonne of pack from cathode stoichiometry (NMC622, NMC811,
LFP) and cathode active material per kWh = 1 / (q * V): q in mAh/g, V nominal.
Declared: NMC622 q 165-185, V 3.7; NMC811 q 180-200, V 3.7; LFP q 145-165, V 3.3.
Pack specific energy: NMC 120-180 kWh/t; LFP 90-130 kWh/t (Lander et al. 2021
use 108 Wh/kg for an LFP pack). Recovery efficiency: hydrometallurgy Li
0.80-0.95, Ni/Co/Mn 0.90-0.98; pyrometallurgy Ni/Co 0.90-0.98, Li and Mn 0
(lost to slag; Thompson et al. 2020). Li valued as Li2CO3 equivalent. Fe, P,
graphite, Al, Cu not valued (stated as a lower bound for LFP, where Cu dominates
pyrometallurgical revenue per Lander et al. 2021).

Lead-acid reference: lead mass fraction 0.50-0.65 (Thompson et al. 2020: lead is
more than half of the battery), recovery 0.98, lead price scenarios as above.

Outputs: gross recoverable value (US$/t pack and US$/kWh) by chemistry x route x
price scenario (central and 5th-95th percentile over the declared ranges);
Li2CO3 price at which LFP hydrometallurgical value per tonne equals NMC622 value
at the central price set; ratio NMC622 / lead-acid value per tonne. Consistency
check: cathode active material mass fraction of the pack must not exceed 0.30
(cell-level 0.22-0.25 per Thompson et al. 2020).

Deferral cost: present value of the stock's recoverable metal lost by holding it
in second life for its A1 service years, at discount rates 5% and 8% (my
pick), per kWh of usable capacity per year of service. This is the threshold a
second-life service value would have to exceed. Hypothesis H2: the threshold is
small (order of a few US$/kWh-year) relative to published second-life service
values (Zhuang et al. 2025 report up to $273/kWh for frequency regulation).

## A3. Chemistry shift in the retirement stream (Reviewer 3)

Cohort-specific chemistry shares for new registrations, central adoption path:
- S0 constant: NMC 0.70 / LFP 0.30 for all cohorts (the submission's default)
- S1 LFP shift: LFP share 0.30 up to 2023, rising linearly to 0.60 in 2030,
  then constant (shape of the LFP scenario of Xu et al. 2020)
- S2 LFP + sodium-ion: S1, with sodium-ion taking a share rising linearly from
  0 in 2026 to 0.15 in 2035 (my pick; first mass-produced sodium-ion passenger
  cars 2026), taken proportionally from NMC and LFP. Sodium-ion carries no Li,
  Ni or Co.
Outputs: EOL tonnes by chemistry and year 2025-2040; recoverable value per
tonne of the EOL stream (hydrometallurgy, central prices) by year and scenario;
first year the S1 stream's value per tonne falls 10% below S0. Hypothesis H3:
because of the Weibull retirement lag (scale 11 years), the shift reaches the
recycling stream mainly after 2035, so 2030 values differ little across
scenarios.

## A4. Rank correlation by year (Reviewer 4, 3a)

Re-run the submission's 512-draw EOL Latin hypercube (same ranges, same seed)
with a horizon to 2045; Spearman rho of each input with EOL tonnes for every
year 2026-2045. Report the year in which rho for the Weibull scale changes sign.
Hypothesis H4: the sign change coincides with the year the central EOL curve of
observed cohorts peaks, because a longer lifetime delays arrivals (fewer before
the peak, more after).

## A5. One interval table (Reviewer 4, 2b)

Collate, from existing result files only: adoption-scenario range, LHS 5th-95th
percentile band (observed cohorts), deregistration sensitivity, and the A3
chemistry scenarios, each with its baseline, source of spread and interval type.

## A6. Arithmetic checks requested by Reviewer 4

(a) Sum of the four R5-flagged arc flows and its relation to the T1 closing
stock, node by node. (b) Reference-minus-greedy attainment difference from
`results/manifest.json`.

## What would count against the revision's claims

- If H1 fails (NMC and LFP service years overlap almost entirely), the energy
  section reports that chemistry does not separate release timing.
- If H2 fails (deferral threshold comparable to service values), the section
  says second-life deferral is economically marginal under these prices.
- If H3 fails, the chemistry discussion says the shift is already material by
  2030.
Results are reported whichever way they fall.
