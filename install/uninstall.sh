#!/usr/bin/env sh
# Remove the per-user JetFlex Sans install (Linux and macOS).
case "$(uname -s)" in
  Darwin) rm -f "$HOME"/Library/Fonts/JetFlex* ;;
  *) rm -rf "${XDG_DATA_HOME:-$HOME/.local/share}/fonts/jetflex"; command -v fc-cache >/dev/null 2>&1 && fc-cache -f ;;
esac
echo "Removed."
