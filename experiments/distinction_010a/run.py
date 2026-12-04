"""Trusted staged broker. Freeze the full contingent query trees before opening any target answers."""
import argparse
from contextlib import ExitStack
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from . import allocation as a, contract as c, distribution as dist, policy, wire

HERE=Path(__file__).resolve().parent


def encode(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()


def write(folder,name,obj):
    (folder/name).write_bytes(encode(obj))


def read(folder,name):
    return json.loads((folder/name).read_bytes())


def freeze(folder,name,files):
    (folder/name).write_text("".join(sha256((folder/f).read_bytes()).hexdigest()+"  "+f+"\n" for f in files))


def sources(folder,seed):
    rows=[]
    with TemporaryDirectory() as tmp:
        script=Path(tmp)/"source.py"
        shutil.copyfile(HERE/"source.py",script)
        for responses in a.source_worlds(seed):
            labels=[(v>>j)&1 for v in responses for j in range(3)]
            proc=subprocess.run([sys.executable,"-I","-B",str(script)],cwd=tmp,env={},input=encode(labels),
                                capture_output=True,check=True,timeout=30)
            rows.append(dict(labels=labels,submission=json.loads(proc.stdout)))
    write(folder,"sources.json",rows)
    mem=[]
    for i,r in enumerate(rows[:12]):
        mem.append(dict(encoder=r["submission"]["encoder"],raw=r["labels"],
                        permutations=[a.Draw(seed,f"control/{i}/{j}").shuffle(8) for j in range(4)]))
    write(folder,"memory.json",mem)
    freeze(folder,"source.sha256",("sources.json","memory.json"))


def schedules(folder,seed):
    with TemporaryDirectory() as tmp, ExitStack() as stack:
        for name in ("target","contract","distribution","wire","policy"):
            shutil.copyfile(HERE/(name+".py"),Path(tmp)/(name+".py"))
        workers={arm:stack.enter_context(subprocess.Popen(
            [sys.executable,"-E","-s","-S","-B","target.py",arm],cwd=tmp,env={},
            stdin=subprocess.PIPE,stdout=subprocess.PIPE)) for arm in c.ARMS}
        try:
            make_schedules(folder,seed,workers)
        finally:
            for worker in workers.values():
                if not worker.stdin.closed:
                    worker.stdin.close()
        if any(worker.wait(timeout=15)!=0 for worker in workers.values()):
            raise ValueError("target worker failed")


def make_schedules(folder,seed,workers):
    mem=read(folder,"memory.json")
    columns,build=dist.catalogue()
    all_rows=[]
    overlap_mask=sum(((j^i).bit_count()<=1)<<(j*(j-1)//2+i) for j in range(8) for i in range(j))
    for i,m in enumerate(mem):
        for kind,_,boards in a.boards(seed,i):
            common=Counter()
            overlap=dist.point(kind,boards,overlap_mask,common)
            shared=Counter()
            hist=dist.prior_histogram(kind,boards,columns,shared)
            shared.update(common)
            arms={}
            for arm in c.ARMS:
                memory=None
                if arm in c.RAW:
                    memory={"raw":m["raw"]}
                elif arm not in c.LABEL_FREE:
                    memory={"encoder":m["encoder"]}
                    if arm.startswith("matched"):
                        memory["remap"]=m["permutations"][int(arm[-1])]
                packet=[memory,kind,boards,list(hist.items()) if arm in c.BAYES else [],
                        shared if arm in c.BAYES else {},overlap if arm in (*c.BAYES,"overlap_direct") else None]
                proc=workers[arm]
                proc.stdin.write(encode(packet))
                proc.stdin.flush()
                plan=json.loads(proc.stdout.readline(65536))
                if arm=="overlap_direct":
                    plan["work"].update(common)
                arms[arm]=plan
            all_rows.append(dict(block=i,kind=kind,boards=boards,arms=arms))
    write(folder,"schedules.json",dict(prior_build=build,batches=all_rows))
    freeze(folder,"target.sha256",("schedules.json",))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("phase",choices=("sources","schedules"))
    cli.add_argument("folder",type=Path)
    cli.add_argument("seed",type=Path)
    args=cli.parse_args()
    (sources if args.phase=="sources" else schedules)(args.folder,args.seed.read_text().strip())
