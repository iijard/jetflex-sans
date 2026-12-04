"""Convert static TTFs to CFF-flavoured OTF (lossless quadratic -> cubic)."""
import sys
from pathlib import Path
from fontTools.ttLib import TTFont, newTable
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.cu2quPen import Cu2QuPen  # noqa: F401 (kept for symmetry)
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib.tables._g_l_y_f import Glyph

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"


def convert(src: Path):
    f = TTFont(src)
    gs = f.getGlyphSet()
    order = f.getGlyphOrder()
    charstrings = {}
    for name in order:
        pen = T2CharStringPen(gs[name].width, gs)
        gs[name].draw(pen)
        charstrings[name] = pen.getCharString()
    nm = f["name"]
    ps = nm.getDebugName(6)
    fb = FontBuilder(f["head"].unitsPerEm, isTTF=False)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(f.getBestCmap())
    fb.setupCFF(ps, {"FullName": nm.getDebugName(4), "FamilyName": nm.getDebugName(1), "Weight": nm.getDebugName(2) or "Regular"}, charstrings, {})
    fb.setupHorizontalMetrics({n: f["hmtx"][n] for n in order})
    h = f["hhea"]
    fb.setupHorizontalHeader(ascent=h.ascent, descent=h.descent, lineGap=h.lineGap)
    fb.setupNameTable({})
    fb.font["name"] = f["name"]
    for t in ("OS/2", "post", "head", "GPOS", "GDEF", "gasp"):
        if t in f:
            fb.font[t] = f[t]
    fb.font["head"].glyphDataFormat = 0
    post = fb.font["post"]; post.formatType = 3.0; post.glyphOrder = None
    for t in ("maxp",):
        pass
    out = src.with_suffix(".otf")
    fb.save(out)
    try:
        import cffsubr
        g = TTFont(out); cffsubr.subroutinize(g); g.save(out)
    except ImportError:
        pass
    print("wrote", out.name, out.stat().st_size)


if __name__ == "__main__":
    for p in sorted(FONTS.glob("JetFlexSans-*.ttf")):
        convert(p)
