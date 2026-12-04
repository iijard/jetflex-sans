"""Assemble the release layout in dist/: hinted TTF, OTF, variable, web subsets + CSS."""
import shutil, sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools import subset

ROOT = Path(__file__).resolve().parent.parent
FONTS, DIST = ROOT / "fonts", ROOT / "dist"
LATIN = list(range(0x20, 0x7F)) + list(range(0xA0, 0x100)) + [0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026]
EXT = list(range(0x100, 0x180))
RANGES = {"latin": "U+0020-007E,U+00A0-00FF,U+2013-2014,U+2018-2019,U+201C-201D,U+2022,U+2026",
          "latin-ext": "U+0100-017F"}
FAMILIES = {"JetFlexSans": "JetFlex Sans"}


def sub(src, codes, out, features=None):
    f = TTFont(src)
    o = subset.Options(); o.layout_features = features or ["kern", "mark", "mkmk"]; o.name_IDs = ["*"]; o.notdef_outline = True
    o.glyph_names = False; o.hinting = False; o.flavor = "woff2"
    s = subset.Subsetter(o); s.populate(unicodes=codes); s.subset(f)
    f.flavor = "woff2"; f.save(out)
    return out.stat().st_size


def hint(src, dst):
    try:
        import ttfautohint
        ttfautohint.ttfautohint(in_file=str(src), out_file=str(dst), no_info=True, hinting_range_min=8, hinting_range_max=50,
                                default_script="latn", fallback_script="latn")
        return True
    except Exception as e:
        print("  hinting skipped:", e)
        shutil.copy(src, dst)
        return False


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    for d in ("ttf", "otf", "variable", "web", "mono/ttf", "mono/variable", "mono/web", "icons"):
        (DIST / d).mkdir(parents=True, exist_ok=True)
    for p in sorted(FONTS.glob("JetFlexSans*-*.ttf")) + sorted(FONTS.glob("JetFlexSans*-*.otf")):
        if "[" in p.name: continue
        if p.suffix == ".ttf":
            ok = hint(p, DIST / "ttf" / p.name)
        else:
            shutil.copy(p, DIST / "otf" / p.name)
    for p in FONTS.glob("*[[]wght[]].ttf"):
        shutil.copy(p, DIST / "variable" / p.name)
    # web: variable subsets + static full woff2
    css = []
    for vf in sorted(FONTS.glob("*[[]wght[]].ttf")):
        italic = "Italic" in vf.name
        base = "JetFlexSans-Italic[wght]" if italic else "JetFlexSans[wght]"
        for name, codes in (("latin", LATIN), ("latin-ext", EXT)):
            out = DIST / "web" / f"{base.replace('[wght]', '-VF')}-{name}.woff2"
            n = sub(vf, codes, out)
            print(f"  {out.name} {n/1024:.1f} KB")
            css.append(f'@font-face{{font-family:"JetFlex Sans";font-style:{"italic" if italic else "normal"};font-weight:300 700;font-display:swap;'
                       f'src:url("{out.name}") format("woff2");unicode-range:{RANGES[name]}}}')
    for p in sorted(FONTS.glob("JetFlexSans-*.woff2")):
        if "[" in p.name: continue
        shutil.copy(p, DIST / "web" / p.name)
    (DIST / "web" / "jetflex-sans.css").write_text("/* JetFlex Sans, variable font with unicode-range subsets. Font-family: \"JetFlex Sans\". */\n" + "\n".join(css) + "\n")
    (DIST / "web" / "jetflex-sans-static.css").write_text(static_css())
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
    total = sum(f.stat().st_size for f in (DIST / "web").glob("*-VF-latin.woff2"))
    print("done; variable latin woff2 total", total / 1024, "KB")


def static_css():
    W = {"Light": 300, "Regular": 400, "Medium": 500, "SemiBold": 600, "Bold": 700}
    out = ["/* JetFlex Sans, static weights (use jetflex-sans.css for the variable font) */"]
    for n, w in W.items():
        for it in ("", "Italic"):
            nm = (n if n != "Regular" else "") + it if (n != "Regular" or not it) else "Italic"
            fn = f"JetFlexSans-{nm if nm else 'Regular'}.woff2"
            if (DIST / "web" / fn).exists():
                out.append(f'@font-face{{font-family:"JetFlex Sans";font-style:{"italic" if it else "normal"};font-weight:{w};font-display:swap;src:url("{fn}") format("woff2")}}')
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    main()
