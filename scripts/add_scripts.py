"""Merge Thai, Arabic and Persian (shapes and shaping rules from IBM Plex Sans Thai and Arabic, SIL OFL 1.1) into the static fonts.

Runs after the variable fonts are built: the variable fonts carry no Thai (their layout is rebuilt from a
feature file, which cannot hold Thai or Arabic shaping), so these scripts ship in the static fonts and as web subsets.
"""
import sys
from pathlib import Path
from fontTools import subset
from fontTools.merge import Merger
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS, BUILD = ROOT / "fonts", ROOT / "build"
SCRIPTS = {
    "thai": ("fontsource-ibm-plex-sans-thai", "ibm-plex-sans-thai-thai", list(range(0x0E01, 0x0E3B)) + list(range(0x0E3F, 0x0E5C))),
    "arabic": ("fontsource-ibm-plex-sans-arabic", "ibm-plex-sans-arabic-arabic",
               [0x60C, 0x61B, 0x61F, 0x621, 0x622, 0x623, 0x624, 0x625, 0x626, 0x627, 0x628, 0x629, 0x62A, 0x62B, 0x62C, 0x62D, 0x62E, 0x62F]
               + list(range(0x630, 0x656)) + [0x640, 0x66A, 0x66B, 0x66C, 0x66D] + list(range(0x660, 0x66A)) + list(range(0x66E, 0x6D4))
               + list(range(0x6D5, 0x6E0)) + list(range(0x6E5, 0x6FF)) + list(range(0x750, 0x770)) + [0x200C, 0x200D, 0x200E, 0x200F, 0x61C, 0xFDFC]),
}
WEIGHTS = {"Light": 300, "Regular": 400, "Medium": 500, "SemiBold": 600, "Bold": 700}
def part(script, w):
    pkg, stem, codes = SCRIPTS[script]
    out = BUILD / f"{script}-{w}.ttf"
    f = TTFont(ROOT / "src" / pkg / "package/files" / f"{stem}-{w}-normal.woff2")
    f.flavor = None
    o = subset.Options()
    o.layout_features = ["*"]; o.notdef_outline = True; o.glyph_names = True; o.hinting = False; o.name_IDs = ["*"]
    s = subset.Subsetter(o); s.populate(unicodes=codes); s.subset(f)
    f.save(out)
    return out


def weight_of(path):
    stem = path.stem.split("-", 1)[1]
    for name in sorted(WEIGHTS, key=len, reverse=True):
        if stem.startswith(name):
            return WEIGHTS[name]
    return 400   # plain "Italic"


def main():
    have = [k for k, (pkg, _, _) in SCRIPTS.items() if (ROOT / "src" / pkg).exists()]
    if not have:
        print("script sources missing; run scripts/fetch_sources.sh")
        return
    for p in sorted(FONTS.glob("JetFlexSans-*.ttf")):
        if "[" in p.name:
            continue
        w = weight_of(p)
        rev = TTFont(p)["head"].fontRevision
        merged = Merger().merge([str(p)] + [str(part(k, w)) for k in have])
        gl = merged["glyf"]
        ys = [gl[g].yMax for g in merged.getGlyphOrder() if gl[g].numberOfContours]
        yl = [gl[g].yMin for g in merged.getGlyphOrder() if gl[g].numberOfContours]
        merged["head"].fontRevision = rev   # the merge would take the Thai font's revision
        os2 = merged["OS/2"]
        os2.usWinAscent = max(os2.usWinAscent, max(ys))
        os2.usWinDescent = max(os2.usWinDescent, -min(yl))
        os2.recalcUnicodeRanges(merged)
        os2.ulCodePageRange1 |= (1 << 16) | (1 << 6) | (1 << 7)   # Thai, Arabic (cp1256, cp720)
        merged.save(p)
        m2 = TTFont(p); m2.flavor = "woff2"; m2.save(p.with_suffix(".woff2"))
        print("scripts ->", p.name)


if __name__ == "__main__":
    sys.exit(main())
