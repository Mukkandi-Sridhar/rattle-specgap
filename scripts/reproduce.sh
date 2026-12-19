#!/usr/bin/env bash
# Run every AnTT core fixture under --kernel new, proved and both, then summarize.
# Run scripts/build_antt.sh first.
set -euo pipefail

DIR=${RATTLE_DIR:-third_party/rattle}
HERE=$(cd "$(dirname "$0")/.." && pwd)
COMMIT=$(git -C "$DIR" rev-parse --short=7 HEAD)
OUT="$HERE/results/baseline-$COMMIT.jsonl"

python3 -I "$HERE/scripts/baseline.py" "$DIR/antt" "$OUT" -j "${JOBS:-$(nproc)}"
python3 -I "$HERE/scripts/summarize.py" "$OUT" | tee "$HERE/results/baseline-$COMMIT.summary.txt"
python3 -I "$HERE/scripts/summarize.py" "$OUT" --csv "$HERE/results/baseline-$COMMIT.csv" > /dev/null
