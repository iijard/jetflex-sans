#!/usr/bin/env bash
# Download the source fonts from npm (Fontsource packages) into src/ and build/.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p src build
cd src
for p in @fontsource-variable/jetbrains-mono @fontsource/ibm-plex-sans @fontsource/iosevka-aile @fontsource-variable/recursive @fontsource/ibm-plex-sans-thai @fontsource/ibm-plex-sans-arabic; do
  npm pack "$p" >/dev/null
done
for f in *.tgz; do
  d="${f%.tgz}"
  mkdir -p "$d"
  tar -xzf "$f" -C "$d"
done
echo "sources ready in src/"

# Nerd Fonts "Symbols Only" (icon glyphs for JetFlex Mono Icons); skipped quietly if GitHub is unreachable
mkdir -p build
if [ ! -f build/SymbolsNerdFontMono-Regular.ttf ]; then
  tmp="$(mktemp -d)"
  if curl -fsSL -o "$tmp/s.zip" https://github.com/ryanoasis/nerd-fonts/releases/latest/download/NerdFontsSymbolsOnly.zip; then
    unzip -oq "$tmp/s.zip" SymbolsNerdFont-Regular.ttf SymbolsNerdFontMono-Regular.ttf -d build
  else
    echo "warning: could not download Nerd Fonts symbols; icon fonts will be skipped" >&2
  fi
fi

# Full JetBrains Mono release: Fontsource has no arrows, math or box-drawing, so those come from here
if [ ! -f build/jbm-full/fonts/variable/JetBrainsMono\[wght\].ttf ]; then
  tmp="$(mktemp -d)"
  if curl -fsSL -o "$tmp/j.zip" https://github.com/JetBrains/JetBrainsMono/releases/download/v2.304/JetBrainsMono-2.304.zip; then
    mkdir -p build/jbm-full && unzip -oq "$tmp/j.zip" 'fonts/variable/*' -d build/jbm-full
  else
    echo "warning: could not download JetBrains Mono release; symbols will be skipped" >&2
  fi
fi
