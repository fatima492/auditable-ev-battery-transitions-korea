# Reproducibility package

Reference implementation for *Second-life storage and critical-mineral recovery
with auditable network transitions for retired electric-vehicle batteries in
South Korea*.

## Quick start

```bash
pip install -r requirements.txt
make all
make test
```

On Windows, use `python make.py all` and `python make.py test` instead (see
below).

`make all` regenerates the base verification experiments, Korean case-study
reconciliation, supporting analyses, project figures and numerical verification.
`make test` runs the regression suite.

### Windows, macOS or any machine without `make`

`make.py` runs the same targets with plain Python, from any folder:

```text
python -m venv .venv
.venv\Scripts\activate            (macOS/Linux: source .venv/bin/activate)
python -m pip install -r requirements.txt
python make.py all                 results -> figures -> verify
python make.py test
```

`python make.py results`, `figures`, `checkfigs`, `verify` and `clean` match
the Makefile targets. Every script can also be run on its own (for example
with the Run button of an editor); each one finds the package folder from its
own location, so the working directory does not matter. Text files are read
and written as UTF-8 on every platform. The `results` step takes about
20 minutes on a typical laptop, most of it in `scripts/run_all.py`.

The TeX Gyre Termes fonts that the figures use are bundled in
`scripts/assets/fonts/` (GUST Font License) and registered by
`scripts/bundled_fonts.py`, so figures render with the same metrics whether or
not the font is installed on the machine.

Current checked status for this submission:

- **92/92 tracked manuscript quantities pass** the verification harness
  (41 from the submission, 51 added in Revision 1).
- **60 regression tests** (49 from the submission, 11 added in Revision 1).
  In the revision build environment, and on Windows 10 with Python 3.15 and
  the bundled fonts, 55 tests pass. The 5 figure collision tests
  (`tests/test_figure_collisions.py`) report overlaps of a few points between
  the bounding boxes of adjacent text lines and between icons and their
  labels; they are sensitive to the matplotlib version and font metrics and
  fail for the original submission package as well. The figure audit
  (`checkfigs`) reports the same items.
- The conventional availability-mask ablation is exactly equivalent to the
  explicit active-set representation on all four verification periods.
- The Korean source-data repair sensitivity preserves the 11 activations,
  7 deactivations, 4 R5-conditional transitions and the 63,715 t headline
  quantity under the principal duplicate conventions; retaining the duplicate
  leaves a 1,500 t Sejong mass-balance error.

## Revision 1

New analyses answer the reviewers' requests for an energy result, recycling
economics and chemistry evolution. They were specified in
`analysis_plan/ANALYSIS_PLAN_R1.md`, whose SHA-256 hash
(`analysis_plan/ANALYSIS_PLAN_R1.sha256`) was recorded before the code ran;
every departure is logged in `analysis_plan/DEVIATIONS.md`.

| Script | Produces | Manuscript |
|---|---|---|
| `scripts/energy_economics.py` | `results/energy/` A1 capacity fade of the 63,715 t second-life stock; A2 recoverable value by chemistry and route, lead-acid reference, deferral cost; A3 chemistry shift (LFP, sodium-ion); A4 rank correlation by year; A5 interval table; A6 arithmetic checks | Sections 4.4, 5.1-5.3; Tables 7, 10, 11; Fig. 9 |
| `scripts/fig_energy.py` | `figures/png/second_life_energy_economics.png`, `figures/png/rank_correlation_by_year.png` | Fig. 9; Supplementary Fig. S5 |
| `src/devbrsc/energy.py` | fade, throughput and value functions | - |
| `tests/test_energy.py` | 11 regression tests | - |
| `notebooks/Revision1_Colab.ipynb` | re-runs A1-A6, the figures and the harness in Google Colab | - |

Figure changes in Revision 1: Figure 1 panel (a) reduced to three items per box
and relabelled (evidence card: the four activations "fit" eligibility gates;
output card: "selected network"); Sankey stock label enlarged and footer relabelled "aggregate ratio"; period-comparison panel (c)
widened; "DHSS" labels replaced by "active set". The lifecycle and impact-domain
figures moved to the Supplementary Material.

## Verification tolerances

`scripts/verify.py` compares values stored in `manuscript_values.json` with
regenerated outputs. The tolerance classes are fixed by quantity class rather
than selected per result:

