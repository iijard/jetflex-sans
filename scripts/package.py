"""Assemble the release layout in dist/: hinted TTF, OTF, variable, web subsets + CSS."""
import shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fontTools.ttLib import TTFont
from fontTools import subset

ROOT = Path(__file__).resolve().parent.parent
FONTS, DIST = ROOT / "fonts", ROOT / "dist"
LATIN = list(range(0x20, 0x7F)) + list(range(0xA0, 0x100)) + [0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026]
CORE_SUBSETS = ("latin", "symbols")
CORE_FEATURES = ["kern", "ccmp", "frac", "sups", "subs", "sinf", "numr", "dnom", "case", "zero"]
STATIC_ONLY = ("thai", "arabic")   # shaping rules cannot live in the variable fonts
FEATURES = ["zero", "kern", "mark", "mkmk", "ccmp", "calt", "liga", "init", "medi", "fina", "rlig", "locl", "frac", "sups", "subs", "sinf", "numr", "dnom", "case"]
SUBSETS = {
    "latin": ("U+0020-007E,U+00A0-00FF,U+0131,U+0152-0153,U+0160-0161,U+0178,U+017D-017E,U+0192,U+2013-2014,U+2018-201A,U+201C-201E,U+2022,U+2026,U+2039-203A,U+20AC,U+2122", None),
    "latin-ext": ("U+0100-0130,U+0132-0151,U+0154-015F,U+0162-0177,U+0179-017C,U+017F,U+1E9E", None),
    "vietnamese": ("U+01A0-01A1,U+01AF-01B0,U+1EA0-1EF9,U+20AB", None),
    "cyrillic": ("U+0400-04FF,U+2116", None),
    "greek": ("U+0370-03FF", None),
    "thai": ("U+0E01-0E5B", None),
    "arabic": ("U+0600-06FF,U+0750-077F,U+200C-200F,U+FB50-FDFF,U+FE70-FEFF", None),
    "symbols": ("U+2020-2021,U+2030,U+2032-2033,U+2070-209F,U+20B9,U+20BD,U+2190-2194,U+21D2,U+21D4,U+2212,U+221A,U+221E,U+2248,U+2260,U+2264-2265", None),
}


def codes_of(rng):
    out = []
    for part in rng.replace("U+", "").split(","):
        a, _, b = part.partition("-")
        out += range(int(a, 16), int(b or a, 16) + 1)
    return out


FAMILIES = {"JetFlexSans": "JetFlex Sans"}


def sub(src, codes, out, features=None):
    f = TTFont(src)
    o = subset.Options(); o.layout_features = features or FEATURES; o.name_IDs = ["*"]; o.notdef_outline = True
    o.glyph_names = False; o.hinting = False; o.flavor = "woff2"
    s = subset.Subsetter(o); s.populate(unicodes=codes); s.subset(f)
    f.flavor = "woff2"; f.save(out)
    return out.stat().st_size


def hint(src, dst):
    try:
        import ttfautohint
        ttfautohint.ttfautohint(in_file=str(src), out_file=str(dst), no_info=True, hinting_range_min=8, hinting_range_max=50,
                                default_script="latn", fallback_script="latn")
        f = TTFont(dst); f["head"].flags |= 8; f.save(dst)   # round ppem values to integers (hinted fonts)
        return True
    except Exception as e:
        print("  hinting skipped:", e)
        shutil.copy(src, dst)
        return False


def core_codes():
    return codes_of(SUBSETS["latin"][0]) + codes_of(SUBSETS["symbols"][0]) + list(range(0x20, 0x7F))


