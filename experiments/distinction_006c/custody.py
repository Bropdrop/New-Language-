"""External custody gate. Trust comes from the custodian relationship outside this repository."""
from hashlib import sha256
from itertools import permutations
from pathlib import Path
import re
import subprocess
from .wire import HERE, digest, frozen_design, read, require, validate_packet, word

PRINCIPAL = "vce-family-custodian"
NAMESPACE = "vce-006c-v1"
ATTESTATIONS = ("family_independent_of_vocabulary", "family_independent_of_search",
                "family_independent_of_memory_selection", "family_independent_of_evaluation_design",
                "source_and_target_disjoint", "evaluator_isolated", "no_post_selection")


def hash64(s):
    return isinstance(s,str) and re.fullmatch(r"[0-9a-f]{64}",s) is not None


def signed(path, trusted):
    raw = path.read_bytes()
    checked = subprocess.run(["ssh-keygen","-Y","verify","-f",str(trusted),"-I",PRINCIPAL,
                              "-n",NAMESPACE,"-s",str(path)+".sig"],input=raw,capture_output=True)
    require(checked.returncode==0,"untrusted or changed custody signature")
    return read(path)


def admission(folder, trusted):
    r = signed(folder/"reservation.json",trusted)
    require(r["version"]==1 and r["design_sha256"]==frozen_design(),"wrong protocol or freeze")
    require(hash64(r["run_id"]) and hash64(r["opening_sha256"]),"invalid commitment")
    require(set(r["attestations"])==set(ATTESTATIONS) and all(v is True for v in r["attestations"].values()),
            "independent custody not attested")
    for field in ("custodian","provenance_record","freeze_publication_record","access_record","sampling_record"):
        require(isinstance(r[field],str) and r[field].strip(),"missing provenance reference")
    families = r["families"]
    require(type(families) is list and 2<=len(families)<=8,"independent family cohort missing")
    names = [f["id"] for f in families]
    require(all(hash64(x) for x in names) and len(set(names))==len(names),"invalid family handles")
    require(all(hash64(f["realization_sha256"]) and type(f["tasks"]) is int and 16<=f["tasks"]<=256
                for f in families),"unbounded or uncertified family")
    packet = read(folder/"observations.json")
    validate_packet(packet,True)
    require(r["packet_sha256"]==digest(packet) and [f["tasks"] for f in families]==list(map(len,packet)),
            "public packet differs from allocation")
    return r,packet


def orbit(table):
    # Label-preserving lane permutation and optional output complement. Other equivalences need external review.
    variants = []
    for perm in permutations(range(4)):
        key = 0
        for i in range(16):
            j = sum(((i>>k)&1)<<p for k,p in enumerate(perm))
            key |= ((table>>j)&1)<<i
        variants.extend((key,65535-key))
    return min(variants)


def novelty(tables):
    development = read(HERE.parent/"distinction_006b"/"evidence"/"grid.json")["tables"]
    seen = {orbit(t) for t in development}
    for family in tables:
        for t in family:
            require(word(t,65536),"invalid local outcome")
            require(all(any((t>>i ^ t>>(i^(1<<j)))&1 for i in range(16)) for j in range(4)),
                    "possible lifted three-input source")
            code = orbit(t)
            require(code not in seen,"repeated or development-equivalent interface task")
            seen.add(code)


def release(folder,trusted,reservation,submissions):
    receipt = signed(folder/"release.json",trusted)
    require(receipt.get("stage")=="submissions_frozen_before_opening"
            and receipt.get("reservation_sha256")==digest(reservation)
            and receipt.get("submission_sha256")==digest(submissions)
            and bool(receipt.get("freeze_publication_record")),"missing or mismatched pre-opening receipt")
    opened = read(folder/"opening.json")
    require(digest(opened)==reservation["opening_sha256"] and hash64(opened["salt"]),"opening mismatch")
    require([f["id"] for f in opened["families"]]==[f["id"] for f in reservation["families"]],"family substitution")
    tables = []
    for family,meta in zip(opened["families"],reservation["families"],strict=True):
        path = folder/"realizations"/(meta["id"]+".json")
        require(sha256(path.read_bytes()).hexdigest()==meta["realization_sha256"],"realization evidence changed")
        dossier = read(path)
        require(dossier["id"]==meta["id"] and dossier["tables_sha256"]==digest(family["tables"])
                and all(isinstance(dossier.get(s),str) and dossier[s].strip()
                        for s in ("world_specification","independent_replay","fidelity_certificate","exposure_review")),
                "missing family fidelity evidence")
        require(len(family["tables"])==meta["tasks"],"incomplete reserved evaluation")
        tables.append(family["tables"])
    novelty(tables)
    return tables
