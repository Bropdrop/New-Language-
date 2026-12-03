#!/usr/bin/env bash
# Operator review only. This does not test sockets or child isolation.
set -euo pipefail
cd "$(dirname "$0")/../.."
review=reviews/distinction_003a_2026-12-02
archive=experiments/distinction_003a
mod=experiments.distinction_003a
temporary=$(mktemp -d)
trap 'rm -rf -- "$temporary"' EXIT
python - <<'PY'
from hashlib import sha256
import json
from pathlib import Path
inventory = Path('reviews/distinction_003a_2026-12-02/evidence/original_files_sha256.json')
science = {'Missing_Distinction_Research_Note.pdf', 'PROTOCOL.json',
           'RESEARCH_LOG.txt', 'THEORY.txt', 'make_report.py', 'run_experiment.py',
           'sources.json', 'synthesis.py', 'verify.py', 'world.py'}
for name, expected in json.loads(inventory.read_text()).items():
    # The receipt preserves all 97 original hashes. The ongoing gate protects
    # scientific archives, while allowing future root roadmap/README updates.
    if name not in science and not name.startswith(('experiments/', 'results/', 'figures/')):
        continue
    if sha256(Path(name).read_bytes()).hexdigest() != expected:
        raise SystemExit('Reviewed original file changed: ' + name)
PY
for manifest in SHA256SUMS.txt experiments/distinction_002{a,b}/SHA256SUMS.txt "$archive/SHA256SUMS.txt"; do
    sha256sum --check --quiet "$manifest"
done
python -m "$mod.verify" "$archive/evidence" > "$temporary/committed.json"
cmp "$archive/evidence/verification.json" "$temporary/committed.json"
python "$review/replay_inprocess.py" "$temporary/regenerated"
python -m "$mod.evaluator.score" "$temporary/regenerated"
python -m "$mod.verify" "$temporary/regenerated" > "$temporary/regenerated/verification.json"
python -m "$mod.controls" "$temporary/regenerated" > "$temporary/regenerated/controls.json"
for filename in frozen.jsonl freeze.json worlds.json evaluation.json verification.json controls.json; do
    cmp "$archive/evidence/$filename" "$temporary/regenerated/$filename"
done
python "$review/audit_pairs.py" > "$temporary/pair_audit.json"
cmp "$review/evidence/pair_audit.json" "$temporary/pair_audit.json"
echo '003A numerical review, in-process regeneration, controls and pair diagnostic passed.'
echo 'Socket transport, child process caps and model isolation are outside this command.'
