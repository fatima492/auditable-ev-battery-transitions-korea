# Case-study data: provenance, licensing and known defects

The two workbooks in this directory are **externally sourced data**: they were
not produced by the author of this repository. They are redistributed here so
that the case study in Sections 3 and 5 of the paper can be reproduced.

They are **not** covered by the MIT licence in the repository root, which
applies to the source code only. Each workbook retains the terms of its
original publisher, and anyone redistributing this repository should confirm
those terms independently.

> **What "externally sourced" means here, and what it does not.** It is a
> statement about *copyright and provenance* only: these files were published
> by others, so the repository licence cannot cover them. It does **not** mean
> that any outside organisation participated in the research. No third party
> was involved in the design, execution, analysis or writing of the study, and
> the manuscript's declarations say so. Note also that "third party" appears in
> the paper itself in an unrelated, technical sense a third-party recycler
> or logistics provider, as in Table 1 which again is a different matter
> from either of these.

---

## Files

### `2014-2025 Electric vehicles registration in Korea.xls`

Monthly electric-vehicle registration counts for South Korea by administrative
region.

| | |
|---|---|
| Coverage | January 2014 – October 2025, 142 complete monthly observations |
| Granularity | 17 administrative regions plus a national total |
| Units | Registered vehicles (a **stock**, not a flow) |
| Original publisher | Republic of Korea, Ministry of Land, Infrastructure and Transport |
| Licence | Korea Open Government Licence confirm current terms before redistribution |

**Quality.** Clean. The 17 regional columns sum to the stated national total in
every one of the 142 rows with zero discrepancy.

**Two properties that matter for use.** It records live vehicles, not
end-of-life batteries, so it must be passed through the cohort-survival model of
Eq. (2) before it means anything about waste volume. And because it is a
stock, net monthly additions are only a proxy for gross cohort inflow they
understate it by the deregistration rate, which the source does not report.

### `Sankey diagrams.xlsx`

Solved material flows for a two-period South Korean EV battery reverse-logistics
network, exported from the published source model (cited in the paper).

| | |
|---|---|
| Sheets used | `Sankey Decision Tables` (canonical), `MO_Answers` (non-canonical) |
| Units | Tonnes |
| Provenance | Solution export accompanying the published source-model study (cited in the paper) |

**This is model output, not model input.** It is used here only to exercise the
transition register of Section 5.4. It cannot be used to verify an optimum
because the costs, capacities and complete mass balances behind it are not
available. See "Parameters not present" below.

---

## Known defects, and how this repository handles each

`src/devbrsc/topology.py` detects all four and logs whatever it changes. Nothing
is silently corrected.

**1. One arc creates mass repaired and logged.**
In the second period the Sejong collection centre ships 9,000 t against 7,500 t
received, while the Sejong evaluation centre receives 4,500 t and ships 3,000 t.
The connecting arc appears three times at 1,500 t. Removing one occurrence
balances *both* nodes simultaneously, which is why a duplicated record is the
parsimonious reading rather than a coincidence. The repair fires only when that
exact signature matches, and is recorded in `results/casestudy/instance_manifest.json`.

Both conventions are produced: `transition_register.csv` (duplicate removed,
44,280 → 3,000 t) and `transition_register_summed_duplicates.csv` (summed,
44,280 → 4,500 t, preserving the 1,500 t of mass creation).

**2. The `MO_Answers` sheet is not usable excluded.**
Its `o1` node emits 40,000 t against 1,402 t received. Unlike the second-life
carry-over below, this node has no companion first-period table in that sheet to
source it from, so it is not repairable from the archive. It also disagrees with
the canonical sheet on nearly every arc and relabels `m5`/`o4`/`n4` from Daegu
to Gyeongsangbuk. The sheet is flagged non-canonical and excluded from all reported results.

**3. Apparent residuals at Daejeon and Daegu are not a defect.**
Treating identically named nodes as one processing stage makes the second-life
market `o3` appear to emit 740% of what it receives. It does not. Second-life
nodes accumulate in the first period and discharge in the second, and the two
sides agree to within rounding at every node Busan 600→600, Daejeon
35,292→35,293, Daegu 27,822→27,822, total 63,714→63,715 t. This is rule R5's
minimum-service-period gate appearing in the source model's own solution, and
the paper treats it as evidence *for* the rule.

**4. Node identifiers must be stage-specific.**
A second-life market and a recycling plant both sit at Daejeon. Any mass balance
computed on location labels rather than stage-specific identifiers will show
spurious residuals. `topology.py` keys everything on tier-prefixed codes and
records the alias disagreement in `LOCATION_ALIASES`.

---

## Scope limitation inherited from the source model

The ten demand zones cover 12 of the 17 administrative regions and
**82.5%** of the national fleet as of October 2025. Omitted: Daegu, Gwangju,
Daejeon, Sejong and Jeju together 17.5% of the fleet.

Four of the five omitted regions host facilities in other tiers, which explains but does not
justify their absence as demand zones. Jeju is neither, and carries 6.5% of the
national fleet against roughly 1.3% of the population the highest EV penetration
in the country. Section 3.3 of the paper extends coverage rather than inheriting
this silently.

---

## Parameters not present in either file

The archive determines topology, mineral demand and an aggregate recovery yield.
It does **not** contain the 19 parameter families listed in
`results/casestudy/MISSING_parameters.csv`, because those are inputs to the
source mixed-integer model and do not appear in a solution export:

capacities · fixed opening, closure and operating costs · facility emissions ·
job coefficients · purchase and processing costs · recovery rates **by
technology** · process emissions · import cost · uncollected-volume penalty ·
contract credit and deviation penalty · transport costs · criticality
thresholds and penalties · complexity penalty · second-life routing fraction ·
BPV/WPV bounds · the technology licensing calendar.

`topology.py` exposes every one of these as `None` so that a downstream model
fails loudly rather than running on a placeholder. They must be transcribed from
the source-model study or cited from external evidence.

One limit is worth stating separately: the aggregate recovery yield of 23.2%
(Ni:Co:Mn = 59.5:20.9:19.6, a close match to NMC622 stoichiometry at
60.9:20.4:19.0) **cannot be decomposed by technology**, because the solution
does not record which plants ran pyrometallurgy and which hydrometallurgy and
technology is precisely the recycling-tier decision.

---

## Reproducing the case-study outputs

```bash
python scripts/build_casestudy.py data/casestudy results/casestudy
```

Writes the reconciled flow tables, node registry, mineral demand, EOL forecast,
zone coverage, recovery ratios, the missing-parameter list and a validation
report. The transition register of Section 5.4 is built by
`src/devbrsc/register.py` and is covered by `tests/test_reproduction.py`.
