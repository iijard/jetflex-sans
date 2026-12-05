# Google Fonts submission

Google Fonts takes new families through an issue on github.com/google/fonts titled "Add Font JetFlex Sans" (forks and direct pull requests from outsiders are not accepted first). Their onboarders then open the pull request. Requirements, from their guide:

- Upstream GitHub repo (done: github.com/iijard/jetflex-sans), OFL license, no Reserved Font Name (done: none), every copyright holder signs the Contributor License Agreement.
- TTF files that cover the "GF Latin Core" glyph set and pass the FontBakery `googlefonts` profile (the universal profile passes; the googlefonts profile still has to be run on a machine with the `glyphsets` package working, and expect vertical-metrics and naming items to fix).
- A maintained repo: you commit to answering issues during onboarding.
- Originality: JetFlex Sans derives from JetBrains Mono, which is already on Google Fonts, so the issue should say what is new (proportional widths, re-spaced and re-kerned, italics, extra scripts).

## Issue text to paste

**Title:** Add Font "JetFlex Sans"

**Font project git repo URL:** https://github.com/iijard/jetflex-sans

**Super short description:** A proportional sans built from JetBrains Mono's letter shapes (OFL derivative), with re-spaced widths, class-based kerning, five weights with true italics, a variable weight axis, slashed zero, fractions, and Latin, Cyrillic, Greek and Vietnamese.

**Requirements:** I have read and comply with the Google Fonts contributing requirements, and I will maintain the repository and take part in onboarding.

Files for onboarding live in the repo: static TTFs in `dist/complete/ttf` (Complete) and variable fonts in `dist/variable`.
