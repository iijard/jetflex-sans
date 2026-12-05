# JetFlex Sans on iPhone and iPad

1. Open `JetFlexSans.mobileconfig` on the device (AirDrop it, email it, or open the raw file from GitHub in Safari).
2. Tap Allow, then open Settings > General > VPN & Device Management > JetFlex Sans 0.5 > Install. The profile is unsigned, so iOS shows a warning; it only installs fonts.
3. The fonts are then available in Pages, Keynote, Numbers and other apps that use system fonts.

Android: bundle the TTFs in your app's `res/font`, or use the web CSS. Obsidian mobile uses the vault's CSS snippet (`jetflex-sans.css` in `.obsidian/snippets`), which embeds the font and needs no install.
