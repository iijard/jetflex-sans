#!/usr/bin/env bash
# Build release assets in release/: zip, .deb, npm tarball. Run after scripts/build_all.sh.
set -euo pipefail
cd "$(dirname "$0")/.."
VER="$(python3 -c "import re;print(re.search(r'VERSION\s*=\s*\"([^\"]+)\"',open('scripts/build_font.py').read()).group(1))")"
rm -rf release && mkdir -p release
# zip
STAGE="release/JetFlexSans-$VER"
mkdir -p "$STAGE"
cp -r dist/ttf dist/otf dist/variable dist/web install OFL.txt README.md "$STAGE"/
(cd release && zip -qr "JetFlexSans-$VER.zip" "JetFlexSans-$VER")
rm -rf "$STAGE"
# complete (all scripts)
if [ -d dist/complete/ttf ]; then
  C="release/JetFlexSansComplete-$VER"; mkdir -p "$C/dist"
  cp -r dist/complete "$C/dist/complete"; cp -r install OFL.txt README.md "$C"/
  (cd release && zip -qr "JetFlexSansComplete-$VER.zip" "JetFlexSansComplete-$VER"); rm -rf "$C"
fi
# mono + icon zips
if [ -d dist/mono ]; then
  M="release/JetFlexMono-$VER"; mkdir -p "$M/dist"; cp -r dist/mono "$M/dist/mono"; cp -r install OFL.txt "$M"/
  (cd release && zip -qr "JetFlexMono-$VER.zip" "JetFlexMono-$VER"); rm -rf "$M"
fi
if [ -d dist/icons ] && ls dist/icons/*.ttf >/dev/null 2>&1; then
  N="release/JetFlexMonoIcons-$VER"; mkdir -p "$N/dist"; cp -r dist/icons "$N/dist/icons"; cp -r install OFL.txt "$N"/
  (cd release && zip -qr "JetFlexMonoIcons-$VER.zip" "JetFlexMonoIcons-$VER"); rm -rf "$N"
fi
# deb
if command -v dpkg-deb >/dev/null; then
  D="release/deb/jetflex-sans_${VER}_all"
  mkdir -p "$D/DEBIAN" "$D/usr/share/fonts/truetype/jetflex-sans" "$D/usr/share/doc/fonts-jetflex-sans"
  cp dist/ttf/*.ttf "$D/usr/share/fonts/truetype/jetflex-sans/"
  cp OFL.txt "$D/usr/share/doc/fonts-jetflex-sans/copyright"
  SIZE=$(du -sk "$D/usr" | cut -f1)
  cat > "$D/DEBIAN/control" <<CTL
Package: fonts-jetflex-sans
Version: $VER
Section: fonts
Priority: optional
Architecture: all
Installed-Size: $SIZE
Maintainer: JD <jd@users.noreply.github.com>
Description: JetFlex Sans Core, a proportional font with a terminal look
 Proportional text font with JetBrains Mono letter shapes. Latin, accents and essential symbols, five weights with italics.
CTL
  dpkg-deb --build --root-owner-group "$D" "release/fonts-jetflex-sans_${VER}_all.deb" >/dev/null
  rm -rf release/deb
  if [ -d dist/mono/ttf ]; then
    D="release/deb/m_${VER}"; mkdir -p "$D/DEBIAN" "$D/usr/share/fonts/truetype/jetflex-mono" "$D/usr/share/doc/fonts-jetflex-mono"
    cp dist/mono/ttf/*.ttf "$D/usr/share/fonts/truetype/jetflex-mono/"; cp OFL.txt "$D/usr/share/doc/fonts-jetflex-mono/copyright"
    SIZE=$(du -sk "$D/usr" | cut -f1)
    printf "Package: fonts-jetflex-mono\nVersion: %s\nSection: fonts\nPriority: optional\nArchitecture: all\nInstalled-Size: %s\nMaintainer: JD <jd@users.noreply.github.com>\nDescription: JetFlex Mono, fixed-width companion of JetFlex Sans\n Programming ligatures, Latin, Greek and Cyrillic, five weights with italics.\n" "$VER" "$SIZE" > "$D/DEBIAN/control"
    dpkg-deb --build --root-owner-group "$D" "release/fonts-jetflex-mono_${VER}_all.deb" >/dev/null
    rm -rf release/deb
  fi
fi
# npm tarball
if command -v npm >/dev/null; then (cd release && npm pack .. --silent >/dev/null 2>&1 || true); fi
ls -la release
