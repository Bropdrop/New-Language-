"""Population-only broker. The staged child receives no evaluator files or repository imports."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from experiments.distinction_004a.collect import population
from .allocation import HERE, canonical, digest


def run_one(staging,table,batches,journal):
    with subprocess.Popen([sys.executable,"-I","-B","investigator.py"],cwd=staging,env={"LC_ALL":"C"},
                          text=True,bufsize=1,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as child:
        try:
            print(json.dumps(batches),file=child.stdin,flush=True)
            for i,batch in enumerate(batches):
                req = json.loads(child.stdout.readline())
                states = [s for s,_ in batch]
                if set(req)!=({"observe","witness"} if i else {"observe"}) or req["observe"]!=states:
                    raise ValueError("off-schedule observation request")
                ys = [population(table,s) for s in states]
                print(canonical(dict(request=req,labels=ys)).decode(),file=journal,flush=True)
                print(json.dumps(ys),file=child.stdin,flush=True)
            child.stdin.close()
            obj = json.loads(child.stdout.readline())
            print(canonical(obj).decode(),file=journal,flush=True)
            if child.stdout.read() or child.wait():
                raise RuntimeError("investigator transport failure")
            return digest(obj["submission"])
        finally:
            if child.poll() is None:
                child.kill()


def collect(private,archive,out):
    obj = json.loads(private.read_text())
    if json.loads((archive/"commitment.json").read_text())!={"allocation_sha256":digest(obj)}:
        raise ValueError("allocation commitment")
    plan = json.loads((archive/"plan.json").read_text())
    with TemporaryDirectory() as tmp,(out/"transcripts.jsonl").open("x") as journal:
        staging = Path(tmp)
        shutil.copyfile(HERE/"investigator.py",staging/"investigator.py")
        files = {p.name:sha256(p.read_bytes()).hexdigest() for p in staging.iterdir()}
        hashes = [run_one(staging,t,plan["batches"],journal) for t in obj["tables"]]
    paths = (archive/"plan.json",archive/"commitment.json",out/"transcripts.jsonl",HERE/"PROTOCOL.md",HERE/"SOURCE.sha256")
    with (out/"freeze.json").open("x") as f:
        print(json.dumps(dict(files={p.name:sha256(p.read_bytes()).hexdigest() for p in paths},
                              staged_files=files,submissions=hashes),indent=2),file=f)


if __name__=="__main__":
    collect(*map(Path,sys.argv[1:]))