| Class | Tolerance | Applies to |
|---|---:|---|
| EXACT | 0% | discrete counts, selected configurations, supported/non-supported partition, infeasible-scenario identities |
| TAB | 1% | quantities computed directly from tabulated parameters |
| LP | 5% | levels inheriting the declared per-arc transport-cost convention |

The harness exits non-zero if any tracked quantity fails. Current result:
**92/92 pass**.

## Main directories

```text
src/devbrsc/            model, rules, flow LP, objectives and experiments
scripts/                experiment, case-study, supporting-analysis and figure scripts
data/reported/          manuscript reference tables used for verification
data/geo/               Korean administrative boundaries used for the map
data/casestudy/         externally sourced workbooks and provenance notes
results/                regenerated verification results
results/casestudy/      Korean reconciliation, transition register and stress tests
results/policy/         conditional 2040 scenario projection
figures/png/            600 dpi PNG figures
figures/icons/          SVG icon inputs to the schematic figures
tests/                  60 regression tests
```

Important generated outputs include:

- `results/availability_mask_ablation.csv`
- `results/casestudy/data_repair_sensitivity.csv`
- `results/casestudy/eol_lhs.csv`
- `results/casestudy/eol_lhs_quantiles.csv`
- `results/casestudy/eol_lhs_sensitivity.csv`
- `results/casestudy/gross_inflow_sensitivity.csv`
- `results/casestudy/second_life_energy_envelope.csv`
- `results/search_validation.csv`
- `results/search_anytime.csv`
- `results/etrans_ablation.csv`
- `results/revenue_variant.csv`
- `RECONCILIATION.md` (top level)

## Evidence boundaries

The package intentionally separates two evidence systems.

**Korean reconstruction.** The Korean component uses the published two-period
solution export and 142 months of vehicle-registration stock for geographical
coverage, flow reconciliation, material accounting, transition classification
and conditional forward scenarios. The source export lacks 19 parameter
families needed to independently re-optimise the complete published model.
`results/casestudy/MISSING_parameters.csv` lists them.

**Controlled verification instance.** Exact-penalty checks, selector
comparisons, scalarisation, availability-mask equivalence, LNS validation,
robustness, disruption and several ablations use the finite four-period
verification instance supplied in the code. These results are not presented as
Korean empirical optimisation results.

The R5 classification is also deliberately conditional: four activations are
consistent with the minimum-service-period interpretation, but the source files
do not contain commissioning records that independently establish the
historical cause.

## Figures

The revised manuscript contains **11 main-text figures plus one appendix figure**, and the Supplementary Material **6 figures (S1–S6)**.
All data-driven quantities used by the figures are regenerated from the
package, and every figure is generated by the figure scripts.
Every figure is written as a 600 dpi PNG in `figures/png/`; the SVG files in
`figures/icons/` are icon inputs to the schematic figures, not figures.

The manuscript itself uses copies of these files in `../1_Paper/figs/` (and the Supplementary Material in `../5_Supplementary/figs/`).

## Case-study data provenance

The two workbooks in `data/casestudy/` are externally sourced and are not
covered by the MIT licence for this package's code. See
`data/casestudy/SOURCES.md` for provenance, licensing, known source defects,
the demand-zone coverage limitation and reconciliation conventions.

## Licensing

Code under `src/`, `scripts/` and `tests/` is MIT-licensed (`LICENSE`). External
case-study data retain the terms of their publishers.

## Repository status

The complete reproducibility package is included directly with the manuscript.
The manuscript's code-availability statement also gives the address of a public
copy. An archival DOI (e.g. Zenodo) can be added to the availability statement
before publication.

## Figure scripts

Figure numbers in this section refer to the scripts' internal numbering from
the first submission (`fig1`, `fig2`, ... in `ae_figures.py`). In the revised
manuscript: framework = Fig. 1, map = Fig. 2, formulation = Fig. 4, constraint
funnel = Fig. 6, Sankey = Fig. 8, controlled instance = Fig. A.1 (12); the
lifecycle figure is Supplementary Fig. S4.

`scripts/ae_figures.py` draws Figures 1 (framework and study overview), 2
(battery lifecycle), 3 (map), 5 (one planning period), 6 (constraint funnel and
availability waterfall, read from `results/trajectory.csv` and
`results/rule_firings.txt`) and 13 (controlled instance, read from
`src/devbrsc/params.py`), all at the 6.5-inch text width so fonts print at their
nominal size. `scripts/fig_material_sankey.py` draws Figure 9. Every manuscript
figure is generated by code; none is produced or edited with an
image-generation model. Icons are glyphs from Font Awesome Free 6.6.0 (icons
CC BY 4.0, font SIL OFL 1.1), vendored in `scripts/assets/` with their
licences. The charging-EV vignette of
Figure 1 is drawn from polygons and ellipses in `scripts/ae_figures.py`.

