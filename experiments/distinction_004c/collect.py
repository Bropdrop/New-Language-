"""Operator-only population broker. Stage a separate one-world learner and keep its journal."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from experiments.distinction_004a.collect import population
from .allocation import HERE, canonical, digest

ROOT = HERE.parents[1]
PUBLIC_FILES = ["experiments/distinction_003c/basis.py","experiments/distinction_003d/learner.py",
                "experiments/distinction_004a/public.py","experiments/distinction_004c/learner.py"]


def collect_one(cwd,table,states,journal):
    with subprocess.Popen([sys.executable,"-E","-s","-B","-m","experiments.distinction_004c.learner"],
                          cwd=cwd,env={"LC_ALL":"C"},stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          text=True,bufsize=1) as child:
        try:
            batches = [states[:12],states[12:]]
            print(json.dumps(batches),file=child.stdin,flush=True)
            for i,batch in enumerate(batches):
                request = json.loads(child.stdout.readline())
                if set(request)!=({"observe","witness"} if i else {"observe"}) or request["observe"]!=batch:
                    raise ValueError("off-schedule request")
                labels = [population(table,s) for s in batch]
                print(canonical(dict(request=request,labels=labels)).decode(),file=journal,flush=True)
                print(json.dumps(labels),file=child.stdin,flush=True)
            child.stdin.close()
            terminal = json.loads(child.stdout.readline())
            print(canonical({"submission":terminal}).decode(),file=journal,flush=True)
            if child.stdout.read() or child.wait():
                raise ValueError("investigator transport failure")
            return digest(terminal)
        finally:
            if child.poll() is None:
                child.kill()


def collect(private,archive,out):
    obj = json.loads(private.read_text())
    if json.loads((archive/"commitment.json").read_text())!={"allocation_sha256":digest(obj)}:
        raise ValueError("allocation commitment")
    states = json.loads((archive/"plan.json").read_text())["states"]
    if len(states)>29 or len(states)!=len(set(states)):
        raise ValueError("query cap or duplicate")
    with TemporaryDirectory() as tmp,(out/"transcripts.jsonl").open("x") as journal:
        for path in PUBLIC_FILES:
            target = Path(tmp)/path
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/path,target)
        hashes = [collect_one(tmp,t,states,journal) for t in obj["tables"]]
    files = {p.name:sha256(p.read_bytes()).hexdigest() for p in (archive/"commitment.json",archive/"plan.json",
             out/"transcripts.jsonl",HERE/"PROTOCOL.md",HERE/"SOURCE.sha256")}
    with (out/"freeze.json").open("x") as f:
        print(json.dumps(dict(files=files,submissions=hashes),indent=2),file=f)


if __name__=="__main__":
    collect(*map(Path,sys.argv[1:]))
