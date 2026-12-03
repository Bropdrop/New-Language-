#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
d=experiments/distinction_002b
mod=experiments.distinction_002b
out=$(mktemp -d)
trap 'rm -rf -- "$out"' EXIT

sha256sum --check SHA256SUMS.txt
sha256sum --check experiments/distinction_002a/SHA256SUMS.txt
sha256sum --check "$d/SHA256SUMS.txt"
python -m "$mod.verify" "$d" > "$out/committed.json"
cmp "$d/verification.json" "$out/committed.json"

python -m "$mod.calibrate" > "$out/calibration.json"
python -m "$mod.develop" "$out"
cmp "$d/freeze.json" "$out/freeze.json"
python -m "$mod.run" "$out"
python -m "$mod.verify" "$out" > "$out/verification.json"
python -m "$mod.checks" "$out" > "$out/controls.json"
for name in calibration candidates proposal development freeze reserved verification controls; do
    cmp "$d/$name.json" "$out/$name.json"
done
echo "DISTINCTION-002B committed replay, regeneration, independent replay and controls passed."
