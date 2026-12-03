#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
d=experiments/distinction_003b
mod=experiments.distinction_003b
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
for manifest in SHA256SUMS.txt experiments/distinction_{002a,002b,003a}/SHA256SUMS.txt "$d/baseline.sha256" "$d/SHA256SUMS.txt"; do
    sha256sum --check --quiet "$manifest"
done
python -m "$mod.collect" "$d/evidence/allocation.json" "$tmp/replay"
for f in commitment.json frozen.jsonl freeze.json; do
    cmp "$d/evidence/$f" "$tmp/replay/$f"
done
cp "$d/evidence/allocation.json" "$tmp/replay/"
python -m "$mod.score" "$tmp/replay"
python -m "$mod.verify" "$tmp/replay"
python -m "$mod.controls" "$tmp/replay"
for f in evaluation.json verification.json controls.json; do
    cmp "$d/evidence/$f" "$tmp/replay/$f"
done
echo '003B manifests, 160 pipe transcripts, frozen decisions, census, independent numerical replay and controls agree.'
