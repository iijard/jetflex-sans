import sys
from fontTools.merge import Merger
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

S = "src"
def load(p):
    f = TTFont(p); f.flavor = None; return f

jb = f"{S}/fontsource-variable-jetbrains-mono-5.3.0/package/files/jetbrains-mono-latin-wght-normal.woff2"
f = load(jb)
print("JB axes", [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in f["fvar"].axes])
print("JB upm", f["head"].unitsPerEm, "glyphs", len(f.getGlyphOrder()))
for w in (300, 400, 500, 600, 700):
    g = instancer.instantiateVariableFont(load(jb), {"wght": w}, inplace=False)
    g.save(f"build/JBM-{w}.ttf")

rc = f"{S}/fontsource-variable-recursive-5.3.0/package/files/recursive-latin-full-normal.woff2"
f = load(rc)
print("REC axes", [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in f["fvar"].axes])
pins = {"MONO": 0, "CASL": 0, "wght": 400, "slnt": 0, "CRSV": 0.5}
g = instancer.instantiateVariableFont(load(rc), pins, inplace=False)
g.save("build/REC-400.ttf")

for name, p in {"PLEX": f"{S}/fontsource-ibm-plex-sans-5.3.0/package/files/ibm-plex-sans-latin-400-normal.woff2",
                "AILE": f"{S}/fontsource-iosevka-aile-5.3.0/package/files/iosevka-aile-latin-400-normal.woff2"}.items():
    g = load(p); g.save(f"build/{name}-400.ttf"); print(name, g["head"].unitsPerEm)

# ---- merge Latin Extended subsets so U+0100-017F is covered ----
def merge(a, b, out):
    m = Merger()
    m.options.drop_tables += ["GSUB", "GPOS", "GDEF", "kern", "STAT", "HVAR", "MVAR", "gvar", "fvar", "avar"]
    f = m.merge([a, b]); f.save(out)

jbx = jb.replace("-latin-wght", "-latin-ext-wght")
for w in (300, 400, 500, 600, 700):
    g = instancer.instantiateVariableFont(load(jbx), {"wght": w}, inplace=False)
    g.save(f"build/JBMX-{w}.ttf")
    merge(f"build/JBM-{w}.ttf", f"build/JBMX-{w}.ttf", f"build/JBM-{w}.ttf")
rcx = rc.replace("-latin-full", "-latin-ext-full")
g = instancer.instantiateVariableFont(load(rcx), pins, inplace=False); g.save("build/RECX-400.ttf")
merge("build/REC-400.ttf", "build/RECX-400.ttf", "build/REC-400.ttf")
px = f"{S}/fontsource-ibm-plex-sans-5.3.0/package/files/ibm-plex-sans-latin-ext-400-normal.woff2"
g = load(px); g.save("build/PLEXX-400.ttf")
merge("build/PLEX-400.ttf", "build/PLEXX-400.ttf", "build/PLEX-400.ttf")


# ---- Cyrillic, Greek and Vietnamese subsets (widths from Plex/Recursive, shapes from JetBrains Mono) ----
SCRIPTS = ["cyrillic", "cyrillic-ext", "greek", "vietnamese"]
def exists(path):
    import os; return os.path.exists(path)

for w in (300, 400, 500, 600, 700):
    for sc in SCRIPTS:
        part = jb.replace("-latin-wght", f"-{sc}-wght")
        if exists(part):
            g = instancer.instantiateVariableFont(load(part), {"wght": w}, inplace=False)
            g.save("build/_part.ttf"); merge(f"build/JBM-{w}.ttf", "build/_part.ttf", f"build/JBM-{w}.ttf")

for sc in SCRIPTS:
    pp = f"{S}/fontsource-ibm-plex-sans-5.3.0/package/files/ibm-plex-sans-{sc}-400-normal.woff2"
    if exists(pp):
        load(pp).save("build/_part.ttf"); merge("build/PLEX-400.ttf", "build/_part.ttf", "build/PLEX-400.ttf")
    rp = rc.replace("-latin-full", f"-{sc}-full")
    if exists(rp):
        g = instancer.instantiateVariableFont(load(rp), pins, inplace=False)
        g.save("build/_part.ttf"); merge("build/REC-400.ttf", "build/_part.ttf", "build/REC-400.ttf")

# ---- symbols (arrows, math, super/subscripts, currency) from the full release ----
sys.path.insert(0, "scripts")
import jbmfull
if jbmfull.available():
    for w in (300, 400, 500, 600, 700):
        have = set(TTFont(f"build/JBM-{w}.ttf").getBestCmap())
        sp = jbmfull.symbols_part(w, False, have)
        if sp is not None:
            sp.save(f"build/JBMS-{w}.ttf")
            merge(f"build/JBM-{w}.ttf", f"build/JBMS-{w}.ttf", f"build/JBM-{w}.ttf")

# ---- italic: instance, merge latin-ext, then unshear to an upright intermediate ----
import math
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.recordingPen import DecomposingRecordingPen

def unshear(font, angle):
    t = math.tan(math.radians(angle))
    gs = font.getGlyphSet(); glyf = font["glyf"]
    new = {}
    for name in font.getGlyphOrder():
        rec = DecomposingRecordingPen(gs); gs[name].draw(rec)
        pen = TTGlyphPen(None)
        rec.replay(TransformPen(pen, (1, 0, -t, 1, 0, 0)))
        new[name] = pen.glyph()
    for name, g in new.items():
        glyf[name] = g
    for name in font.getGlyphOrder():
        glyf[name].recalcBounds(glyf)
        font["hmtx"][name] = (font["hmtx"][name][0], glyf[name].xMin if glyf[name].numberOfContours else 0)
    font["post"].italicAngle = 0.0
    return font

jbi = jb.replace("-latin-wght-normal", "-latin-wght-italic")
jbix = jbi.replace("-latin-wght", "-latin-ext-wght")
for w in (300, 400, 500, 600, 700):
    g = instancer.instantiateVariableFont(load(jbi), {"wght": w}, inplace=False); g.save(f"build/JBMI0-{w}.ttf")
    gx = instancer.instantiateVariableFont(load(jbix), {"wght": w}, inplace=False); gx.save(f"build/JBMIX-{w}.ttf")
    merge(f"build/JBMI0-{w}.ttf", f"build/JBMIX-{w}.ttf", f"build/JBMI-raw-{w}.ttf")
    for sc in SCRIPTS:
        part = jbi.replace("-latin-wght", f"-{sc}-wght")
        if exists(part):
            g = instancer.instantiateVariableFont(load(part), {"wght": w}, inplace=False)
            g.save("build/_part.ttf"); merge(f"build/JBMI-raw-{w}.ttf", "build/_part.ttf", f"build/JBMI-raw-{w}.ttf")
    if jbmfull.available():
        sp = jbmfull.symbols_part(w, True, set(TTFont(f"build/JBMI-raw-{w}.ttf").getBestCmap()))
        if sp is not None:
            sp.save(f"build/JBMIS-{w}.ttf")
            merge(f"build/JBMI-raw-{w}.ttf", f"build/JBMIS-{w}.ttf", f"build/JBMI-raw-{w}.ttf")
    m = TTFont(f"build/JBMI-raw-{w}.ttf")
    ang = -m["post"].italicAngle if m["post"].italicAngle else 9.0
    if w == 400: print("italic angle", m["post"].italicAngle)
    unshear(m, ang).save(f"build/JBMI-{w}.ttf")
