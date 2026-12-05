# Google Fonts submission notes

Wait a few weeks of real use first. When ready: fork github.com/google/fonts, add `ofl/jetflexsans/` with `JetFlexSans[wght].ttf`, `JetFlexSans-Italic[wght].ttf`, `OFL.txt`, `DESCRIPTION.en_us.html` and `METADATA.pb`, then open a pull request. They check fontbakery (the repo already passes), vertical metrics, a variable-font axis range and an upstream repo link in METADATA.pb. Use the Core variable fonts from `dist/variable`; Cyrillic, Greek and Vietnamese ship in Complete, so submit those as a second family version if they ask.
