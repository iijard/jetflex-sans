"""Symbols (arrows, math, box drawing, blocks, super/subscripts, currency ...) from the full JetBrains Mono release.

The Fontsource packages only ship text subsets, so these ranges are taken from the official release zip that
fetch_sources.sh downloads to build/jbm-full.
"""
from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
FULL = ROOT / "build/jbm-full/fonts/variable"
RANGES = [(0x2070, 0x209F), (0x20A0, 0x20CF), (0x2100, 0x218F), (0x2190, 0x21FF), (0x2200, 0x22FF),
          (0x2300, 0x23FF), (0x2500, 0x259F), (0x25A0, 0x25FF), (0x2600, 0x26FF), (0x2700, 0x27BF),
          (0x2900, 0x297F), (0x2B00, 0x2BFF), (0xE0A0, 0xE0A3)]


def available():
    return (FULL / "JetBrainsMono[wght].ttf").exists()


def symbols_part(wght, italic, have):
    """A static instance holding the symbol ranges that `have` (a set of code points) does not cover yet."""
    p = FULL / ("JetBrainsMono-Italic[wght].ttf" if italic else "JetBrainsMono[wght].ttf")
    f = TTFont(p)
    cm = f.getBestCmap()
    want = [c for a, b in RANGES for c in range(a, b + 1) if c in cm and c not in have]
    if not want:
        return None
    g = instancer.instantiateVariableFont(f, {"wght": wght}, inplace=False)
    o = subset.Options()
    o.layout_features = []
    o.glyph_names = True
    o.notdef_outline = True
    o.hinting = False
    o.name_IDs = ["*"]
    s = subset.Subsetter(o)
    s.populate(unicodes=want)
    s.subset(g)
    return g
