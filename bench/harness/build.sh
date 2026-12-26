#!/bin/sh
# Build Breakspan with every cache and output inside bench/.
set -eu
cd "$(dirname "$0")/../.."
bin="$(dirname "$(rustup which cargo 2>/dev/null || command -v cargo)")"
export CARGO_HOME="$PWD/bench/.cargo" CARGO_TARGET_DIR="$PWD/bench/.target" PATH="$bin:$PATH"
exec nice -n 10 cargo build --locked --release -j 2 -p breakspan-cli
