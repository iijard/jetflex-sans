#!/usr/bin/env bash
# Full pipeline: sources -> static (upright + italic) -> variable -> OTF -> dist/
set -euo pipefail
cd "$(dirname "$0")/.."
[ -d src ] || bash scripts/fetch_sources.sh
mkdir -p build
python3 scripts/prep_sources.py
python3 scripts/build_font.py --quiet
python3 scripts/build_font.py --quiet --italic
python3 scripts/make_variable.py
python3 scripts/make_variable.py --italic
python3 scripts/add_scripts.py
python3 scripts/make_otf.py
python3 scripts/build_mono.py
python3 scripts/build_mono.py --variable
[ -f build/SymbolsNerdFontMono-Regular.ttf ] && python3 scripts/build_icons.py || echo 'skipping icon fonts'
python3 scripts/package.py
