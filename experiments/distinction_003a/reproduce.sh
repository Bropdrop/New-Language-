#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
d=experiments/distinction_003a
mod=experiments.distinction_003a
out=$(mktemp -d)
trap 'rm -rf -- "$out"' EXIT
for manifest in SHA256SUMS.txt experiments/distinction_002{a,b}/SHA256SUMS.txt "$d/SHA256SUMS.txt"; do
    sha256sum --check --quiet "$manifest"
done
python -m "$mod.verify" "$d/evidence" > "$out/committed.json"
cmp "$d/evidence/verification.json" "$out/committed.json"

python -m "$mod.pilot" "$out"
cmp "$d/evidence/freeze.json" "$out/freeze.json"
python -m "$mod.evaluator.score" "$out"
python -m "$mod.verify" "$out" > "$out/verification.json"
python -m "$mod.controls" "$out" > "$out/controls.json"
for file in frozen.jsonl freeze.json worlds.json evaluation.json verification.json controls.json; do
    cmp "$d/evidence/$file" "$out/$file"
done
echo '003A committed replay, regeneration, independent certification and negative controls passed.'
