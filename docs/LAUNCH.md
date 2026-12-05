# Getting JetFlex Sans out there

Checklist, in order of effort.

1. Release page: `gh release create v0.5 release/*.zip release/*.deb release/*.tgz --title "JetFlex Sans 0.5"` (run in the repo on your laptop after `gh auth login`).
2. Homebrew tap: create the repo `iijard/homebrew-fonts`, put `packaging/homebrew/font-jetflex-sans.rb` in `Casks/`, then `brew install --cask iijard/fonts/font-jetflex-sans`.
3. Scoop bucket: create `iijard/scoop-fonts`, put `packaging/scoop/jetflex-sans.json` in `bucket/`, then `scoop bucket add fonts https://github.com/iijard/scoop-fonts` and `scoop install jetflex-sans`.
4. winget: it has no font installer type, so a manifest would be rejected for fonts. Use Scoop or `install/install.ps1` on Windows.
5. npm: `npm publish` for the web package (`jetflex-sans`).
6. Google Fonts: open an issue or pull request on github.com/google/fonts with the OFL files, a METADATA.pb and the TTFs. They review slowly and expect hinted static fonts and a variable font; start after a few weeks of real use.
7. Mobile: websites already work through the web CSS. For iPhone and iPad, install the TTFs with a font-manager app (AnyFont, iFont) or a signed configuration profile; Android apps can bundle the TTFs. Obsidian mobile reads the vault's CSS snippet and installed system fonts.

## Posts

Repo: https://github.com/iijard/jetflex-sans. Lead with a specimen image (`docs/specimen.png`) everywhere. Be upfront that it is an independent project, not affiliated with JetBrains, and say what is rough. Read each community's rules before posting and do not cross-post the same day.

### Hacker News (Show HN)

**Title:** Show HN: JetFlex Sans, a proportional font with JetBrains Mono's shapes

I like JetBrains Mono, but long text in it is tiring because every letter takes the same width. I made a proportional version: same letter shapes, widths about 17% narrower on average, real kerning, true italics, five weights, variable font, slashed zero, fractions, and Latin plus Cyrillic, Greek, Vietnamese, Thai, Arabic and Persian. The main download is small (about 0.3 MB of web files). OFL licensed, with a matching mono companion and an icons font. Independent project, not affiliated with JetBrains. What spacing or glyphs look wrong to you?

### Reddit

**r/typography, r/fonts:** Title: "I built a proportional font from JetBrains Mono's shapes (JetFlex Sans, OFL)". Body: the paragraph above, then ask for critique on spacing and weight balance. Include the specimen and the side-by-side with JetBrains Mono and IBM Plex Sans.

**r/ObsidianMD:** Title: "A light proportional font that matches JetBrains Mono for notes". Body: it ships a CSS snippet with the font embedded, no install needed; set Text font to JetFlex Sans and the code font to JetFlex Mono. Check the sub's self-promotion rules first.

**r/unixporn, r/linux:** Title: "JetFlex Sans and JetFlex Mono: matching proportional and mono fonts, .deb and TTF". Mention install.sh, the .deb, and Scoop and Homebrew once the release is live.

**r/webdev:** Title: "A 15 KB-per-weight variable font with unicode-range subsets". Focus on the web files: variable font about 33 KB for Latin, subset CSS, font-display swap.

### Lobsters / Dev.to / Mastodon

Short version: "JetFlex Sans: JetBrains Mono's look in a proportional font. Five weights, italics, variable, Latin/Cyrillic/Greek/Vietnamese/Thai/Arabic/Persian, OFL. Core download about 0.3 MB for the web. Feedback welcome: github.com/iijard/jetflex-sans". Dev.to can carry a longer write-up: why proportional, how the widths were measured, how kerning was built, and the Core and Complete split.

### Do first

Publish the Release page, add 3 to 4 topics to the repo (font, typeface, opentype, jetbrains-mono, ofl), pin the specimen in the README, and post to one place at a time so you can answer comments.
