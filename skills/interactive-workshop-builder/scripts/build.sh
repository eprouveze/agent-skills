#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/../assets/workshop"
npx --yes --package typescript@5.9.3 tsc app.ts participant.ts --target ES2022 --module ES2022 --lib ES2022,DOM,DOM.Iterable --strict
