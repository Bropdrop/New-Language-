"""Verify archives, regenerate the receipt qualification, execute all gates and audit the invoices."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from .controls import checks
from .run import HERE, freeze, collect, encode
from .verify import audit


def main():
    root = HERE.parents[1]
    for name in ("baseline.sha256","DESIGN.sha256","DECISIONS.sha256","SOURCE.sha256","EVIDENCE.sha256"):
        for line in (HERE/name).read_text().splitlines():
            expected,filename = line.split("  ",1)
            if hashlib.sha256((root/filename).read_bytes()).hexdigest()!=expected:
                raise ValueError("digest mismatch: "+filename)
    evidence = HERE/"evidence"
    if encode(audit(evidence))!=(evidence/"report.json").read_bytes():
        raise ValueError("committed audit mismatch")
    with TemporaryDirectory() as tmp:
        d = Path(tmp)
        plan = freeze()
        (d/"decisions.json").write_bytes(encode(plan))
        if (d/"decisions.json").read_bytes()!=(evidence/"decisions.json").read_bytes():
            raise ValueError("pre-allocation choices differ")
        seed = (evidence/"seed.txt").read_bytes()
        (d/"seed.txt").write_bytes(seed)
        collect(seed.decode().strip(),plan,d)
        report = audit(d)
        (d/"report.json").write_bytes(encode(report))
        (d/"controls.json").write_bytes(encode(checks(d,report)))
        if {f.name for f in d.iterdir()}!={f.name for f in evidence.iterdir()}:
            raise ValueError("incomplete archive")
        for f in d.iterdir():
            if f.read_bytes()!=(evidence/f.name).read_bytes():
                raise ValueError("byte mismatch: "+f.name)
    print("007E reproduced precommitted admissions, cold abstentions, certificates and all invoices.")


if __name__=="__main__":
    main()
