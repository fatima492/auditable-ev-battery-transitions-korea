# Reconciliation: manuscript values vs computed values

`scripts/verify.py` compares **92** quantities taken verbatim from the manuscript against the values in `results/`. **92 pass; 0 fail.**

Pass rate by tolerance class: **EXACT (0%)** 22/22; **TAB (1%)** 59/59; **LP (5%)** 11/11.

## Tolerance policy

There are three classes, fixed in `scripts/verify.py` and restated in the manuscript. They are applied by class, never chosen per quantity.

| Class | Tolerance | Applies to |
|:--|:--|:--|
| EXACT | 0% | discrete counts, selected configurations, the supportedness partition, which scenarios are infeasible |
| TAB | 1% | quantities computed directly from the tabulated parameters, with no solver-convention freedom |
| LP | 5% | levels inheriting the per-arc transport-cost convention, which Table 16 gives only as a range |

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
| R1 second-life stock (t)                           | 6.372e+04      | 6.372e+04      | exact   | EXACT (0%) | PASS      |                                                    |
| R1 four R5 arcs sum (t)                            | 6.372e+04      | 6.372e+04      | exact   | EXACT (0%) | PASS      |                                                    |
| R1 energy delivered, median (TWh)                  | 7.1            | 7.117          | +0.24%  | TAB (1%)   | PASS      |                                                    |
| R1 energy delivered, p05 (TWh)                     | 3.72           | 3.716          | -0.11%  | TAB (1%)   | PASS      |                                                    |
| R1 energy delivered, p95 (TWh)                     | 12.3           | 12.27          | -0.24%  | TAB (1%)   | PASS      |                                                    |
| R1 NMC service time median (yr)                    | 3              | 2.979          | -0.71%  | TAB (1%)   | PASS      |                                                    |
| R1 NMC service time p05 (yr)                       | 1.54           | 1.54           | +0.01%  | TAB (1%)   | PASS      |                                                    |
| R1 NMC service time p95 (yr)                       | 5.21           | 5.211          | +0.01%  | TAB (1%)   | PASS      |                                                    |
| R1 LFP service time median (yr)                    | 6.4            | 6.381          | -0.29%  | TAB (1%)   | PASS      |                                                    |
| R1 LFP service time p05 (yr)                       | 3.22           | 3.219          | -0.03%  | TAB (1%)   | PASS      |                                                    |
| R1 LFP service time p95 (yr)                       | 11.6           | 11.64          | +0.34%  | TAB (1%)   | PASS      |                                                    |
| R1 NMC draws in 1-6 yr                             | 0.98           | 0.9795         | -0.05%  | TAB (1%)   | PASS      |                                                    |
| R1 LFP draws above 6 yr                            | 0.56           | 0.5595         | -0.09%  | TAB (1%)   | PASS      |                                                    |
| R1 stock in service after 5 yr                     | 0.31           | 0.3082         | -0.59%  | TAB (1%)   | PASS      |                                                    |
| R1 capacity in service at 5 yr (GWh)               | 1.38           | 1.38           | +0.02%  | TAB (1%)   | PASS      |                                                    |
| R1 nmc622_hydro_central                            | 4,994          | 4,994          | -0.00%  | TAB (1%)   | PASS      |                                                    |
| R1 nmc622_hydro_low                                | 3,185          | 3,185          | -0.01%  | TAB (1%)   | PASS      |                                                    |
| R1 nmc622_hydro_high                               | 8,837          | 8,837          | +0.00%  | TAB (1%)   | PASS      |                                                    |
| R1 nmc622_pyro_central                             | 2,828          | 2,828          | +0.01%  | TAB (1%)   | PASS      |                                                    |
| R1 nmc811_hydro_central                            | 4,431          | 4,431          | +0.00%  | TAB (1%)   | PASS      |                                                    |
| R1 lfp_hydro_central                               | 1,192          | 1,192          | -0.04%  | TAB (1%)   | PASS      |                                                    |
| R1 lfp_hydro_low                                   | 397            | 396.6          | -0.10%  | TAB (1%)   | PASS      |                                                    |
| R1 lfp_hydro_high                                  | 2,807          | 2,807          | +0.00%  | TAB (1%)   | PASS      |                                                    |
| R1 leadacid_central                                | 1,387          | 1,387          | +0.03%  | TAB (1%)   | PASS      |                                                    |
| R1 nmc622_hydro_central_kwh                        | 33.3           | 33.29          | -0.02%  | TAB (1%)   | PASS      |                                                    |
| R1 lfp_hydro_central_kwh                           | 10.8           | 10.83          | +0.30%  | TAB (1%)   | PASS      |                                                    |
| R1 li2co3_parity                                   | 113,323        | 113,323        | -0.00%  | TAB (1%)   | PASS      |                                                    |
| R1 ratio_nmc622_leadacid                           | 3.6            | 3.599          | -0.02%  | TAB (1%)   | PASS      |                                                    |
| R1 ratio_lfp_leadacid                              | 0.86           | 0.8589         | -0.13%  | TAB (1%)   | PASS      |                                                    |
| R1 deferral_5pct_median                            | 1.52           | 1.517          | -0.21%  | TAB (1%)   | PASS      |                                                    |
| R1 deferral_5pct_p05                               | 1.16           | 1.159          | -0.05%  | TAB (1%)   | PASS      |                                                    |
| R1 deferral_5pct_p95                               | 1.93           | 1.934          | +0.23%  | TAB (1%)   | PASS      |                                                    |
| R1 deferral_8pct_median                            | 2.28           | 2.276          | -0.18%  | TAB (1%)   | PASS      |                                                    |
| R1 pv_loss_per_kwh_5pct_median                     | 5.47           | 5.466          | -0.08%  | TAB (1%)   | PASS      |                                                    |
| R1 pv_loss_per_kwh_5pct_p05                        | 3.06           | 3.056          | -0.13%  | TAB (1%)   | PASS      |                                                    |
| R1 pv_loss_per_kwh_5pct_p95                        | 8.65           | 8.651          | +0.02%  | TAB (1%)   | PASS      |                                                    |
| R1 stock_metal_value_musd                          | 233            | 233.4          | +0.17%  | TAB (1%)   | PASS      |                                                    |
| R1 pv_loss_5pct_musd                               | 35.2           | 35.16          | -0.11%  | TAB (1%)   | PASS      |                                                    |
| R1 first year S1 value 10% below S0                | 2,034          | 2,034          | exact   | EXACT (0%) | PASS      |                                                    |
| R1 s1_2030_pct                                     | -3.2           | -3.195         | +0.15%  | TAB (1%)   | PASS      |                                                    |
| R1 s1_2035_pct                                     | -12.9          | -12.91         | -0.04%  | TAB (1%)   | PASS      |                                                    |
| R1 s1_2040_pct                                     | -23.8          | -23.79         | +0.02%  | TAB (1%)   | PASS      |                                                    |
| R1 s2_2040_pct                                     | -29.6          | -29.63         | -0.09%  | TAB (1%)   | PASS      |                                                    |
| R1 s0_value                                        | 3,945          | 3,945          | -0.00%  | TAB (1%)   | PASS      |                                                    |
| R1 s1_2040_lfp_share                               | 0.52           | 0.5227         | +0.53%  | TAB (1%)   | PASS      |                                                    |
| R1 s1_2040_value_musd                              | 278            | 277.7          | -0.11%  | TAB (1%)   | PASS      |                                                    |
| R1 s0_2040_value_musd                              | 375            | 375.3          | +0.07%  | TAB (1%)   | PASS      |                                                    |
| R1 year rho(scale) changes sign                    | 2,035          | 2,035          | exact   | EXACT (0%) | PASS      |                                                    |
| R1 peak year of observed-cohort arisings           | 2,033          | 2,033          | exact   | EXACT (0%) | PASS      |                                                    |
| R1 reference minus greedy attainment               | 0.183          | 0.183          | +0.00%  | LP (5%)    | PASS      |                                                    |
| R1 penalty bound / observed threshold              | 1.33           | 1.329          | -0.04%  | TAB (1%)   | PASS      |                                                    |

## What is and is not claimed

The manuscript's values are held in `manuscript_values.json` and are compared here against `results/`, which `scripts/run_all.py` regenerates from the parameter table. Where the text and the code disagree, the text is written to the computed values; the tolerances are not widened to accommodate a reported figure.

This is a self-consistency check between manuscript and code, not an independent reimplementation. It establishes that every number in Section 5 can be regenerated; it does not establish that the model is the right model, which is what the case study and the benchmarks of Section 5.6 are for.

Generated by `scripts/verify.py`. Do not edit by hand.
