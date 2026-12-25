# Deviations from ANALYSIS_PLAN_R1.md

Each entry: what changed, why, and whether results were seen before the change.

D1 (before any run). A3: the plan did not state a pack mass for sodium-ion
vehicles. Set to 0.45 t per vehicle (equal to NMC; sodium-ion has lower specific
energy than LFP, so a pack of similar range is no lighter). Results not seen.
D2 (before any run). A2: the LHS seed for each chemistry-route pair is
SEED + 10*chemistry index + route index (a first draft used Python's salted
string hash, which is not reproducible across processes). Results not seen.
D3 (after first results). A2 deferral: added one output, the present-value loss
per kWh of usable capacity at entry (in addition to the planned per kWh-year
threshold), so that it can be compared with lifetime second-life values that
the literature reports per kWh. No input, range or method changed.
D4 (after first results; presentation only). A1 capacity trajectory and release
timing are evaluated on a quarter-year grid instead of whole years, so that the
figure shows the continuous fade rather than annual steps. The fade model, its
inputs and every summary statistic except the grid-based ones (capacity at
years 5 and 10 and mean capacity over the first five years) are unchanged;
those three are now read at exact years on the finer grid.
D5 (addition after all planned results were seen). One robustness check outside
the plan: the baseline Weibull lifetime of the supply model is replaced by a
lognormal with the same mean and variance
(`results/casestudy/lifetime_distribution_sensitivity.csv`). No planned
analysis, input or result changed.
D6 (correction after all results were seen). A1: the plan applied one pack
specific energy, 120-180 kWh/t, to the whole second-life stock. That is the NMC
range. LFP packs hold less energy per tonne, and A2 already used 90-130 kWh/t for
them, so A1 now uses 90-130 kWh/t for the LFP part of the stock. The LFP value is
drawn from its own Latin hypercube (SEED + 100), so the draws of the other nine
inputs, and with them every service time, are unchanged. Capacity at entry changes
from 5.35-9.17 to 4.68-8.67 GWh, the median energy delivered from 8.2 to 7.1 TWh
and the median deferral threshold at 5% from 1.31 to 1.52 US$/kWh-year. The
hashed plan itself was not edited.
