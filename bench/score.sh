#!/bin/sh
# Rebuild everything the score needs from committed files, then score.
set -eu
cd "$(dirname "$0")"
[ -x .target/release/breakspan ] || harness/build.sh
python3 harness/adapter.py --bspan
python3 harness/score.py "$@"
