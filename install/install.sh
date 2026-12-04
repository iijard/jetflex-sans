#!/usr/bin/env sh
# Install JetFlex Sans for the current user (Linux and macOS).
# Usage: sh install.sh [ttf|otf|variable|complete|complete-otf|mono|mono-variable|icons]   (default: ttf)
set -e
KIND="${1:-ttf}"
HERE="$(cd "$(dirname "$0")" && pwd)"
case "$KIND" in
  complete) KIND=complete/ttf ;;
  complete-otf) KIND=complete/otf ;;
  mono) KIND=mono/ttf ;;
  mono-variable) KIND=mono/variable ;;
esac
SRC="$HERE/../dist/$KIND"
[ -d "$SRC" ] || SRC="$HERE/../$KIND"
[ -d "$SRC" ] || { echo "Font folder not found: $KIND" >&2; exit 1; }
case "$(uname -s)" in
  Darwin) DEST="$HOME/Library/Fonts" ;;
  *) DEST="${XDG_DATA_HOME:-$HOME/.local/share}/fonts/jetflex" ;;
esac
mkdir -p "$DEST"
cp "$SRC"/JetFlex*.ttf "$SRC"/JetFlex*.otf "$DEST"/ 2>/dev/null || cp "$SRC"/JetFlex* "$DEST"/
command -v fc-cache >/dev/null 2>&1 && fc-cache -f "$DEST" || true
echo "Installed JetFlex ($KIND) to $DEST"
