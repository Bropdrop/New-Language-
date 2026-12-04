"""Stage one observation-only decision process per world."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from experiments.distinction_004a.collect import population
from .allocation import HERE, PLAN, digest
from experiments.distinction_004a.allocation import canonical

PUBLIC = ("experiments/distinction_005a/investigator.py","experiments/distinction_005b/learner.py",
          "experiments/distinction_005c/investigator.py")


def session(staging,batches,replies,out):
    def log(obj):
        print(canonical(obj).decode(),file=out,flush=True)
    with subprocess.Popen([sys.executable,"-E","-s","-B","-m","experiments.distinction_005c.investigator"],
                          cwd=staging,env={"LC_ALL":"C"},stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          text=True,bufsize=1) as child:
        try:
            print(json.dumps(batches),file=child.stdin,flush=True)
            for i,(batch,ys) in enumerate(zip(batches,replies,strict=True)):
                req = json.loads(child.stdout.readline())
                if set(req)!=({"observe","witness"} if i else {"observe"}) or req["observe"]!=[s for s,_ in batch]:
                    raise ValueError("off-schedule request")
                log(dict(request=req,labels=ys))
                print(json.dumps(ys),file=child.stdin,flush=True)
            child.stdin.close()
            terminal = json.loads(child.stdout.readline())
            log(terminal)
            if child.stdout.read() or child.wait():
                raise RuntimeError("investigator failed")
            return digest(terminal)
        finally:
            if child.poll() is None:
                child.kill()


def collect(private,archive,out):
    obj = json.loads(private.read_text())
    if json.loads((archive/"commitment.json").read_text())!={"allocation_sha256":digest(obj)}:
        raise ValueError("allocation commitment")
    batches = json.loads(PLAN.read_text())["batches"]
    if obj["status"]!="allocated":
        raise RuntimeError("allocation exhausted; retain commitment and draw log")
    hashes = []
    with (out/"transcripts.jsonl").open("x") as journal:
        for table in obj["tables"]:
            replies = [[population(table,s) for s,_ in batch] for batch in batches]
            with TemporaryDirectory() as tmp:
                for name in PUBLIC:
                    target = Path(tmp)/name
                    target.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(HERE.parents[1]/name,target)
                hashes.append(session(tmp,batches,replies,journal))
    files = [PLAN,HERE/"PROTOCOL.md",HERE/"SOURCE.sha256",archive/"commitment.json",out/"transcripts.jsonl"]
    with (out/"freeze.json").open("x") as f:
        print(json.dumps(dict(files={p.name:sha256(p.read_bytes()).hexdigest() for p in files},
                              staged=list(PUBLIC),terminals=hashes),indent=2),file=f)


if __name__=="__main__":
    collect(*map(Path,sys.argv[1:]))
