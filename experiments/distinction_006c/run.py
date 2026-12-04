"""Staged collection and evaluation. Use separate custody and investigator environments for a final run."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import json

from .wire import HERE, digest, encoded, frozen_design, read, require, validate_packet


def isolated_submission(packet):
    policy = read(HERE/"evidence"/"policy.json")
    results = [dict(witnesses=None,checkpoints=[]) for _ in packet]
    for checkpoint in policy["checkpoints"]:
        arms = [{} for _ in packet]
        for name,entry in checkpoint.items():
            own = dict(library=entry["library"],programs=entry["programs"],witnesses=policy["witnesses"])
            with tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                shutil.copyfile(HERE/"investigator.py",work/"investigator.py")
                (work/"arm.json").write_bytes(encoded(own))
                child = subprocess.run([sys.executable,"-I","-S","-B","investigator.py","arm.json"],
                                       cwd=work,input=encoded(packet),capture_output=True,check=True,timeout=60)
            for arm,result,output in zip(arms,results,json.loads(child.stdout),strict=True):
                arm[name] = output["programs"]
                if result["witnesses"] is None:
                    result["witnesses"] = output["witnesses"]
                require(result["witnesses"]==output["witnesses"],"arm diagnostic mismatch")
        for result,arm in zip(results,arms,strict=True):
            result["checkpoints"].append(arm)
    return results


def committed_output(path,data):
    if path.exists():
        require(path.read_bytes()==encoded(data),"existing output differs; retain prior attempt")
    else:
        with path.open("xb") as stream:
            stream.write(encoded(data))


def dev_tables():
    # Archived IDs are public. Recompute the focal output from each 2x2 grid, independently of archived replies.
    raw = read(HERE.parent/"distinction_006b"/"evidence"/"grid.json")
    from experiments.distinction_006b.grid import focal
    rows = []
    for t in raw["tables"]:
        values = [focal(t,[[i&1,(i>>1)&1],[(i>>2)&1,(i>>3)&1]])[0][0] for i in range(16)]
        rows.append(sum(bit<<j for j,bit in enumerate(values)))
    require(rows==raw["tables"],"development dynamics mismatch")
    return [rows]


def develop(stage,folder):
    frozen_design()
    tables = dev_tables()
    probes = (0,3,5,6,9,10,12,15)
    packet = [[sum(((t>>k)&1)<<j for j,k in enumerate(probes)) for t in family] for family in tables]
    validate_packet(packet,False)
    if stage=="submit":
        committed_output(folder/"submissions.json",isolated_submission(packet))
    else:
        from .verify import score
        report = score(read(HERE/"evidence"/"policy.json"),packet,read(folder/"submissions.json"),tables)
        committed_output(folder/"development.json",report)


def external(stage,folder,trusted):
    from .custody import admission, release
    reservation,packet = admission(folder,trusted)
    if stage=="submit":
        committed_output(folder/"submissions.json",isolated_submission(packet))
    else:
        from .verify import score
        submissions = read(folder/"submissions.json")
        tables = release(folder,trusted,reservation,submissions)
        report = score(read(HERE/"evidence"/"policy.json"),packet,submissions,tables,final=True)
        report["reservation_sha256"] = digest(reservation)
        report["interpretation"] = "Numerical interface replay; external provenance and family-fidelity review required."
        committed_output(folder/"interface_score.json",report)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode",choices=["development","external"])
    parser.add_argument("stage",choices=["submit","score"])
    parser.add_argument("directory",type=Path)
    parser.add_argument("--trusted-signers",type=Path)
    args = parser.parse_args()
    if args.mode=="development":
        develop(args.stage,args.directory)
    else:
        if not args.trusted_signers:
            parser.error("external runs require a previously trusted custodian key")
        external(args.stage,args.directory,args.trusted_signers)


if __name__=="__main__":
    main()
