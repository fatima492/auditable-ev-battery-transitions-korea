"""Cross-platform stand-in for the Makefile (Windows has no `make`).

Usage (from this folder, with the virtual environment active):

    python make.py all        results -> figures -> verify
    python make.py results    every experiment + case study
    python make.py figures    regenerate project figure outputs
    python make.py checkfigs  audit every figure for label collisions
    python make.py verify     compare reproduction against reported values
    python make.py test       run the regression tests
    python make.py install    install Python dependencies
    python make.py clean      remove build artefacts

Each step runs with the interpreter that runs this file, from this folder,
with UTF-8 I/O, and stops at the first failing step, as `make` does. The one
exception is the figure audit inside `figures`/`all`: its findings are
printed but do not stop `all` before `verify` (use `checkfigs` for a strict
run).
"""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = sys.executable
ADVISORY = "<advisory>"   # step whose failure is reported but does not stop the run

TARGETS = {
    "install": [["-m", "pip", "install", "-r", "requirements.txt"]],
    "results": [
        ["scripts/run_all.py"],
        ["scripts/build_casestudy.py", "data/casestudy", "results/casestudy"],
        ["scripts/check_faithfulness.py", "data/casestudy", "results/casestudy"],
        ["scripts/supporting_analyses.py"],
        ["scripts/energy_economics.py"],
    ],
    "figures": [
        ["scripts/make_figures.py"],
        ["scripts/redesign_schematics.py"],
        ["scripts/redesign_data_network_map.py"],
        ["scripts/flourish_figures.py"],
        ["scripts/fig_material_sankey.py"],
        ["scripts/fig_energy.py"],
        ["scripts/ae_figures.py"],
        ["scripts/check_figures.py", ADVISORY],
    ],
    "checkfigs": [["scripts/check_figures.py"]],
    "verify": [["scripts/verify.py"]],
    "test": [["-m", "pytest", "tests/", "-q"]],
}
TARGETS["all"] = TARGETS["results"] + TARGETS["figures"] + TARGETS["verify"]


def clean():
    for p in ROOT.rglob("__pycache__"):
        if ".venv" not in p.parts:
            shutil.rmtree(p, ignore_errors=True)
    shutil.rmtree(ROOT / ".pytest_cache", ignore_errors=True)
    print("cleaned")


def run(target):
    if target == "clean":
        return clean()
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
               MPLBACKEND="Agg")
    for step in TARGETS[target]:
        advisory = ADVISORY in step
        step = [s for s in step if s != ADVISORY]
        print(f"\n>>> python {' '.join(step)}", flush=True)
        t0 = time.time()
        rc = subprocess.call([PY, *step], cwd=ROOT, env=env)
        if rc != 0 and advisory:
            print(f"make.py: {' '.join(step)} reported issues (exit {rc}); "
                  "continuing. Run `python make.py checkfigs` to see them.")
        elif rc != 0:
            sys.exit(f"make.py: step failed (exit {rc}): {' '.join(step)}")
        print(f"<<< done in {time.time() - t0:.0f} s", flush=True)
    if target == "figures":
        print("copy figures/png/*.png into ../1_Paper/figs/ to update the manuscript")


if __name__ == "__main__":
    args = sys.argv[1:] or ["help"]
    if args[0] in ("help", "-h", "--help") or any(a not in TARGETS and a != "clean" for a in args):
        print(__doc__)
        sys.exit(0 if args[0] in ("help", "-h", "--help") else 2)
    for a in args:
        run(a)
