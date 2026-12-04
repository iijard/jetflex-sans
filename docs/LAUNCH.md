# Getting JetFlex Sans out there

Checklist, in order of effort.

1. Release page: `gh release create v0.5 release/*.zip release/*.deb release/*.tgz --title "JetFlex Sans 0.5"` (run in the repo on your laptop after `gh auth login`).
2. Homebrew tap: create the repo `iijard/homebrew-fonts`, put `packaging/homebrew/font-jetflex-sans.rb` in `Casks/`, then `brew install --cask iijard/fonts/font-jetflex-sans`.
3. Scoop bucket: create `iijard/scoop-fonts`, put `packaging/scoop/jetflex-sans.json` in `bucket/`, then `scoop bucket add fonts https://github.com/iijard/scoop-fonts` and `scoop install jetflex-sans`.
4. winget: it has no font installer type, so a manifest would be rejected for fonts. Use Scoop or `install/install.ps1` on Windows.
5. npm: `npm publish` for the web package (`jetflex-sans`).
6. Google Fonts: open an issue or pull request on github.com/google/fonts with the OFL files, a METADATA.pb and the TTFs. They review slowly and expect hinted static fonts and a variable font; start after a few weeks of real use.
7. Mobile: websites already work through the web CSS. For iPhone and iPad, install the TTFs with a font-manager app (AnyFont, iFont) or a signed configuration profile; Android apps can bundle the TTFs. Obsidian mobile reads the vault's CSS snippet and installed system fonts.

## Post text

**Short:** JetFlex Sans: a proportional font with the look of JetBrains Mono. Five weights with italics, variable font, Latin and Cyrillic, Greek, Vietnamese, Thai, Arabic and Persian, slashed zero, OFL licensed. Core is about 0.3 MB for the web. https://github.com/iijard/jetflex-sans

**Longer:** I wanted JetBrains Mono's shapes in body text, so I built a proportional version (about 17% narrower on average) with real kerning, true italics, fractions and a slashed-zero feature. Independent project, not affiliated with JetBrains; the companions are JetFlex Mono and an icons font. Feedback on spacing and missing glyphs is very welcome.
