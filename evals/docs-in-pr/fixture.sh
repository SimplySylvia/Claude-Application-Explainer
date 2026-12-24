#!/usr/bin/env bash
# The fixture app with a remote and its demo guide, then a branch that makes one gotcha false.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
bash "$ROOT/evals/ask-the-guide/fixture.sh"
git -C shopfront-guide config engram.check true
git -C shopfront-guide add -A
git -C shopfront-guide -c user.name=t -c user.email=t@example.com commit -qm "Guide"
git -C app branch -M main
git init -q --bare origin.git
git -C app remote add origin "$PWD/origin.git"
git -C app push -q origin main
git -C app checkout -q -b order-errors
bash "$ROOT/evals/_fixture/catch-order-errors.sh"
