"""Every label must sit inside its own box, and no two may share space.

The schematic figures are laid out in code, so a wording change can push a
label onto an icon or past a card edge without anything failing. This test
renders the code-drawn figures and measures the result, which is what
`scripts/check_figures.py` does interactively.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import check_figures as C  # noqa: E402
import ae_figures as A  # noqa: E402


@pytest.mark.parametrize("key", sorted(A.FIGS))
def test_no_collisions(key, monkeypatch, tmp_path):
    counted = {}

    def hooked(fig, stem):
        counted[stem] = C.audit(fig, stem)
        import matplotlib.pyplot as plt
        plt.close(fig)

    monkeypatch.setattr(A, "emit", hooked)
    A.FIGS[key]()
    assert counted, f"{key} drew nothing"
    for stem, n in counted.items():
        assert n == 0, f"{stem}: {n} layout collision(s); run check_figures.py"


def test_sankey_no_collisions(monkeypatch):
    import fig_material_sankey as S
    counted = {}

    def hooked(fig, stem):
        counted[stem] = C.audit(fig, stem)
        import matplotlib.pyplot as plt
        plt.close(fig)

    monkeypatch.setattr(S, "emit", hooked)
    S.draw()
    for stem, n in counted.items():
        assert n == 0, f"{stem}: {n} layout collision(s); run check_figures.py"
