"""Offline byte replay and independent certification of the frozen drift study."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from .collect import archived, collect
from .controls import controls
from .verify import HERE, check_report, independent, read_data


def canonical(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()


def main():
    root = HERE.parents[1]
    for name in ("baseline.sha256","DESIGN.sha256","SOURCE.sha256","EVIDENCE.sha256"):
        for line in (HERE/name).read_text().splitlines():
            digest,file = line.split("  ",1)
            if hashlib.sha256((root/file).read_bytes()).hexdigest() != digest:
                raise ValueError("manifest mismatch: "+file)
    archive = HERE/"evidence"
    stored = json.loads((archive/"report.json").read_bytes())
    check_report(independent(read_data(archive)),stored)
    with TemporaryDirectory() as tmp:
        d = Path(tmp)
        seed = (archive/"seed.txt").read_bytes()
        (d/"seed.txt").write_bytes(seed)
        (d/"sessions.json.gz").write_bytes(archived(collect(seed.decode().strip())))
        records = read_data(d)
        report = independent(records)
        (d/"report.json").write_bytes(canonical(report))
        (d/"controls.json").write_bytes(canonical(controls(records,report)))
        if {p.name for p in d.iterdir()} != {p.name for p in archive.iterdir()}:
            raise ValueError("evidence file coverage")
        for p in d.iterdir():
            if p.read_bytes() != (archive/p.name).read_bytes():
                raise ValueError("regeneration mismatch: "+p.name)
    print("Verified 007C releases, drift responses, cost comparisons and byte replay.")


if __name__ == "__main__":
    main()
