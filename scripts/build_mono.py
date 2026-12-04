"""Build JetFlex Mono, the fixed-width companion of JetFlex Sans.

Same letter shapes, weights and metrics as the Sans (both come from JetBrains Mono), kept fixed-width with
programming ligatures, Latin / Latin Extended / Vietnamese / Greek / Cyrillic coverage, renamed as a family
of its own. Run after scripts/fetch_sources.sh.
"""
import sys
from pathlib import Path
from fontTools.ttLib import TTFont, newTable
from fontTools.varLib import instancer
from fontTools.merge import Merger

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src/fontsource-variable-jetbrains-mono-5.3.0/package/files"
BUILD, OUT = ROOT / "build", ROOT / "fonts" / "mono"
FAMILY, PS, AUTHOR, VERSION = "JetFlex Mono", "JetFlexMono", "JD", "0.4"
STYLES = {300: "Light", 400: "Regular", 500: "Medium", 600: "SemiBold", 700: "Bold"}
SUBSETS = ["latin", "latin-ext", "vietnamese", "greek", "cyrillic", "cyrillic-ext"]


def load(p):
    f = TTFont(p); f.flavor = None; return f


def source(w, italic):
    parts = []
    for s in SUBSETS:
        p = SRC / f"jetbrains-mono-{s}-wght-{'italic' if italic else 'normal'}.woff2"
        parts.append(instancer.instantiateVariableFont(load(p), {"wght": w}, inplace=False))
    base = BUILD / "mono"; base.mkdir(exist_ok=True, parents=True)
    paths = []
    for i, f in enumerate(parts):
        p = base / f"part{i}.ttf"; f.save(p); paths.append(str(p))
    sys.path.insert(0, str(ROOT / "scripts"))
    import jbmfull
    if jbmfull.available():
        have = set()
        for f in parts:
            have |= set(f.getBestCmap())
        sp = jbmfull.symbols_part(w, italic, have)
        if sp is not None:
            p = base / "partS.ttf"; sp.save(p); paths.append(str(p))
    m = Merger(); m.options.drop_tables += ["STAT"]
    return m.merge(paths)


def names(font, w, italic):
    sn = STYLES[w]
    sub = (sn + " Italic" if sn != "Regular" else "Italic") if italic else sn
    ribbi = sn in ("Regular", "Bold")
    ps = f"{PS}-{sub.replace(' ', '')}"
    nm = font["name"]
    for r in list(nm.names):
        if r.nameID in range(0, 26) and r.nameID not in (): nm.removeNames(nameID=r.nameID)
    for r in list(nm.names):
        if r.platformID == 1: nm.names.remove(r)
    e = {0: "Copyright 2020 The JetBrains Mono Project Authors (https://github.com/JetBrains/JetBrainsMono). "
            f"Modifications copyright 2026 {AUTHOR}.",
         1: FAMILY if ribbi else f"{FAMILY} {sn}", 2: sub if ribbi else ("Italic" if italic else "Regular"),
         3: f"{VERSION};{ps}", 4: f"{FAMILY} {sub}", 5: f"Version {VERSION}", 6: ps,
         13: "This Font Software is licensed under the SIL Open Font License, Version 1.1. "
             "This license is available with a FAQ at https://openfontlicense.org",
         14: "https://openfontlicense.org"}
    if not ribbi: e[16], e[17] = FAMILY, sub
    for i, s in e.items(): nm.setName(s, i, 3, 1, 0x409)
    os2 = font["OS/2"]; os2.usWeightClass = w
    sel = os2.fsSelection & ~(1 | 32 | 64); mac = font["head"].macStyle & ~3
    if w >= 700: sel |= 32; mac |= 1
    elif not italic: sel |= 64
    if italic: sel |= 1; mac |= 2
    os2.fsSelection, font["head"].macStyle = sel, mac
    font["head"].fontRevision = float(VERSION)
    font["post"].isFixedPitch = 1
    return font, f"{PS}-{sub.replace(' ', '')}"


def flatten_nested(font):
    """Composite glyphs that point at other composites are decomposed (some tools reject nested components)."""
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    glyf = font["glyf"]; gs = font.getGlyphSet()
    todo = [n for n in font.getGlyphOrder() if glyf[n].isComposite()
            and any(glyf[c.glyphName].isComposite() for c in glyf[n].components)]
    for n in todo:
        rec = DecomposingRecordingPen(gs); gs[n].draw(rec)
        pen = TTGlyphPen(None); rec.replay(pen)
        glyf[n] = pen.glyph()
    return len(todo)


def fit_win_metrics(font):
    """Make the Windows clipping box cover every glyph (the symbol ranges reach above and below the text line)."""
    glyf = font["glyf"]
    ys, yn = [], []
    for n in font.getGlyphOrder():
        g = glyf[n]
        if g.numberOfContours:
            g.recalcBounds(glyf)
            ys.append(g.yMax); yn.append(g.yMin)
    os2 = font["OS/2"]
    os2.usWinAscent = max(os2.usWinAscent, max(ys))
    os2.usWinDescent = max(os2.usWinDescent, -min(yn))


