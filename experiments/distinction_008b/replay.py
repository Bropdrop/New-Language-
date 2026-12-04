"""Regenerate all binary proofs and independent economic evidence without changing the archive."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from . import controls,plot,run,transport_audit,verify


def main():
    root = run.HERE.parents[1]
    for name in ("baseline.sha256","DESIGN.sha256","CONTRACTS.sha256","SOURCE.sha256","EVIDENCE.sha256"):
        for line in (run.HERE/name).read_text().splitlines():
            digest,path = line.split("  ",1)
            if hashlib.sha256((root/path).read_bytes()).hexdigest()!=digest:
                raise ValueError("manifest mismatch: "+path)
    archive = run.HERE/"evidence"
    if verify.encode(verify.audit(archive))!=(archive/"report.json").read_bytes():
        raise ValueError("false archived result")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        run.freeze(folder)
        for f in folder.iterdir():
            if f.read_bytes()!=(archive/f.name).read_bytes():
                raise ValueError("public freeze mismatch: "+f.name)
        verify.public(folder)
        (folder/"seed.txt").write_bytes((archive/"seed.txt").read_bytes())
        run.collect(folder)
        report = verify.audit(folder)
        if plot.chart(report)!=(run.HERE/"costs.svg").read_text():
            raise ValueError("incorrect cost figure")
        (folder/"report.json").write_bytes(verify.encode(report))
        (folder/"controls.json").write_bytes(verify.encode(controls.checks(folder,report)))
        (folder/"transport.json").write_bytes(verify.encode(transport_audit.audit(folder,report)))
        if {f.name for f in folder.iterdir()}!={f.name for f in archive.iterdir()}:
            raise ValueError("incomplete evidence")
        for path in folder.iterdir():
            if path.read_bytes()!=(archive/path.name).read_bytes():
                raise ValueError("evidence mismatch: "+path.name)
    print("008B reproduced versioned proofs, all 256 paired deployments, revocations and complete invoices.")


if __name__=="__main__":
    main()
