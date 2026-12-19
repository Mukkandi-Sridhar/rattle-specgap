#!/usr/bin/env bash
# Clone Rattle at the commit these results were taken from and build antt and antt-core.
#
# Needs x86-64 Linux, rustup (it picks up the pinned nightly from rust-toolchain.toml),
# a C compiler, about 9 GiB of RAM and ~15 minutes. Set RATTLE_DIR to reuse a clone.
# PLAIN=1 also builds antt-core with tools/cfg/plain-way.toml (the main kernel with its
# optimisations off) into antt/target-plain, for KernelDiff's third oracle.
set -euo pipefail

RATTLE_COMMIT=3237c1496bb7566637d2bacf51c67d8c984d4e56
DIR=${RATTLE_DIR:-third_party/rattle}

if [ "$(uname -sm)" != "Linux x86_64" ]; then
  echo "warning: AnTT is only tested upstream on x86-64 Linux, this is $(uname -sm)" >&2
fi

if [ ! -d "$DIR/.git" ]; then
  git clone --depth 1 https://github.com/anthropics/rattle "$DIR"
fi
if [ "$(git -C "$DIR" rev-parse HEAD)" != "$RATTLE_COMMIT" ]; then
  git -C "$DIR" fetch --depth 1 origin "$RATTLE_COMMIT"
  git -C "$DIR" checkout --quiet "$RATTLE_COMMIT"
fi

cd "$DIR/antt"
cargo build --release -p antt -p antt-core
echo "built: $(pwd)/target/release/antt-core"
if [ "${PLAIN:-0}" = 1 ]; then
  cargo build --release --config tools/cfg/plain-way.toml -p antt-core --target-dir target-plain
  echo "built: $(pwd)/target-plain/release/antt-core"
fi
