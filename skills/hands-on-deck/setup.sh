#!/usr/bin/env bash
# hands-on-deck — per-host bootstrap. Run once per machine: bash setup.sh
set -e
cd "$(dirname "$0")/scripts"
python3 -m venv .venv
. .venv/bin/activate
pip install -q python-pptx Pillow playwright
python3 -m playwright install chromium
echo "hands-on-deck ready (venv + chromium installed)."
