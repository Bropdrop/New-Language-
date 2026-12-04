"""Future accession wrapper. Verify offline RFC 3161 tokens before disclosing or scoring anything."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess

from .wire import HERE, digest, frozen_design, read, require
from .custody import admission, release, signed
from .run import committed_output, isolated_submission


def file_digest(path):
    return sha256(path.read_bytes()).hexdigest()


def qualified_freeze():
    frozen_design()
    manifest = HERE/"QUALIFICATION.sha256"
    for line in manifest.read_text().splitlines():
        expected,name = line.split("  ",1)
        require(file_digest(HERE/name)==expected,"future protocol freeze changed")
    return manifest


def verified_time(payload, token, tsa_ca):
    for options in (["-verify","-data",str(payload),"-in",str(token),"-CAfile",str(tsa_ca)],
                    ["-reply","-in",str(token),"-text"]):
        p = subprocess.run(["openssl","ts",*options],capture_output=True,text=True,timeout=30,
                           env={**os.environ,"LC_ALL":"C"})
        require(p.returncode==0,"timestamp verification failed")
    match = re.search(r"^Time stamp: (.+) GMT$",p.stdout,re.MULTILINE)
    require(match is not None,"missing authenticated UTC timestamp")
    # OpenSSL prints optional fractional seconds; the digest links establish order even within one second.
    stamp = re.sub(r"(\d\d:\d\d:\d\d)\.\d+",r"\1",match[1])
    return datetime.strptime(stamp,"%b %d %H:%M:%S %Y").replace(tzinfo=timezone.utc)


def timeline(stage,folder,tsa_ca,r,receipt=None):
    stages = [("design",qualified_freeze()),("reservation",folder/"reservation.json")]
    require(r.get("qualification_sha256")==file_digest(stages[0][1])
            and r.get("design_token_sha256")==file_digest(folder/"design.tsr"),"unbound policy timestamp")
    if stage=="score":
        require(receipt is not None
                and receipt.get("reservation_token_sha256")==file_digest(folder/"reservation.tsr")
                and receipt.get("submission_token_sha256")==file_digest(folder/"submissions.tsr"),
                "unbound prior timestamp on release")
        stages.extend([("submissions",folder/"submissions.json"),("release",folder/"release.json")])
    times = [verified_time(payload,folder/(name+".tsr"),tsa_ca) for name,payload in stages]
    require(times==sorted(times),"timestamps out of sequence")
    return {name:stamp.isoformat() for (name,_),stamp in zip(stages,times,strict=True)}


def main():
    cmd = argparse.ArgumentParser()
    cmd.add_argument("stage",choices=["submit","score"])
    cmd.add_argument("folder",type=Path)
    cmd.add_argument("--trusted-signers",required=True,type=Path)
    cmd.add_argument("--tsa-ca",required=True,type=Path)
    args = cmd.parse_args()
    folder = args.folder
    # Verify reservation signature before timestamps, then claim its public observation packet.
    r = signed(folder/"reservation.json",args.trusted_signers)
    receipt = signed(folder/"release.json",args.trusted_signers) if args.stage=="score" else None
    chronology = timeline(args.stage,folder,args.tsa_ca,r,receipt)
    checked,packet = admission(folder,args.trusted_signers)
    require(r==checked,"reservation changed during admission")
    if args.stage=="submit":
        committed_output(folder/"submissions.json",isolated_submission(packet))
        return
    from .verify import score
    submissions = read(folder/"submissions.json")
    tables = release(folder,args.trusted_signers,r,submissions)
    report = score(read(HERE/"evidence"/"policy.json"),packet,submissions,tables,final=True)
    report.update(timestamp_utc=chronology,reservation_sha256=digest(r),
                  disposition="authenticated chronology; independent review of provenance, isolation and fidelity required")
    committed_output(folder/"timestamped_interface_score.json",report)


if __name__=="__main__":
    main()
