#!/usr/bin/env bash
# setup.sh — idempotent bootstrap for the medium-reader skill.
#
# Creates a local .venv and installs Python dependencies. Drives real Google
# Chrome (channel="chrome") because Cloudflare flags bundled Chromium.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$HERE"

PY="$(command -v python3 || true)"
[ -n "$PY" ] || { echo "setup: python3 not found on PATH" >&2; exit 1; }

if [ ! -d .venv ]; then
  echo "setup: creating venv..."
  "$PY" -m venv .venv
fi
# shellcheck disable=SC1091
. .venv/bin/activate
python -m pip install -q --upgrade pip
python -m pip install -q -r requirements.txt
echo "setup: deps installed."

PROFILE_DIR="${MEDIUM_PROFILE_DIR:-$HOME/.config/agent-skills/medium-profile}"
mkdir -p "$PROFILE_DIR"
chmod 700 "$PROFILE_DIR"

python - <<'PYCHK'
import os, shutil, sys
try:
    import patchright  # noqa: F401
except Exception as e:
    print(f"setup: patchright import FAILED: {e}", file=sys.stderr)
    sys.exit(1)

chrome_mac = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
ok = (
    (sys.platform == "darwin" and os.path.exists(chrome_mac))
    or shutil.which("google-chrome")
    or shutil.which("google-chrome-stable")
    or shutil.which("chrome")
)
print(
    "setup: patchright OK; Google Chrome "
    + ("found." if ok else "NOT found — install Chrome from https://www.google.com/chrome/")
)
PYCHK

echo ""
echo "setup: profile dir ready at $PROFILE_DIR"
echo "setup: next step: . .venv/bin/activate && python scripts/login.py"