def sort_layout(font):
    """Merged GSUB/GPOS may list scripts/languages/features out of tag order; browsers warn about that."""
    for t in ("GSUB", "GPOS"):
        if t not in font: continue
        tab = font[t].table
        fl = tab.FeatureList
        order = sorted(range(len(fl.FeatureRecord)), key=lambda i: fl.FeatureRecord[i].FeatureTag)
        remap = {old: new for new, old in enumerate(order)}
        fl.FeatureRecord = [fl.FeatureRecord[i] for i in order]
        sl = tab.ScriptList
        sl.ScriptRecord.sort(key=lambda r: r.ScriptTag)
        for sr in sl.ScriptRecord:
            ls = ([sr.Script.DefaultLangSys] if sr.Script.DefaultLangSys else []) + [l.LangSys for l in sr.Script.LangSysRecord]
            sr.Script.LangSysRecord.sort(key=lambda r: r.LangSysTag)
            for l in ls:
                l.FeatureIndex = sorted(remap[i] for i in l.FeatureIndex)
                if l.ReqFeatureIndex != 0xFFFF: l.ReqFeatureIndex = remap[l.ReqFeatureIndex]
        fv = getattr(tab, "FeatureVariations", None)
        if fv:
            for rec in fv.FeatureVariationRecord:
                for sub in rec.FeatureTableSubstitution.SubstitutionRecord:
                    sub.FeatureIndex = remap[sub.FeatureIndex]
        # dedupe identical (tag, lookups) language entries are left as is


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    only = [int(x) for x in (sys.argv[1].split(",") if len(sys.argv) > 1 else STYLES)]
    for italic in (False, True):
        for w in only:
            f = source(w, italic)
            for t in ("gasp",): 
                if t in f: del f[t]
            gasp = newTable("gasp"); gasp.version = 1; gasp.gaspRange = {0xFFFF: 0x000F}; f["gasp"] = gasp
            f, fn = names(f, w, italic)
            sort_layout(f)
            flatten_nested(f)
            fit_win_metrics(f)
            f.save(OUT / f"{fn}.ttf")
            g = TTFont(OUT / f"{fn}.ttf"); g.flavor = "woff2"; g.save(OUT / f"{fn}.woff2")
            print("wrote", fn, (OUT / f"{fn}.ttf").stat().st_size)




def variable(italic=False):
    from fontTools.designspaceLib import DesignSpaceDocument, AxisDescriptor, SourceDescriptor, InstanceDescriptor
    from fontTools.varLib import build as vb
    from fontTools.otlLib.builder import buildStatTable
    ds = DesignSpaceDocument()
    ax = AxisDescriptor(); ax.name, ax.tag, ax.minimum, ax.default, ax.maximum = "Weight", "wght", 300, 400, 700
    ax.map = [(w, w) for w in STYLES]; ds.addAxis(ax)
    vdir = BUILD / "mono-vf"; vdir.mkdir(exist_ok=True)
    for w, n in STYLES.items():
        fn = n if not italic else (n + "Italic" if n != "Regular" else "Italic")
        f = TTFont(OUT / f"{PS}-{fn}.ttf")
        for t in ("gasp", "prep", "STAT"):
            if t in f: del f[t]
        path = vdir / f"m{w}{'i' if italic else ''}.ttf"; f.save(path)
        sd = SourceDescriptor(); sd.path = str(path); sd.name = f"m{w}"; sd.location = {"Weight": w}; sd.styleName = n
        ds.addSource(sd)
        i = InstanceDescriptor(); i.name = n; i.styleName = n; i.location = {"Weight": w}; ds.addInstance(i)
    vf = vb(ds)[0]
    nm = vf["name"]
    ref = TTFont(OUT / f"{PS}-{'Italic' if italic else 'Regular'}.ttf")["name"]
    for r in list(nm.names):
        if r.nameID in (1, 2, 3, 4, 6, 16, 17) or r.platformID == 1: nm.names.remove(r)
    sub = "Italic" if italic else "Regular"
    for i in (0, 5, 13, 14): nm.setName(ref.getDebugName(i), i, 3, 1, 0x409)
    nm.setName(FAMILY, 1, 3, 1, 0x409); nm.setName(sub, 2, 3, 1, 0x409)
    nm.setName(f"{FAMILY} {sub}" if italic else FAMILY, 4, 3, 1, 0x409)
    nm.setName(f"{PS}-{sub}", 6, 3, 1, 0x409); nm.setName(f"{VERSION};{PS}-{sub}", 3, 3, 1, 0x409)
    for inst in vf["fvar"].instances:
        inst.subfamilyNameID = nm.addName(STYLES.get(int(inst.coordinates["wght"]), "?") + (" Italic" if italic else ""), platforms=((3, 1, 0x409),))
    for a in vf["fvar"].axes: a.axisNameID = nm.addName("Weight", platforms=((3, 1, 0x409),))
    buildStatTable(vf, [dict(tag="wght", name="Weight", values=[dict(value=w, name=n, flags=2 if w == 400 and not italic else 0, **({"linkedValue": 700} if w == 400 else {})) for w, n in STYLES.items()])], elidedFallbackName=2)
    sort_layout(vf)
    fit_win_metrics(vf)
    gasp = newTable("gasp"); gasp.version = 1; gasp.gaspRange = {0xFFFF: 0x000F}; vf["gasp"] = gasp
    from fontTools.ttLib.tables import ttProgram
    prep = newTable("prep"); prog = ttProgram.Program(); prog.fromBytecode(bytes([0xB8, 0x01, 0xFF, 0x85, 0xB0, 0x04, 0x8D])); prep.program = prog; vf["prep"] = prep
    vf["post"].isFixedPitch = 1
    vf["name"].names = [r for r in vf["name"].names if r.platformID != 1]
    out = OUT / f"{PS}{'-Italic' if italic else ''}[wght].ttf"; vf.save(out)
    g = TTFont(out); g.flavor = "woff2"; g.save(out.with_suffix(".woff2"))
    print("wrote", out.name, out.stat().st_size, "woff2", out.with_suffix(".woff2").stat().st_size)


if __name__ == "__main__":
    if "--variable" in sys.argv:
        variable(False); variable(True)
    else:
        main()
