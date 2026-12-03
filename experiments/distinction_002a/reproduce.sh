#!/usr/bin/env bash
# Run from any directory. Keep committed evidence available for comparison.
set -euo pipefail
cd "$(dirname "$0")/../.."
d=experiments/distinction_002a
out=$(mktemp -d)
trap 'rm -rf -- "$out"' EXIT

sha256sum --check "$d/SHA256SUMS.txt"
python -m experiments.distinction_002a.verify "$d/proposal.json" "$d/evidence.json" > "$out/committed.json"
cmp "$d/verification.json" "$out/committed.json"

python -m experiments.distinction_002a.run "$d/proposal.json" > "$out/evidence.json"
python -m experiments.distinction_002a.verify "$d/proposal.json" "$out/evidence.json" > "$out/verification.json"
cmp "$d/evidence.json" "$out/evidence.json"
cmp "$d/verification.json" "$out/verification.json"

python -m experiments.distinction_002a.checks > "$out/controls.json"
cmp "$d/controls.json" "$out/controls.json"
echo "DISTINCTION-002A committed replay, regeneration, independent replay and controls passed."
