#!/usr/bin/env bash
# The fixture app and its demo guide, then a commit that makes one gotcha false: createOrder catches its errors.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
bash "$ROOT/evals/ask-the-guide/fixture.sh"
git -C shopfront-guide config engram.check true
git -C shopfront-guide add -A
git -C shopfront-guide -c user.name=t -c user.email=t@example.com commit -qm "Guide"
bash "$ROOT/evals/_fixture/catch-order-errors.sh"
