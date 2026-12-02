#!/bin/sh
# Rebuild every deliverable from src/ (light work: rsvg-convert, ImageMagick, reportlab).
set -e
cd "$(dirname "$0")"
[ -d .venv ] || { python3 -m venv .venv && .venv/bin/pip -q install reportlab pypdf shapely fonttools pillow; }
export PYTHONPATH=src
rm -rf build/tiles
.venv/bin/python src/mockup.py all
.venv/bin/python src/build_art.py
F="$HOME/Library/Fonts/Lato-Bold.ttf"
for k in black heather forest cream burgundy navy; do
  magick mockups/hoodie-$k.png -resize 640x -gravity south -background white -splice 0x60 \
    -font "$F" -pointsize 30 -fill '#222' -annotate +0+12 "$k" build/ov_$k.png
done
magick \( build/ov_black.png build/ov_heather.png build/ov_forest.png +append \) \
       \( build/ov_cream.png build/ov_burgundy.png build/ov_navy.png +append \) -append mockups/colourways-overview.png
.venv/bin/python src/techpack.py
