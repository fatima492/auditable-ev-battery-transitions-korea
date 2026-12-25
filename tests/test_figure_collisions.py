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


@pytest.fixture(scope="module")
def deck():
    import pptx_figures as F
    return F.build()


def test_pptx_text_fits(deck):
    assert [b for f in deck[1] for b in f.audit()] == []


def test_pptx_is_native(deck):
    """Editable means shapes and text: no slide may hold a picture."""
    from pptx.enum.shapes import MSO_SHAPE_TYPE as T

    def walk(shapes):
        for sh in shapes:
            yield sh
            if sh.shape_type == T.GROUP:
                yield from walk(sh.shapes)
    for slide in deck[0].slides:
        kinds = [sh.shape_type for sh in walk(slide.shapes)]
        assert T.PICTURE not in kinds and T.TEXT_BOX in kinds


def test_sankey_balances(deck):
    """Ribbon totals equal the bars they leave, in drawn units."""
    f = next(f for f in deck[1] if f.stem == "material_flow_sankey")
    for k, (_, h) in f.pos.items():
        out = sum(t for s, _, t in f.links if s == k)
        inn = sum(t for _, d, t in f.links if d == k)
        assert abs(max(out, inn) * f.scale - h) < 1e-9
        # the source workbook is rounded to whole tonnes, and its m5 releases
        # 19 t (0.2%) less than it receives; anything larger is a layout error
        assert not (out and inn) or abs(out - inn) < 20.0, (k, inn, out)


def test_reference_attainments(deck):
    """The bars of Figure 1(b) reproduce the tabulated mean attainment."""
    import pptx_figures as F
    _, mu, mean = F.reference(2)
    assert abs(sum(mu.values()) / len(mu) - mean) < 1e-6
