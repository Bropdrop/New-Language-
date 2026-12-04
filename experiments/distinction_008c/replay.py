"""Validate the archived public signatures and independently replay with unrelated fresh keys."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from . import boundaries, controls, dependency_audit, run, verify


def main():
    here = run.HERE
    for name in ("baseline.sha256","DESIGN.sha256","SOURCE.sha256","EVIDENCE.sha256"):
        for line in (here/name).read_text().splitlines():
            expected,path = line.split("  ",1)
            if hashlib.sha256((here.parents[1]/path).read_bytes()).hexdigest()!=expected:
                raise ValueError("manifest mismatch: "+path)
    archived = here/"evidence"
    verified_prior = verify.prior.audit(verify.OLD)
    if verify.encode(verified_prior)!=(verify.OLD/"report.json").read_bytes():
        raise ValueError("incorrect inherited comparison")
    report = (archived/"report.json").read_bytes()
    if verify.encode(verify.audit(archived))!=report:
        raise ValueError("signed archive or invoice")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        run.collect(folder)
        fresh = verify.read(folder/"authenticated.json")
        original = verify.read(archived/"authenticated.json")
        if set(fresh["public_keys"]) & set(original["public_keys"]):
            raise ValueError("expected independent fresh signing roles")
        if verify.encode(verify.audit(folder))!=report:
            raise ValueError("rekeyed result differs")
        if (folder/"sessions.json.gz").read_bytes()!=(archived/"sessions.json.gz").read_bytes():
            raise ValueError("different protected releases")
    tests = {"lifecycle":controls.checks(),"real_backend":boundaries.check()}
    if verify.encode(tests)!=(archived/"faults.json").read_bytes():
        raise ValueError("fault replay differs")
    if verify.encode(dependency_audit.check())!=(archived/"dependency.json").read_bytes():
        raise ValueError("project dependency qualification")
    print("008C verified the archived signatures, rekeyed fleet, protected outcomes, recovery controls and invoices.")


if __name__=="__main__":
    main()