def subset_ttf(src, codes, dst, features):
    f = TTFont(src)
    o = subset.Options(); o.layout_features = features; o.name_IDs = ["*"]; o.notdef_outline = True
    o.glyph_names = False; o.hinting = False
    s = subset.Subsetter(o); s.populate(unicodes=codes); s.subset(f)
    if "OS/2" in f:
        gl = f["glyf"]
        ys = [(g.yMin, g.yMax) for g in (gl[n] for n in f.getGlyphOrder()) if g.numberOfContours]
        f["OS/2"].usWinAscent = max(y[1] for y in ys); f["OS/2"].usWinDescent = max(0, -min(y[0] for y in ys))
    if "fpgm" not in f:   # unhinted: standard gasp + prep so rasterizers smooth at every size
        from fontTools.ttLib import newTable
        from fontTools.ttLib.tables import ttProgram
        g = newTable("gasp"); g.version = 1; g.gaspRange = {0xFFFF: 0x000F}; f["gasp"] = g
        pr = newTable("prep"); pr.program = ttProgram.Program()
        pr.program.fromBytecode(bytes([0xB8, 0x01, 0xFF, 0x85, 0xB0, 0x04, 0x8D])); f["prep"] = pr
    f.save(dst)


def sans(base, core):
    """Write one JetFlex Sans package (ttf, otf, variable, web) under `base`."""
    import tempfile, make_otf
    tmp = Path(tempfile.mkdtemp())
    codes = core_codes() if core else None
    statics = [p for p in sorted(FONTS.glob("JetFlexSans-*.ttf")) if "[" not in p.name]
    for p in statics:
        src = p
        if core:
            src = tmp / p.name
            subset_ttf(p, codes, src, CORE_FEATURES)
            make_otf.convert(src)
            shutil.copy(src.with_suffix(".otf"), base / "otf" / p.name.replace(".ttf", ".otf"))
        else:
            shutil.copy(FONTS / p.name.replace(".ttf", ".otf"), base / "otf" / p.name.replace(".ttf", ".otf"))
        if core:
            shutil.copy(src, base / "ttf" / p.name)   # unhinted: smaller, and screens hint fine themselves
        else:
            hint(src, base / "ttf" / p.name)
    for p in FONTS.glob("*[[]wght[]].ttf"):
        if core:
            subset_ttf(p, codes, base / "variable" / p.name, CORE_FEATURES)
        else:
            shutil.copy(p, base / "variable" / p.name)
    kinds = [k for k in SUBSETS if (not core or k in CORE_SUBSETS)]
    css = []
    for vf in sorted(FONTS.glob("*[[]wght[]].ttf")):
        italic = "Italic" in vf.name
        stem = "JetFlexSans-Italic-VF" if italic else "JetFlexSans-VF"
        for name in kinds:
            if name in STATIC_ONLY:
                continue   # their shaping rules cannot live in the variable fonts
            rng = SUBSETS[name][0]
            out = base / "web" / f"{stem}-{name}.woff2"
            sub(vf, codes_of(rng), out)
            css.append(f'@font-face{{font-family:"JetFlex Sans";font-style:{"italic" if italic else "normal"};font-weight:300 700;font-display:swap;'
                       f'src:url("{out.name}") format("woff2");unicode-range:{rng}}}')
    for p in statics:
        for name in kinds:
            sub(p, codes_of(SUBSETS[name][0]), base / "web" / f"{p.stem}-{name}.woff2")
    for script in STATIC_ONLY:
        if script not in kinds:
            continue
        for n, w in {"Light": 300, "Regular": 400, "Medium": 500, "SemiBold": 600, "Bold": 700}.items():
            css.append(f'@font-face{{font-family:"JetFlex Sans";font-style:normal;font-weight:{w};font-display:swap;'
                       f'src:url("JetFlexSans-{n}-{script}.woff2") format("woff2");unicode-range:{SUBSETS[script][0]}}}')
    label = "Core (Latin)" if core else "Complete (all scripts)"
    (base / "web" / "jetflex-sans.css").write_text(f"/* JetFlex Sans {label}, variable font with unicode-range subsets. Font-family: \"JetFlex Sans\". */\n" + "\n".join(css) + "\n")
    (base / "web" / "jetflex-sans-static.css").write_text(static_css(base, kinds))
    print(f"  sans {label}: ttf {sum(f.stat().st_size for f in (base/'ttf').glob('*.ttf'))//1024} KB, web {sum(f.stat().st_size for f in (base/'web').glob('*.woff2'))//1024} KB")


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    for d in ("ttf", "otf", "variable", "web", "complete/ttf", "complete/otf", "complete/variable", "complete/web",
              "mono/ttf", "mono/variable", "mono/web", "icons"):
        (DIST / d).mkdir(parents=True, exist_ok=True)
    sans(DIST, core=True)            # the main download: Latin, accents and essential symbols
    sans(DIST / "complete", core=False)   # every script
    # JetFlex Mono: hinted TTF, variable, web
    for p in sorted((FONTS / "mono").glob("JetFlexMono-*.ttf")):
        hint(p, DIST / "mono" / "ttf" / p.name)
    for p in (FONTS / "mono").glob("*[[]wght[]].ttf"):
        shutil.copy(p, DIST / "mono" / "variable" / p.name)
    for p in sorted((FONTS / "mono").glob("*.woff2")):
        shutil.copy(p, DIST / "mono" / "web" / p.name)
    mcss = []
    for vf in sorted((FONTS / "mono").glob("*[[]wght[]].ttf")):
        italic = "Italic" in vf.name
        out = DIST / "mono" / "web" / f"{vf.stem.replace('[wght]', '-VF')}-latin.woff2"
        n = sub(vf, LATIN + [0x2190, 0x2191, 0x2192, 0x2193, 0x21D2, 0x2264, 0x2265, 0x2260, 0x2261], out, ["calt", "ccmp", "locl", "frac", "mark", "mkmk"])
        print(f"  mono {out.name} {n/1024:.1f} KB")
        mcss.append(f'@font-face{{font-family:"JetFlex Mono";font-style:{"italic" if italic else "normal"};font-weight:300 700;font-display:swap;src:url("{vf.name.replace("[wght]", "-VF").replace(".ttf", "")}-latin.woff2") format("woff2")}}')
    (DIST / "mono" / "web" / "jetflex-mono.css").write_text("/* JetFlex Mono variable subset (Latin). Full-range static WOFF2 files are in this folder too. */\n" + "\n".join(mcss) + "\n")
    for p in sorted((FONTS / "icons").glob("*.ttf")) if (FONTS / "icons").exists() else []:
        shutil.copy(p, DIST / "icons" / p.name)
    if (ROOT / "third_party/nerd-fonts").exists():
        shutil.copytree(ROOT / "third_party/nerd-fonts", DIST / "icons" / "LICENSES", dirs_exist_ok=True)
    shutil.copy(ROOT / "OFL.txt", DIST / "OFL.txt")
    total = sum(f.stat().st_size for f in (DIST / "web").glob("JetFlexSans*-VF-*.woff2"))
    print("done; variable latin woff2 total", total / 1024, "KB")


def static_css(base, kinds):
    W = {"Light": 300, "Regular": 400, "Medium": 500, "SemiBold": 600, "Bold": 700}
    out = ["/* JetFlex Sans, static weights split by script (use jetflex-sans.css for the variable font) */"]
    for n, w in W.items():
        for it in ("", "Italic"):
            nm = (n if n != "Regular" else "") + it if (n != "Regular" or not it) else "Italic"
            stem = f"JetFlexSans-{nm if nm else 'Regular'}"
            for name in kinds:
                fn = f"{stem}-{name}.woff2"
                if (base / "web" / fn).exists():
                    out.append(f'@font-face{{font-family:"JetFlex Sans";font-style:{"italic" if it else "normal"};font-weight:{w};font-display:swap;src:url("{fn}") format("woff2");unicode-range:{SUBSETS[name][0]}}}')
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    main()
