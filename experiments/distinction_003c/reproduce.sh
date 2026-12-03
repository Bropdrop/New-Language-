#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
d=experiments/distinction_003c
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
sha256sum --check --quiet "$d/baseline.sha256"
sha256sum --check --quiet "$d/SHA256SUMS.txt"
python "$d/verify.py" "$d/evidence" > "$tmp/committed.json"
cmp "$tmp/committed.json" "$d/evidence/verification.json"
python "$d/basis.py" "$tmp/bases.json"
python "$d/family.py" "$tmp/bases.json" "$tmp/family.json"
python "$d/audit_policy.py" "$tmp/policy.json"
python "$d/verify.py" "$tmp" > "$tmp/verification.json"
python "$d/controls.py" "$tmp" > "$tmp/controls.json"
for f in bases family policy verification controls; do
    cmp "$d/evidence/$f.json" "$tmp/$f.json"
done
echo '003C baseline, complete bases, exhaustive Boolean family, policy audit and controls verified.'
