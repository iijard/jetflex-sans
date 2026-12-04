"""Build JetFlexSans[wght].ttf from the five static weights (same outlines, interpolated)."""
import json, sys, unicodedata
from pathlib import Path
from fontTools.ttLib import TTFont, newTable
from fontTools.designspaceLib import DesignSpaceDocument, AxisDescriptor, SourceDescriptor, InstanceDescriptor
from fontTools.varLib import build as vb
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.otlLib.builder import buildStatTable

ROOT = Path(__file__).resolve().parent.parent
FONTS, BUILD = ROOT / "fonts", ROOT / "build"
W = {300: "Light", 400: "Regular", 500: "Medium", 600: "SemiBold", 700: "Bold"}
FAMILY, PS = "JetFlex Sans", "JetFlexSans"


def make(italic=False):
    suffix = "Italic" if italic else ""
    vdir = BUILD / ("vf-italic" if italic else "vf"); vdir.mkdir(parents=True, exist_ok=True)
    ds = DesignSpaceDocument()
    ax = AxisDescriptor(); ax.name, ax.tag, ax.minimum, ax.default, ax.maximum = "Weight", "wght", 300, 400, 700
    ax.map = [(w, w) for w in W]
    ds.addAxis(ax)
    for w, n in W.items():
        name = n if not italic else (n + "Italic" if n != "Regular" else "Italic")
        f = TTFont(FONTS / f"{PS}-{name}.ttf")
        for t in ("GPOS", "GSUB", "GDEF", "gasp", "prep", "STAT"):
            if t in f: del f[t]
        # drop hinting remnants
        for t in ("fpgm", "cvt ", "prep"):
            if t in f: del f[t]
        path = vdir / f"m{w}.ttf"; f.save(path)
        s = SourceDescriptor(); s.path = str(path); s.name = f"m{w}"; s.location = {"Weight": w}
        s.styleName = n
        if w == 400: s.copyInfo = True
        ds.addSource(s)
        i = InstanceDescriptor(); i.name = n; i.styleName = n; i.location = {"Weight": w}; ds.addInstance(i)
    vf, _, _ = vb(ds, optimize=True)[:3] if False else (vb(ds)[0], None, None)
    # kerning: variable values, union of pairs
    sets = {w: json.loads((BUILD / f"kern{'-italic' if italic else ''}-{w}.json").read_text()) for w in W}
    allpairs = sorted(sets[400])
    cm = vf.getBestCmap()
    sys.path.insert(0, str(Path(__file__).parent))
    from kernfea import add_kern
    import features
    add_kern(vf, {(p[0], p[1]): v for p, v in sets[400].items()})
    features.add_gsub(vf)
    # names
    nm = vf["name"]
    for r in list(nm.names):
        if r.nameID in (1, 2, 3, 4, 6, 16, 17) or r.nameID >= 256: nm.removeNames(nameID=r.nameID)
    sub = "Italic" if italic else "Regular"
    ref = TTFont(FONTS / f"{PS}-{'Italic' if italic else 'Regular'}.ttf")["name"]
    for i in (0, 5, 13, 14):
        v = ref.getDebugName(i)
        if v: nm.setName(v, i, 3, 1, 0x409)
    nm.setName(FAMILY, 1, 3, 1, 0x409); nm.setName(sub, 2, 3, 1, 0x409)
    nm.setName(f"{FAMILY} {sub}" if sub != "Regular" else FAMILY, 4, 3, 1, 0x409)
    nm.setName(f"{PS}-{sub}", 6, 3, 1, 0x409); nm.setName(f"{ref.getDebugName(5).split()[-1]};{PS}-{sub}", 3, 3, 1, 0x409)
    # fvar instance names
    for inst in vf["fvar"].instances:
        w = int(inst.coordinates["wght"]); n = W.get(w, str(w))
        inst.subfamilyNameID = nm.addName(n + (" Italic" if italic else ""), platforms=((3, 1, 0x409),))
    for a in vf["fvar"].axes: a.axisNameID = nm.addName("Weight", platforms=((3, 1, 0x409),))
    buildStatTable(vf, [dict(tag="wght", name="Weight", values=[
        dict(value=w, name=n, flags=2 if w == 400 and not italic else 0, **({"linkedValue": 700} if w == 400 else {})) for w, n in W.items()])]
        + ([dict(tag="ital", name="Italic", values=[dict(value=1, name="Italic")])] if False else []), elidedFallbackName=2)
    for r in list(nm.names):
        if r.platformID == 1: nm.names.remove(r)
    from fontTools.ttLib.tables import ttProgram
    prep = newTable('prep'); prog = ttProgram.Program(); prog.fromBytecode(bytes([0xB8, 0x01, 0xFF, 0x85, 0xB0, 0x04, 0x8D])); prep.program = prog; vf['prep'] = prep
    os2 = vf["OS/2"]; os2.usWeightClass = 400
    gasp = newTable("gasp"); gasp.version = 1; gasp.gaspRange = {0xFFFF: 0x000F}; vf["gasp"] = gasp
    os2.panose.bProportion = 0; vf["post"].isFixedPitch = 0
    out = FONTS / f"{PS}{'-Italic' if italic else ''}[wght].ttf"
    vf.save(out)
    w2 = TTFont(out); w2.flavor = "woff2"; w2.save(out.with_suffix(".woff2"))
    print("wrote", out.name, out.stat().st_size, "woff2", out.with_suffix(".woff2").stat().st_size)


if __name__ == "__main__":
    make(italic="--italic" in sys.argv)
