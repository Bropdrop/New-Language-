"""Replay original and fresh signed matrices, actual winner and paired integrity controls."""
import gzip
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from . import adversarial,controls,run,verify


def keys(folder):
    archive = json.loads(gzip.decompress((folder/"signed.json.gz").read_bytes()))
    return {key for rows in [*archive["matrix"].values(),archive["physical"]]
            for tenant in rows for key in tenant["keys"]}


def main():
    here = run.HERE
    for name in ("baseline.sha256","DESIGN.sha256","SOURCE.sha256","EVIDENCE.sha256"):
        for line in (here/name).read_text().splitlines():
            expected,path = line.split("  ",1)
            if hashlib.sha256((here.parents[1]/path).read_bytes()).hexdigest()!=expected:
                raise ValueError("manifest mismatch: "+path)
    archive = here/"evidence"
    if verify.encode(verify.reference.audit(verify.REF))!=(verify.REF/"report.json").read_bytes():
        raise ValueError("unverified 008C comparison")
    expected = (archive/"report.json").read_bytes()
    if verify.encode(verify.audit(archive))!=expected:
        raise ValueError("archived comparison mismatch")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        panel = controls.check()
        (folder/"controls.json").write_bytes(run.encode(panel))
        if (folder/"controls.json").read_bytes()!=(archive/"controls.json").read_bytes():
            raise ValueError("eligibility mismatch")
        sizes,physical = run.matrix(folder,list(panel["profiles"]))
        matrix = verify.read(folder/"matrix.json")
        for profile,size in [*sizes.items(),(matrix["winner"],physical)]:
            if not 0 < size <= matrix["rows"][profile]["reservation"] < size+262144:
                raise ValueError("physical database does not justify billed reservation")
        if (folder/"matrix.json").read_bytes()!=(archive/"matrix.json").read_bytes():
            raise ValueError("matrix or prices changed")
        if verify.encode(verify.audit(folder))!=expected or keys(folder)&keys(archive):
            raise ValueError("fresh-key comparison failed")
        if verify.encode(adversarial.checks(folder))!=(archive/"adversarial.json").read_bytes():
            raise ValueError("fault audit changed")
    print("008D verified all sixteen protected architectures, paired invoices, fresh-key replay and actual winning fleet.")
    return {"database_bytes":sizes,"physical_winner_database_bytes":physical}


if __name__=="__main__":
    main()
