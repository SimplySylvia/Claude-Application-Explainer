#!/usr/bin/env bash
# The fixture app and its finished demo guide, in the default sibling folder.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
SCRIPTS="$ROOT/skills/application-explainer/scripts"
bash "$ROOT/evals/_fixture/make-app.sh"
python3 "$SCRIPTS/start/new_guide.py" --repo app --app Shopfront --no-hub
cp -R "$ROOT/docs/demo/source/." shopfront-guide/
python3 "$SCRIPTS/upkeep/ledger.py" shopfront-guide
python3 shopfront-guide/build/build.py --no-hub
