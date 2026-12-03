"""Population-only broker for a staged, trusted investigator. Preserve partial journals."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from .allocation import HERE, canonical, digest

ROOT = HERE.parents[1]
PROGRAM = "experiments.distinction_004a.investigator"
PUBLIC_FILES = ["experiments/distinction_003c/basis.py",
                "experiments/distinction_004a/public.py", "experiments/distinction_004a/investigator.py"]


def population(table, state):
    cells = list(map(int, state))
    total = 0
    for i in range(len(cells)):
        index = sum(cells[(i+j) % len(cells)] << j for j in range(5))
        total += table >> index & 1
    return total


def exchange(staging, plan, table, journal):
    def record(message):
        print(canonical(message).decode(), file=journal, flush=True)
    schedule = [plan["diagnostic"], plan["completion"]]
    states = sum(schedule, [])
    if len(states) > 32 or len(set(states)) != len(states) or any(
            len(s)!=14 or set(s)-set("01") for s in states):
        raise ValueError("query contract")
    with subprocess.Popen([sys.executable,"-E","-s","-B","-m",PROGRAM], cwd=staging,
                          env={"LC_ALL":"C"}, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True, bufsize=1) as child:
        def send(obj):
            print(json.dumps(obj), file=child.stdin, flush=True)
        try:
            send(schedule)
            for stage, batch in enumerate(schedule):
                msg = json.loads(child.stdout.readline())
                required = {"observe"} if stage==0 else {"observe","diagnosis"}
                if set(msg)!=required or msg["observe"]!=batch:
                    raise ValueError("off-schedule observation")
                reply = [population(table,s) for s in batch]
                record(dict(request=msg, reply=reply))
                send(reply)
            child.stdin.close()
            terminal = json.loads(child.stdout.readline())
            record(terminal)
            if set(terminal)!={"terminal","attempts"} or len(terminal["attempts"])>256:
                raise ValueError("terminal contract")
            if child.stdout.read() or child.wait():
                raise ValueError("investigator failed or exceeded submission budget")
            return digest(terminal["terminal"])
        finally:
            if child.poll() is None:
                child.kill()


def main(private, archive, output):
    allocation = json.loads(private.read_text())
    commitment = json.loads((archive/"commitment.json").read_text())
    if commitment != {"allocation_sha256":digest(allocation)}:
        raise ValueError("allocation commitment")
    plan = json.loads((archive/"plan.json").read_text())
    with TemporaryDirectory() as tmp, (output/"transcripts.jsonl").open("x") as journal:
        staging = Path(tmp)
        for name in PUBLIC_FILES:
            (staging/name).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/name, staging/name)
        terminals = [exchange(staging,plan,t,journal) for t in allocation["tables"]]
    files = {name:sha256(path.read_bytes()).hexdigest() for name,path in (
        ("plan.json",archive/"plan.json"), ("commitment.json",archive/"commitment.json"),
        ("transcripts.jsonl",output/"transcripts.jsonl"), ("PROTOCOL.md",HERE/"PROTOCOL.md"))}
    with (output/"freeze.json").open("x") as f:
        print(json.dumps(dict(files=files,terminals=terminals), indent=2),file=f)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
