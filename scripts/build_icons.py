"""Add icon glyphs (private-use code points) to JetFlex Mono, and build icon-only fonts.

Icon outlines come from the Nerd Fonts "Symbols Only" fonts (MIT; each icon set keeps its own license, see
third_party/nerd-fonts). They are scaled to this family's metrics.
"""
import sys
from pathlib import Path
from fontTools.ttLib import TTFont, newTable
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools import subset

ROOT = Path(__file__).resolve().parent.parent
BUILD, FONTS = ROOT / "build", ROOT / "fonts"
OUT = FONTS / "icons"
MONO_SRC, PROP_SRC = BUILD / "SymbolsNerdFontMono-Regular.ttf", BUILD / "SymbolsNerdFont-Regular.ttf"
CENTER = 365          # icon boxes are centred on this height (half cap height)
BOX_MID = (1638 - 410) / 2   # centre of the source icon box (upm 2048)


def icon_set(src, cell=None, scale=None):
    """Return {glyphname: (glyph, advance)}, {codepoint: glyphname}."""
    f = TTFont(src)
    gs, cm = f.getGlyphSet(), f.getBestCmap()
    s = (cell / 2048.0) if cell else scale
    voff = CENTER - BOX_MID * s
    glyphs, mapping = {}, {}
    for cp, name in cm.items():
        if not (0xE000 <= cp <= 0xF8FF or cp >= 0xF0000 or 0x23FB <= cp <= 0x23FE or cp in (0x2665, 0x26A1, 0x2B58)):
            continue
        rec = DecomposingRecordingPen(gs); gs[name].draw(rec)
        pen = TTGlyphPen(None)
        tr = (s, 0, 0, s, 0, voff)
        if cell and 0xE0B0 <= cp <= 0xE0D7:
            # Powerline shapes fill the whole line height and the full cell width
            from fontTools.pens.boundsPen import BoundsPen
            bp = BoundsPen(gs); gs[name].draw(bp)
            x0, y0, x1, y1 = bp.bounds
            sx, sy = cell / (x1 - x0), 1320.0 / (y1 - y0)
            tr = (sx, 0, 0, sy, -x0 * sx, -300 - y0 * sy)
        rec.replay(TransformPen(pen, tr))
        adv = cell if cell else int(round(f["hmtx"][name][0] * s))
        gname = "nf-" + name
        glyphs[gname] = (pen.glyph(), adv)
        mapping[cp] = gname
    return glyphs, mapping


def add_icons(font, glyphs, mapping):
    glyf, hmtx = font["glyf"], font["hmtx"]
    order = font.getGlyphOrder()
    new = [g for g in glyphs if g not in glyf.glyphs]
    order = order + new
    font.setGlyphOrder(order); glyf.glyphOrder = order
    for name in new:
        g, adv = glyphs[name]
        glyf.glyphs[name] = g
        g.recalcBounds(glyf)
        hmtx[name] = (adv, g.xMin if g.numberOfContours else 0)
    cmap = font["cmap"]
    for t in cmap.tables:
        if t.isUnicode():
            for cp, n in mapping.items():
                if cp <= 0xFFFF or t.format == 12:
                    t.cmap[cp] = n
    if not any(t.format == 12 and t.platformID == 3 for t in cmap.tables):
        t12 = CmapSubtable.newSubtable(12); t12.platformID, t12.platEncID, t12.language = 3, 10, 0
        t12.cmap = dict(font.getBestCmap()); t12.cmap.update(mapping)
        cmap.tables.append(t12)
    font["post"].formatType = 3.0
    if hasattr(font["post"], "extraNames"): font["post"].extraNames = []
    font["post"].mapping = {}
    font["OS/2"].usFirstCharIndex = min(font["OS/2"].usFirstCharIndex, 0x20)
    font["OS/2"].recalcUnicodeRanges(font)
    return font


def rename(font, family, ps_family, sub, ps_sub):
    nm = font["name"]
    ribbi = sub in ("Regular", "Bold", "Italic", "Bold Italic")
    for r in list(nm.names):
        if r.nameID in (1, 2, 3, 4, 6, 16, 17): nm.names.remove(r)
    base = family
    sn = sub
    e = {1: base if ribbi else f"{base} {sn.split(' ')[0]}", 2: sub if ribbi else ("Italic" if "Italic" in sub else "Regular"),
         3: f"0.4;{ps_family}-{ps_sub}", 4: f"{family} {sub}", 6: f"{ps_family}-{ps_sub}"}
    if not ribbi: e[16], e[17] = base, sub
    for i, s in e.items(): nm.setName(s, i, 3, 1, 0x409)
    nm.setName(nm.getDebugName(0) + " Icon glyphs from Nerd Fonts Symbols Only (MIT and per-set licenses).", 0, 3, 1, 0x409)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    mono_glyphs, mono_map = icon_set(MONO_SRC, cell=600)
    prop_glyphs, prop_map = icon_set(PROP_SRC, scale=0.5)
    print("icons:", len(mono_map), len(prop_map))
    # patched Mono: four core styles + all weights optional
    styles = sys.argv[1].split(",") if len(sys.argv) > 1 else ["Regular", "Bold", "Italic", "BoldItalic"]
    for st in styles:
        f = TTFont(FONTS / "mono" / f"JetFlexMono-{st}.ttf")
        add_icons(f, mono_glyphs, mono_map)
        sub = {"BoldItalic": "Bold Italic"}.get(st, st)
        rename(f, "JetFlex Mono Icons", "JetFlexMonoIcons", sub, st)
        f.save(OUT / f"JetFlexMonoIcons-{st}.ttf")
        print("wrote", f"JetFlexMonoIcons-{st}.ttf", (OUT / f"JetFlexMonoIcons-{st}.ttf").stat().st_size)
    # icon-only fonts (use as fallback next to JetFlex Sans or any font)
    for label, gl, mp, fam in (("Mono", mono_glyphs, mono_map, "JetFlex Symbols Mono"), ("Propo", prop_glyphs, prop_map, "JetFlex Symbols")):
        f = TTFont(FONTS / "mono" / "JetFlexMono-Regular.ttf")
        o = subset.Options(); o.layout_features = []; o.hinting = False; o.notdef_outline = True; o.name_IDs = ["*"]
        s = subset.Subsetter(o); s.populate(unicodes=[0x20]); s.subset(f)
        for t in ("GSUB", "GPOS", "GDEF"):
            if t in f: del f[t]
        add_icons(f, gl, mp)
        f["post"].isFixedPitch = 1 if label == "Mono" else 0
        f["OS/2"].panose.bProportion = 9 if label == "Mono" else 0
        rename(f, fam, fam.replace(" ", ""), "Regular", "Regular")
        p = OUT / f"{fam.replace(' ', '')}-Regular.ttf"; f.save(p)
        print("wrote", p.name, p.stat().st_size)


if __name__ == "__main__":
    main()