In Figures 1, 2, 3, 5, 6, 9 and 13 the field is 3:2 (Figure 6) or 8:5 (the
rest) at the text width, the icons are set at a common scale, and every label
is fitted to the card that holds it by `ae_figures.text_w` / `fit`, so no label
can overrun its box at any future edit. Setting `AE_MIN_FS=7.5` reports any
label the fitter had to take below that size, and `AE_MIN_FS=20` prints the
size chosen for every label.

Figure 1 is the exception to the field rule. At 3:2 the four columns of panel
(a) and the five of panel (b) force the qualifying lines below 6.5 pt at the
text width, so its field is 6.5 × 5.6 in. Within it, `card_column` and
`row_column` compute every card's height from its own content and reduce the
column's type size only if the stack would otherwise overrun its panel, so no
label can leave its box; the smallest label in the figure sets at 7.0 pt. Its
in-card section references are set as `§4.1` rather than `Section 4.1` to buy
that width; the panel headers and the manuscript body keep the long form. The
step arrow sets the gutter width in both panels: the panel (b) grid is 11.446
wide on a 1.50 gutter, which pays for an arrow with clear air on both sides.

Several figures place their connectors deliberately. In Figure 2 the repair
loop is labelled from the clear band directly above the arc, each of the four
callouts leaves its own box as a dashed arrow that ends on the ring it
describes, and the R5 arc is drawn as two runs with a gap across the gate
marker so that its dashes clear that marker's arrowhead. In Figure 13 the
second-life node sits above the gap between the evaluation and recycling
columns, so both R5-gated returns have room to read as arrows, and each stage
segment of the strip begins a notch-depth to the left of the segment before, so
the notch closes over the previous tip. The four tiers of Figure 6(a) are set
apart rather than stacked edge to edge, so that the arrow between two tiers has
a gap of its own to sit in; `HGT`, the two ellipse depths and `GAP` fix the
pitch. In Figure 9 each label's leader is drawn on the side its label is on and
touches both the node and the text. The two annotations of Figure 12 end clear
of red ink of their own colour, on the bar's edge rather than inside its fill
and on the curve short of the crossing of two red dashed rules, so that their
heads are visible.

`scripts/check_figures.py` (also `make checkfigs`, and part of `make figures`)
renders all sixteen figures and measures the result rather than trusting the
layout code. It reports nine things: two labels that share space; a label that
leaves the card or chevron it belongs to; a node that runs into a legend panel;
an arrow or connector drawn through a label; an arrowhead whose outline is
dashed, which matplotlib prints as half an arrow; an arrow so short that the
head is all there is to see, judged against its own head size; an arrow that
starts inside one card and ends inside another, rather than running in the
gutter between them; a leader line joined to something at one end and to
nothing at the other; and an arrowhead drawn on ink of its own colour, inside a
bar filled with it or on a rule dashed in it, where it cannot be seen. An
annotation's arrow hangs off the text artist rather than the axes, so the audit
collects arrows from both. The dashed head is why `ae_figures.dash_arrow`
exists: a dashed connector is drawn as two patches on one path, a dashed shaft
and a solid head, because matplotlib applies the line style to the whole patch
and `shrinkA`/`shrinkB` are chord radii rather than arc lengths. An arrowhead
that finishes a routed polyline is not counted as a stub, and a line joined at
neither end is standalone furniture, such as a scale bar, rather than a leader.
Icons are drawn as glyphs, so an icon sitting on a label is caught as a text
collision. Arrow paths are flattened subpath by subpath before testing, so the
shaft and the head are not joined by a line across the figure. Rotated arc
labels, the leader arrows of annotations, and labels with an opaque backing are
discounted, since none of them puts ink on ink. Block arrows are polygons
rather than arrow patches, so the audit finds them by shape and tests their two
ends like any other connector. `tests/test_figure_collisions.py` runs the same
audit, so a later wording change cannot silently push a label onto an icon.

Cross-references and numerical values in these figures follow the manuscript
and `results/`. Every figure script sets the serif family to TeX Gyre Termes
with the STIX maths companion, which is Times-metric and therefore matches the
body text that `cas-sc.cls` sets with `stix`.
