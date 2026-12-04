"""Rebuild both freezes, open the development sources, rerun independent checks and compare bytes."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil

from . import broker
from .checks import exercise
from .verify import HERE, audit, encode, read

ROOT = HERE.parents[1]
EVIDENCE = HERE/"evidence"


def manifest(root, path):
    for line in path.read_text().splitlines():
        h,relative = line.split("  ",1)
        if sha256((root/relative).read_bytes()).hexdigest() != h:
            raise ValueError("manifest mismatch: "+relative)


def replay():
    for name in ("PACKET","DESIGN","SOURCE","EVIDENCE"):
        manifest(HERE,HERE/(name+".sha256"))
    manifest(ROOT,HERE/"BASELINE.sha256")
    packet_files = set(read(EVIDENCE,"preservation.json")["intentionally_updated"])
    if packet_files != {".github/README.md","RESEARCH.md"}:
        raise ValueError("unexpected baseline exceptions")
    with TemporaryDirectory() as tmp:
        out = Path(tmp)
        for name in ("seed.txt","commitment.txt"):
            shutil.copyfile(EVIDENCE/name,out/name)
        seed = (out/"seed.txt").read_text().strip()
        broker.stage(out,seed,32)
        broker.stage(out,seed,64)
        broker.opening(out,seed)
        report = audit(out)
        (out/"verification.json").write_bytes(encode(report))
        (out/"controls.json").write_bytes(encode(exercise(out,report)))
        expected = {p.name for p in EVIDENCE.iterdir()} - {"preservation.json"}
        if expected != {p.name for p in out.iterdir()}:
            raise ValueError("regeneration scope changed")
        for name in sorted(expected):
            if (out/name).read_bytes() != (EVIDENCE/name).read_bytes():
                raise ValueError("regenerated evidence differs: "+name)
    print("011A verified 40 development sessions, finite exclusions, release gates and equal-service invoices. Independent-family CEI: NOT_RUN.")


if __name__ == "__main__":
    replay()
