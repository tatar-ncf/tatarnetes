#!/usr/bin/env bash
# Rebuild every artefact: mockups, patterns, embroidery files, cutting tiles, tech pack.
set -euo pipefail
cd "$(dirname "$0")"
[ -d .venv ] || { python3 -m venv .venv && .venv/bin/pip install -q reportlab pypdf shapely fonttools pillow numpy; }
mkdir -p build
export PYTHONPATH=src
.venv/bin/python src/mockups.py
.venv/bin/python src/build_art.py
.venv/bin/python src/techpack.py
