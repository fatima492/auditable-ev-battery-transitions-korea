.PHONY: all install results figures verify paper test checkfigs clean help

help:
	@echo "make install   install Python dependencies"
	@echo "make all       results -> figures -> verify -> paper   (~7 min)"
	@echo "make results   every experiment + case study           (~6 min)"
	@echo "make figures   regenerate project figure outputs"
	@echo "make checkfigs audit every figure for label collisions"
	@echo "make verify    compare reproduction against reported values"
	@echo "make test      run the regression tests"
	@echo "make clean     remove build artefacts"

install:
	python -m pip install -r requirements.txt

results:
	python scripts/run_all.py
	python scripts/build_casestudy.py data/casestudy results/casestudy
	python scripts/check_faithfulness.py data/casestudy results/casestudy
	python scripts/supporting_analyses.py
	python scripts/energy_economics.py   # Revision 1: A1-A6 (analysis_plan/ANALYSIS_PLAN_R1.md)

figures:
	python scripts/make_figures.py
	python scripts/redesign_schematics.py
	python scripts/redesign_data_network_map.py
	python scripts/flourish_figures.py
	python scripts/fig_material_sankey.py
	python scripts/fig_energy.py
	python scripts/ae_figures.py   # last: Figures 1, 2 and 13 supersede earlier drafts
	python scripts/check_figures.py
	@echo "copy figures/png/*.png into ../1_Paper/figs/ to update the manuscript"

checkfigs:
	python scripts/check_figures.py

verify:
	python scripts/verify.py


test:
	python -m pytest tests/ -q

all: results figures verify

clean:
	find . -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache
