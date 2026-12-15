"""Register the vendored TeX Gyre Termes fonts with matplotlib.

The figure scripts set the serif family to TeX Gyre Termes. When that font
is not installed system-wide (the usual case on Windows and macOS),
matplotlib silently falls back to DejaVu Serif, which is wider, so labels
overrun their cards and the figure audit and collision tests fail. Importing
this module adds the copies in scripts/assets/fonts/ (GUST Font License, see
GUST-FONT-LICENSE.txt there) to matplotlib's font list, so every machine
draws the figures with the same metrics.
"""
from pathlib import Path

from matplotlib import font_manager

FONT_DIR = Path(__file__).resolve().parent / "assets" / "fonts"


def register():
    names = {f.name for f in font_manager.fontManager.ttflist}
    if "TeX Gyre Termes" in names:
        return
    for f in sorted(FONT_DIR.glob("*.otf")):
        font_manager.fontManager.addfont(str(f))


register()
