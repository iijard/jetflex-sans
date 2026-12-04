# JetFlex Sans

A proportional font with a terminal look. The letter shapes come from JetBrains Mono, but each glyph has its own width, so it reads like a normal text font instead of a fixed-width one.

Status: v0.5, experimental. Good for UI text, documents, websites and reference sheets. For code blocks and terminals use the matching fixed-width companion, JetFlex Mono, which is in the same repository.

![Specimen](docs/specimen.png)

Compared with the two fonts it comes from:

![JetFlex Sans next to JetBrains Mono and IBM Plex Sans](docs/specimen-compare.png)

## Downloads

| Download | What is in it |
| --- | --- |
| **JetFlex Sans** (main) | Latin with Latin-1 and Latin Extended-A accents plus the essential symbols (arrows, ≤ ≥ ≠ ≈ ∞, fractions, superscripts, ° ™ © € £ ¥, bullets and dashes). Five weights with italics, variable font, web files. About 0.7 MB of unhinted TTF for all ten styles, about 0.3 MB of WOFF2. |
| **JetFlex Sans Complete** | Everything in the main download plus Cyrillic, Greek, Vietnamese, Thai, Arabic and Persian. About 3.8 MB. |
| **JetFlex Mono** | Fixed-width companion for terminals and code. |
| **JetFlex Mono Icons** | JetFlex Mono with icon glyphs merged in. |

Chinese, Japanese and Korean are not included yet. A separate CJK download is planned; until then list a system CJK font after JetFlex Sans in your CSS font stack.

## What is in v0.5

- Five weights (Light, Regular, Medium, SemiBold, Bold), each with a true italic
- Variable font (`wght` axis 300 to 700) in upright and italic, plus static fonts
- Formats: TTF (hinted, for Windows and desktop apps), OTF (CFF), WOFF2 for the web
- Latin (Basic, Latin-1, Extended-A), Cyrillic, Greek and Vietnamese, plus Thai, Arabic and Persian in the static fonts (the variable fonts stay Latin, Cyrillic, Greek and Vietnamese), plus common punctuation, currency, arrows, math, fractions and super/subscripts
- OpenType features: `zero` (slashed zero), `frac`, `sups`, `subs`, `sinf`, `numr`, `dnom` and `case` (digits are tabular by default)
- Tabular digits, so numbers line up in tables
- Class-based kerning (about 3,500 pairs per weight, applied to accented letters too)
- Euro and other currency signs, arrows, common math symbols, fractions and superscripts
- No programming ligatures and no icon glyphs in the Sans (see JetFlex Mono and the icon fonts below)

Sizes: a static weight is about 15 KB as WOFF2 for Latin, with Cyrillic (5 KB), Greek (4 KB), Vietnamese (3 KB) and symbols (3 KB) in separate files that browsers fetch only when a page uses them. A hinted TTF is about 210 KB with every script. The variable font is about 41 KB for Latin.

## Install

Download the zip from the Releases page, or build from source below.

| Platform | How |
| --- | --- |
| Windows | `powershell -ExecutionPolicy Bypass -File install\install.ps1` (per user, no admin), or Scoop with `packaging/scoop` |
| macOS | `sh install/install.sh`, or the Homebrew cask in `packaging/homebrew` |
| Linux | `sh install/install.sh`, the `.deb` from Releases, `packaging/aur/PKGBUILD` or `packaging/rpm/jetflex-sans-fonts.spec` |
| Web | `npm install jetflex-sans` and import `jetflex-sans/css`, or copy `dist/web` |
| Any app | Open the TTF or OTF in the folder and use your system's font install |

Use `install.sh complete` for the Complete download and `install.sh variable` for the variable font (on Windows, `install.ps1 -Kind complete` or `-Kind variable`). Some older apps handle static fonts better, so the default is static TTF.

### On a website

```html
<link rel="stylesheet" href="dist/web/jetflex-sans.css">
<style>body { font-family: "JetFlex Sans", system-ui, sans-serif; font-weight: 400; }</style>
```

`jetflex-sans.css` loads the variable font in unicode-range pieces (Latin, Latin Extended, Vietnamese, Cyrillic, Greek, symbols), so pages only fetch what they use. `jetflex-sans-static.css` does the same for individual weights.

