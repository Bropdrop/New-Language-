"""Commit a disjoint allocation, broker both observation-only decisions, and freeze their wires."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from experiments.distinction_004a.allocation import canonical, digest
from .allocation import HERE, PLAN, allocate
from .collect import PUBLIC, collect

STAGED = (*PUBLIC,"experiments/distinction_005c/strategy.py")


def checksum(p):
    return sha256(p.read_bytes()).hexdigest()


def write_new(p,obj):
    with p.open("x") as f:
        print(json.dumps(obj,indent=2),file=f)


def new_allocation(private,commitment):
    master,salt = os.urandom(32),os.urandom(32)
    prior = set(json.loads((HERE/"evidence/allocation.json").read_text())["tables"])
    rejected = []
    for k in range(32):
        seed = sha256(master+k.to_bytes(4,"big")).digest()
        obj = allocate(seed,salt)
        if obj["status"]=="allocated" and prior.isdisjoint(obj["tables"]):
            break
        rejected.append(obj)
    else:
        write_new(private,dict(status="exhausted",master=master.hex(),rejected=rejected))
        write_new(commitment,dict(allocation_sha256=checksum(private)))
        raise RuntimeError("cohort allocation exhausted")
    obj.update(master=master.hex(),rejected=rejected,confirm_source=checksum(HERE/"CONFIRM_SOURCE.sha256"),
               confirm_protocol=checksum(HERE/"CONFIRMATION.md"))
    write_new(private,obj)
    write_new(commitment,dict(allocation_sha256=digest(obj)))


def decisions(d):
    diag = json.loads(PLAN.read_text())["batches"][0]
    records = list(map(json.loads,(d/"transcripts.jsonl").read_text().splitlines()))
    with (d/"selections.jsonl").open("x") as out:
        for i in range(0,len(records),3):
            with TemporaryDirectory() as staging:
                for name in STAGED:
                    dest = Path(staging)/name
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(HERE.parents[1]/name,dest)
                payload = [diag,records[i]["labels"],records[i+2]]
                proc = subprocess.run([sys.executable,"-E","-s","-B","-m","experiments.distinction_005c.strategy"],
                                      cwd=staging,env={"LC_ALL":"C"},input=json.dumps(payload),text=True,
                                      stdout=subprocess.PIPE,check=True)
                out.write(canonical(json.loads(proc.stdout)).decode()+"\n")
    files = [d/"freeze.json",d/"selections.jsonl",HERE/"CONFIRM_SOURCE.sha256",HERE/"CONFIRMATION.md"]
    write_new(d/"decision_freeze.json",dict(staged=STAGED,files={p.name:checksum(p) for p in files}))


if __name__=="__main__":
    mode,*paths = sys.argv[1:]
    if mode=="allocate":
        new_allocation(*map(Path,paths))
    elif mode=="collect":
        private,d = map(Path,paths)
        collect(private,d,d)
        decisions(d)
    else:
        raise ValueError("invalid mode")
