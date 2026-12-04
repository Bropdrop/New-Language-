"""Measure both the actual legacy image and the exact added enforcement sources."""
from pathlib import Path
from hashlib import sha256
from experiments.distinction_008b.registry import INPUTS

ROOT = Path(__file__).resolve().parents[2]
EXTRA = tuple("experiments/distinction_008c/"+n for n in
              ("PROTOCOL.md","statements.py","measurement.py","gate.py","bridge.py"))
FILES = tuple(INPUTS)+EXTRA


def measure(root=ROOT):
    rows = []
    for name in FILES:
        rows.append(sha256((root/name).read_bytes()).hexdigest()+"  "+name+"\n")
    old = "".join(rows[:len(INPUTS)]).encode()
    all_rows = "".join(rows).encode()
    return sha256(old).digest(),sha256(all_rows).digest()
