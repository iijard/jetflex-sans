"""OpenType layout features built from the glyphs already in the font.

make_glyphs(font) adds the few alternate glyphs (numerators, denominators, caps-height punctuation);
add_gsub(font) writes the substitution features: sups, subs, sinf, numr, dnom, frac and case.
"""
import math
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

DIGIT_NAMES = "zero one two three four five six seven eight nine".split()
SUP = [0x2070, 0xB9, 0xB2, 0xB3] + list(range(0x2074, 0x207A))
SUB = list(range(0x2080, 0x208A))
CASE_CODES = [ord(c) for c in "-–—«»‹›·•"] + [0x2212]
NUM_SCALE, NUM_RISE = 0.62, 300
CASE_SHIFT = 90


def _names(font, codes):
    cm = font.getBestCmap()
    return [cm.get(c) for c in codes]


def _transformed(font, name, sx, sy, dx, dy):
    gs = font.getGlyphSet()
    rec = DecomposingRecordingPen(gs)
    gs[name].draw(rec)
    pen = TTGlyphPen(None)
    rec.replay(TransformPen(pen, (sx, 0, 0, sy, dx, dy)))
    return pen.glyph()


def _add(font, name, glyph, adv):
    order = list(font.getGlyphOrder())
    if name not in order:
        order.append(name)
        font.setGlyphOrder(order)
    glyf = font["glyf"]
    glyf.glyphs[name] = glyph
    glyf.glyphOrder = order
    glyph.recalcBounds(glyf)
    font["hmtx"][name] = (adv, glyph.xMin if glyph.numberOfContours else 0)
    if "post" in font and hasattr(font["post"], "extraNames"):
        pass


def add_alt_zero(font, wght, italic):
    """Slashed zero for the `zero` feature, taken from the full JetBrains Mono release and fitted to our zero."""
    import jbmfull
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    if not jbmfull.available():
        return
    src = jbmfull.FULL / ("JetBrainsMono-Italic[wght].ttf" if italic else "JetBrainsMono[wght].ttf")
    inst = instancer.instantiateVariableFont(TTFont(src), {"wght": wght}, inplace=False)
    gs = inst.getGlyphSet()
    if "zero.zero" not in gs:
        return
    zero = font.getBestCmap()[0x30]
    ours = BoundsPen(font.getGlyphSet()); font.getGlyphSet()[zero].draw(ours)
    alt = BoundsPen(gs); gs["zero.zero"].draw(alt)
    (ox0, oy0, ox1, oy1), (ax0, ay0, ax1, ay1) = ours.bounds, alt.bounds
    sx, sy = (ox1 - ox0) / (ax1 - ax0), (oy1 - oy0) / (ay1 - ay0)
    rec = DecomposingRecordingPen(gs); gs["zero.zero"].draw(rec)
    pen = TTGlyphPen(None)
    rec.replay(TransformPen(pen, (sx, 0, 0, sy, ox0 - ax0 * sx, oy0 - ay0 * sy)))
    _add(font, "zero.zero", pen.glyph(), font["hmtx"][zero][0])


def make_glyphs(font):
    cm = font.getBestCmap()
    angle = -(font["post"].italicAngle or 0.0)
    slope = math.tan(math.radians(angle))
    digits = [cm.get(ord(str(i))) for i in range(10)]
    if not all(digits):
        return
    for i, n in enumerate(digits):
        adv = font["hmtx"][n][0]
        for suffix, rise in ((".numr", NUM_RISE), (".dnom", 0)):
            g = _transformed(font, n, NUM_SCALE, NUM_SCALE, 0, rise)
            # keep italic slant aligned with the baseline when the glyph is lifted
            if rise and slope:
                g = _transformed(font, n, NUM_SCALE, NUM_SCALE, rise * slope, rise)
            _add(font, n + suffix, g, round(adv * NUM_SCALE) + 20)
    for code in CASE_CODES:
        n = cm.get(code)
        if n:
            g = _transformed(font, n, 1, 1, CASE_SHIFT * slope, CASE_SHIFT)
            _add(font, n + ".case", g, font["hmtx"][n][0])


def add_gsub(font):
    cm = font.getBestCmap()
    digits = [cm.get(ord(str(i))) for i in range(10)]
    if not all(digits):
        return
    order = set(font.getGlyphOrder())
    sup, sub = _names(font, SUP), _names(font, SUB)
    num = [d + ".numr" for d in digits]
    den = [d + ".dnom" for d in digits]
    fea = ["languagesystem DFLT dflt;", "languagesystem latn dflt;", "languagesystem grek dflt;", "languagesystem cyrl dflt;"]
    def pairs(src, dst):
        return " ".join(f"sub {s} by {d};" for s, d in zip(src, dst) if s and d and s in order and d in order)
    fea.append(f"feature sups {{ {pairs(digits, sup)} }} sups;")
    fea.append(f"feature subs {{ {pairs(digits, sub)} }} subs;")
    fea.append(f"feature sinf {{ {pairs(digits, sub)} }} sinf;")
    fea.append(f"feature numr {{ {pairs(digits, num)} }} numr;")
    fea.append(f"feature dnom {{ {pairs(digits, den)} }} dnom;")
    cs = [(cm[c], cm[c] + ".case") for c in CASE_CODES if c in cm and cm[c] + ".case" in order]
    if cs:
        fea.append("feature case { " + " ".join(f"sub {a} by {b};" for a, b in cs) + " } case;")
    if "zero.zero" in order:
        fea.append("feature zero { sub zero by zero.zero; } zero;")
    dg = " ".join(digits)
    fea.append(f"@dig = [{dg}];")
    fea.append(f"lookup FracNum {{ {pairs(digits, num)} }} FracNum;")
    fea.append(f"lookup FracDen {{ {pairs(digits, den)} }} FracDen;")
    rules = []
    for a in (3, 2, 1):
        for b in (3, 2, 1):
            left = " ".join("@dig' lookup FracNum" for _ in range(a))
            right = " ".join("@dig' lookup FracDen" for _ in range(b))
            rules.append(f"sub {left} slash' {right};")
    fea.append("feature frac { " + " ".join(rules) + " } frac;")
    addOpenTypeFeaturesFromString(font, "\n".join(fea), tables=["GSUB"])
