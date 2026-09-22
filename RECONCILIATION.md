# Reconciliation: manuscript values vs computed values

`scripts/verify.py` compares **41** quantities taken verbatim from the manuscript against the values in `results/`. **41 pass; 0 fail.**

Pass rate by tolerance class: **EXACT (0%)** 17/17; **TAB (1%)** 14/14; **LP (5%)** 10/10.

## Tolerance policy

There are three classes, fixed in `scripts/verify.py` and restated in the manuscript. They are applied by class, never chosen per quantity.

| Class | Tolerance | Applies to |
|:--|:--|:--|
| EXACT | 0% | discrete counts, selected configurations, the supportedness partition, which scenarios are infeasible |
| TAB | 1% | quantities computed directly from the tabulated parameters, with no solver-convention freedom |
| LP | 5% | levels inheriting the per-arc transport-cost convention, which Table 6 gives only as a range |

Per-quantity tolerances are deliberately avoided: they can be set loosely enough that no disagreement is recordable. `verify.py` exits non-zero if any row fails.

## Results

| Quantity                                           | Manuscript     | Computed       | Delta   | Class      | Verdict   | Note                                               |
|:---------------------------------------------------|:---------------|:---------------|:--------|:-----------|:----------|:---------------------------------------------------|
| Structural configurations enumerated               | 324            | 324            | exact   | EXACT (0%) | PASS      | 3^|H| x 2^|M| x 3^|N|                              |
| Mandate-compliant (config, period) pairs           | 2,862          | 2,862          | exact   | EXACT (0%) | PASS      |                                                    |
| Availability trajectory |A_t|                      | 12, 15, 17, 11 | 12, 15, 17, 11 | exact   | EXACT (0%) | PASS      | rules R1-R6                                        |
| R3 deactivations over the horizon                  | 3              | 3              | exact   | EXACT (0%) | PASS      |                                                    |
| R5 second-life withdrawals                         | 1              | 1              | exact   | EXACT (0%) | PASS      |                                                    |
| Selected configurations reproduced                 | 12/12          | 12/12          | exact   | EXACT (0%) | PASS      | exact label match, all selectors                   |
| Proposition 1 bound holds numerically              | True           | True           | exact   | EXACT (0%) | PASS      | ULC*_flow <= max_x[OPRC + max_w ORCY + TC]         |
| Efficient solutions at t3                          | 21             | 21             | exact   | EXACT (0%) | PASS      |                                                    |
| Supported efficient solutions at t3                | 18             | 18             | exact   | EXACT (0%) | PASS      | exact LP feasibility test                          |
| Non-supported solutions                            | 3              | 3              | exact   | EXACT (0%) | PASS      |                                                    |
| Non-supported reached by a linear weighting        | 0              | 0              | exact   | EXACT (0%) | PASS      | zero by the supportedness theorem, not by sampling |
| Efficient solutions reached, utopian Chebyshev     | 7              | 7              | exact   | EXACT (0%) | PASS      |                                                    |
| Efficient solutions reached, z_ref = 0 ablation    | 4              | 4              | exact   | EXACT (0%) | PASS      |                                                    |
| Mandate-infeasible scenarios                       | ['D1', 'D5']   | ['D1', 'D5']   | exact   | EXACT (0%) | PASS      |                                                    |
| Reference more robust than greedy under disruption | True           | True           | exact   | EXACT (0%) | PASS      |                                                    |
| P(reference > greedy) over the fuzzy draws         | 1              | 1              | exact   | EXACT (0%) | PASS      |                                                    |
| Reserve margin restoring full scenario feasibility | none tested    | none tested    | exact   | EXACT (0%) | PASS      |                                                    |
| Bound BPV [cost]                                   | 552,233        | 552,233        | exact   | TAB (1%)   | PASS      |                                                    |
| Bound WPV [cost]                                   | 1,478,817      | 1,478,817      | exact   | TAB (1%)   | PASS      |                                                    |
| Bound BPV [ghg]                                    | 2.113e+04      | 2.113e+04      | exact   | TAB (1%)   | PASS      |                                                    |
| Bound WPV [ghg]                                    | 9.285e+04      | 9.285e+04      | exact   | TAB (1%)   | PASS      |                                                    |
| Bound BPV [soc]                                    | 319            | 319            | exact   | TAB (1%)   | PASS      |                                                    |
| Bound WPV [soc]                                    | 117            | 117            | exact   | TAB (1%)   | PASS      |                                                    |
| Bound BPV [nres]                                   | 150            | 150            | exact   | TAB (1%)   | PASS      |                                                    |
| Bound WPV [nres]                                   | 1,800          | 1,800          | exact   | TAB (1%)   | PASS      |                                                    |
| Bound BPV [resp]                                   | 0.2952         | 0.2952         | exact   | TAB (1%)   | PASS      |                                                    |
| Bound WPV [resp]                                   | 0.8311         | 0.8311         | exact   | TAB (1%)   | PASS      |                                                    |
| ULC*_flow ($/t)                                    | 5,657          | 5,657          | exact   | TAB (1%)   | PASS      |                                                    |
| Proposition 1 bound ($/t)                          | 7,521          | 7,521          | exact   | TAB (1%)   | PASS      |                                                    |
| ULC*_sel ($/t)                                     | 8,646          | 8,646          | exact   | TAB (1%)   | PASS      |                                                    |
| P(availability path changes) at sigma = 0.15       | 0.82           | 0.82           | exact   | TAB (1%)   | PASS      |                                                    |
| Mean attainment [oracle]                           | 0.6307         | 0.6307         | exact   | LP (5%)    | PASS      |                                                    |
| Horizon cost [oracle]                              | 4,338,274      | 4,338,274      | exact   | LP (5%)    | PASS      |                                                    |
| Mean attainment [reference]                        | 0.5801         | 0.5801         | exact   | LP (5%)    | PASS      |                                                    |
| Horizon cost [reference]                           | 4,129,321      | 4,129,321      | exact   | LP (5%)    | PASS      |                                                    |
| Mean attainment [greedy]                           | 0.3971         | 0.3971         | exact   | LP (5%)    | PASS      |                                                    |
| Horizon cost [greedy]                              | 4,073,819      | 4,073,819      | exact   | LP (5%)    | PASS      |                                                    |
| Gap ratio (greedy : reference)                     | 4.619          | 4.619          | exact   | LP (5%)    | PASS      |                                                    |
| MC mean difference                                 | 0.1502         | 0.1502         | exact   | LP (5%)    | PASS      |                                                    |
| Disruption mean regret [reference]                 | -0.008478      | -0.008478      | exact   | LP (5%)    | PASS      |                                                    |
| Disruption mean regret [greedy]                    | 0.02172        | 0.02172        | exact   | LP (5%)    | PASS      |                                                    |

## What is and is not claimed

The manuscript's values are held in `manuscript_values.json` and are compared here against `results/`, which `scripts/run_all.py` regenerates from the parameter table. Where the text and the code disagree, the text is written to the computed values; the tolerances are not widened to accommodate a reported figure.

This is a self-consistency check between manuscript and code, not an independent reimplementation. It establishes that every number in Sections 6 and 7 can be regenerated; it does not establish that the model is the right model, which is what the case study and the benchmarks of Section 6.4 are for.

Generated by `scripts/verify.py`. Do not edit by hand.
