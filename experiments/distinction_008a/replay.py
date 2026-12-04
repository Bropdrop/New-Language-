"""Replay the public decisions before reading the seed, then check every evidence byte."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from . import controls, run, verify


def check_manifests():
    root = run.HERE.parents[1]
    for name in ("baseline.sha256","DESIGN.sha256","CERTIFICATES.sha256","SOURCE.sha256","EVIDENCE.sha256"):
        for line in (run.HERE/name).read_text().splitlines():
            digest,filename = line.split("  ",1)
            if hashlib.sha256((root/filename).read_bytes()).hexdigest()!=digest:
                raise ValueError(f"SHA-256 mismatch in {filename}")


def main():
    check_manifests()
    archived = run.HERE/"evidence"
    if run.encode(verify.audit(archived))!=(archived/"report.json").read_bytes():
        raise ValueError("published audit differs from independently earned invoice")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        run.freeze(folder)
        for path in folder.iterdir():
            if path.read_bytes()!=(archived/path.name).read_bytes():
                raise ValueError("pre-allocation discrepancy: "+path.name)
        verify.check_public(folder,verify.d.public())
        (folder/"seed.txt").write_bytes((archived/"seed.txt").read_bytes())
        run.collect(folder)
        report = verify.audit(folder)
        (folder/"report.json").write_bytes(run.encode(report))
        (folder/"controls.json").write_bytes(run.encode(controls.checks(folder,report)))
        if {p.name for p in folder.iterdir()}!={p.name for p in archived.iterdir()}:
            raise ValueError("archive scope mismatch")
        for path in folder.iterdir():
            if path.read_bytes()!=(archived/path.name).read_bytes():
                raise ValueError("regenerated evidence differs: "+path.name)
    print("008A reproduced 6,144 public value certificates, all deployments, invoices and controls.")


if __name__=="__main__":
    main()