## JetFlex Mono and icons

| Font | What it is |
| --- | --- |
| JetFlex Mono | Fixed-width companion with the same letter shapes, weights and metrics. Programming ligatures, Latin, Latin Extended, Vietnamese, Greek and Cyrillic, plus box drawing, block elements, arrows and math symbols. Five weights with italics, plus a variable font. |
| JetFlex Mono Icons | JetFlex Mono with icons (Powerline, Font Awesome, Material Design, Octicons, Devicons and more) merged in at the private-use code points. One-cell icons, Powerline shapes fill the line height. Regular, Bold, Italic and Bold Italic. |
| JetFlex Symbols Mono, JetFlex Symbols | Icon-only fonts (one-cell and proportional). Put one after JetFlex Sans in your font fallback list to get icons next to text. |

Install with `sh install/install.sh mono` (or `mono-variable`, `icons`) and the matching `install.ps1 -Kind` option on Windows. For a website, use `dist/mono/web/jetflex-mono.css`. Set your terminal or editor font to "JetFlex Mono" (or "JetFlex Mono Icons" for icons), and enable ligatures if your app has a setting for them.

Icon outlines come from the Nerd Fonts "Symbols Only" fonts. Their license (MIT) and the notes about each icon set are in `third_party/nerd-fonts`; they also ship inside the icons release zip.

## How it is made

1. JetBrains Mono (variable) is instanced at weights 300 to 700, upright and italic, and subset to the character set above. Italic sources are un-slanted first so the same stem-aware logic works, then slanted again at the end.
2. Target widths are the average of three proportional references: IBM Plex Sans, Iosevka Aile and Recursive Sans. The references are used for measurement only. No outlines are copied from them.
3. Each glyph is rescaled horizontally with a stem-preserving warp. Vertical stems keep their original weight. Counters, serifs and overhangs absorb the width change. Dots and accents move rigidly.
4. Sidebearings are set per glyph class (straight sides, round sides, capitals).
5. Kerning is computed from rendered outlines, clustered into classes and written as one GPOS pair table.
6. The variable font is built from the five weight masters with fontTools, the OTFs are converted losslessly from the TrueType outlines, and the TTFs are hinted with ttfautohint.

## Build it yourself

Requires Python 3.10+ and Node (for npm). Chrome is only needed for the specimen screenshot.

```bash
pip install -r requirements.txt
bash scripts/build_all.sh      # about 5 minutes
bash scripts/make_release.sh   # zip, .deb and npm tarball in release/
```

Output goes to `fonts/` (raw builds) and `dist/` (release layout). Change `FAMILY`, `PS_FAMILY` and `AUTHOR` at the top of `scripts/build_font.py` to rename the font.

## Known limits

- Narrow letters (`i l j t f r`) are rebuilt by compressing their serifs, which is serviceable but not hand-drawn.
- Spacing and kerning are automatic. Expect the odd pair, especially around punctuation.
- Thai, Arabic and Persian shapes and shaping rules come from IBM Plex Sans Thai and Arabic (SIL OFL 1.1, licences in `third_party/ibm-plex-sans-thai-arabic`). They sit in the static fonts and as separate web files; they are not in the variable fonts, and they are not designed to match the JetBrains Mono letter shapes.
- Chinese, Japanese and Korean are not included (thousands of glyphs each); use a system CJK font as the fallback.
- JetFlex Sans has no Latin Extended-B beyond Vietnamese letters, no Bulgarian or Serbian Cyrillic forms (`locl`), no small caps and no stylistic sets yet.
- The icon fonts are about 2 MB each because of the size of the icon sets.
- The variable font uses one kerning set (Regular) for all weights to stay small.

## Name

JetFlex Sans is an independent project and is not affiliated with or endorsed by JetBrains. The name nods to the typeface its letter shapes come from.

## License

SIL Open Font License 1.1, see `OFL.txt`. Derived from JetBrains Mono, copyright 2020 The JetBrains Mono Project Authors. Icon glyphs in the Icons and Symbols fonts come from Nerd Fonts and keep their own licenses (see `third_party/nerd-fonts`). Widths were measured against IBM Plex Sans, Iosevka Aile and Recursive Sans, all OFL fonts.
