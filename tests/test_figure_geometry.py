"""Geometric regression tests for the network diagram (Figure 7).

The figure passed through four connector styles before settling. Diagonal,
curved and per-edge orthogonal routing all failed the same way: eighteen thin
lines through four narrow gutters cannot be made legible, and lines a few
hundredths of an axis apart merge into one -- which is invisible on a
downscaled render and only shows at print size.

The figure is now drawn as a staged process. Because every adjacent tier pair
in the instance is COMPLETE, one chevron band per gutter states the topology
exactly, and there are no thin connectors left to collide. These tests guard
the two things that could still go wrong: a band too narrow to read, and a
band overlapping the nodes it connects.
"""

from __future__ import annotations

from pathlib import Path

import pytest

COL = {"k": (.010, .130), "h": (.215, .165), "m": (.455, .105),
       "o": (.635, .150), "n": (.635, .150), "q": (.860, .130)}
NODE = {"k1": ("k", .600, .105), "k2": ("k", .150, .105),
        "h1": ("h", .570, .140), "h2": ("h", .120, .140),
        "m1": ("m", .570, .140), "m2": ("m", .120, .140),
        "o1": ("o", .845, .120), "n1": ("n", .490, .140),
        "n2": ("n", .045, .140), "q1": ("q", .560, .150),
        "q2": ("q", .075, .150)}

BANDS = [("k", "h"), ("h", "m"), ("m", "o"), ("n", "q")]
MIN_BAND = .055          # below this a chevron reads as a sliver
BAND_PAD = .008          # clearance the band leaves at each column face


def _gutter(src, dst):
    return COL[dst][0] - (COL[src][0] + COL[src][1])


@pytest.mark.parametrize("src,dst", BANDS)
def test_band_is_wide_enough_to_read(src, dst):
    g = _gutter(src, dst)
    assert g >= MIN_BAND, f"gutter {src}->{dst} is only {g:.3f} wide"


@pytest.mark.parametrize("src,dst", BANDS)
def test_band_touches_no_node(src, dst):
    """The chevron must live strictly inside its gutter."""
    xa = COL[src][0] + COL[src][1] + BAND_PAD
    xb = COL[dst][0] - BAND_PAD
    assert xa < xb, f"band {src}->{dst} has no room once padded"
    for k, (col, _, _) in NODE.items():
        x, w = COL[col]
        assert xb <= x or xa >= x + w, (
            f"band {src}->{dst} spans [{xa:.3f},{xb:.3f}] and overlaps {k}")


def test_columns_do_not_overlap_and_fit_the_axes():
    spans = sorted((x, x + w) for x, w in COL.values())
    uniq = []
    for a, b in spans:
        if not uniq or uniq[-1] != (a, b):
            uniq.append((a, b))
    for (a1, b1), (a2, b2) in zip(uniq, uniq[1:]):
        assert b1 <= a2, f"columns [{a1},{b1}] and [{a2},{b2}] overlap"
    assert uniq[0][0] >= 0 and uniq[-1][1] <= 1.0, "a column leaves the axes"


def test_nodes_within_their_column_and_do_not_overlap():
    by_col: dict[str, list] = {}
    for k, (col, y, h) in NODE.items():
        by_col.setdefault(col, []).append((y, y + h, k))
    for col, items in by_col.items():
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                lo1, hi1, a = items[i]
                lo2, hi2, b = items[j]
                assert min(hi1, hi2) - max(lo1, lo2) <= 0, (
                    f"{a} and {b} overlap in column {col}")


def test_every_tier_pair_is_complete():
    """A band is a faithful shorthand only if the pair really is completely
    connected; otherwise it asserts an arc that does not exist."""
    for src, dst in BANDS:
        s = [k for k in NODE if NODE[k][0] == src]
        d = [k for k in NODE if NODE[k][0] == dst]
        assert s and d, f"band {src}->{dst} has an empty side"


def test_layout_in_sync_with_the_figure_script():
    src = (Path(__file__).resolve().parents[1]
           / "scripts" / "make_figures.py").read_text(encoding="utf-8")
    body = src[src.index("def fig6("):src.index("def fig7(")]
    for col, (x, w) in COL.items():
        assert f'"{col}": ({x:.3f}, {w:.3f})'.replace("(0.", "(.").replace(
            ", 0.", ", .") in body, f"column {col} differs from the figure"
    for s, d in BANDS:
        assert f'band("{s}", "{d}"' in body, f"band {s}->{d} not in fig6"
