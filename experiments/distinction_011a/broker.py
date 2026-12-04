"""Trusted development broker. Freeze provisional submissions before opening the second half."""
from collections import Counter
from hashlib import sha256
from itertools import permutations
from math import lcm
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from . import portfolio,world

HERE=Path(__file__).resolve().parent


def encode(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()


def write(folder,name,obj):
    (folder/name).write_bytes(encode(obj))


def read(folder,name):
    return json.loads((folder/name).read_bytes())


def seal(folder,name,files):
    (folder/name).write_text("".join(sha256((folder/n).read_bytes()).hexdigest()+"  "+n+"\n" for n in files))


def matches(folder,name):
    for line in (folder/name).read_text().splitlines():
        h,n=line.split("  ",1)
        if h!=sha256((folder/n).read_bytes()).hexdigest():
            raise ValueError("changed frozen evidence "+n)


def prior(lib):
    mask=sum(1<<x for x in portfolio.ORDER[32:])
    sizes=(6,1440,729*8,40320)
    scale=lcm(*sizes)
    mass=Counter()
    for event in range(2):
        for residue in range(3):
            t=world.table(["events",[event,residue]])
            mass[t&mask]+=scale//sizes[0]
    for _,sigs in lib[2]:
        for t in sigs:
            mass[t&mask]+=scale//sizes[1]
    for _,sigs in lib[3]:
        for t in sigs[6:14]:
            mass[t&mask]+=scale//sizes[2]
    for transform in permutations(range(8)):
        sig=sum(1<<(k+8*v) for k,v in enumerate(transform))
        mass[sig&mask]+=scale//sizes[3]
    if sum(mass.values())!=4*scale:
        raise ValueError("prior mass")
    return dict(forecast=min(mass,key=lambda v:(-mass[v],v)),denominator=4*scale,
                modal_mass=max(mass.values()),descriptions=sum(sizes),profiles=len(mass))


def collect(tmp,cap,t):
    rows=[]
    with subprocess.Popen([sys.executable,"-E","-s","-S","-B","worker.py"],cwd=tmp,env={},
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        proc.stdin.write(encode(cap))
        proc.stdin.flush()
        while True:
            msg=json.loads(proc.stdout.readline(131072))
            if set(msg)=={"submission"}:
                if len(rows)!=cap or proc.wait(timeout=20):
                    raise ValueError("incomplete session")
                return dict(rows=rows,submission=msg["submission"])
            x=msg.get("ask")
            if set(msg)!={"ask"} or type(x)!=int or len(rows)>=cap or x!=portfolio.ORDER[len(rows)]:
                proc.kill()
                raise ValueError("query scope")
            y=t>>x&1
            rows.append([x,y])
            proc.stdin.write(encode(y))
            proc.stdin.flush()


def stage(folder,seed,cap):
    if cap==64:
        matches(folder,"partial.sha256")
    lib,work=portfolio.compile_library()
    packed=encode(lib)
    if cap==32:
        write(folder,"design.json",dict(library_sha256=sha256(packed).hexdigest(),library_bytes=len(packed),
            library_work=work,prior=prior(lib)))
    sessions=[]
    with TemporaryDirectory() as tmp:
        path=Path(tmp)
        for fname in ("worker.py","portfolio.py"):
            shutil.copyfile(HERE/fname,path/fname)
        (path/"public.json").write_bytes(packed)
        for task in world.allocation(seed):
            sessions.append(collect(path,cap,world.table(task)))
    name=f"sessions{cap}.json"
    write(folder,name,sessions)
    seal(folder,"partial.sha256" if cap==32 else "full.sha256",("design.json",name))


def opening(folder,seed):
    matches(folder,"partial.sha256")
    matches(folder,"full.sha256")
    write(folder,"opening.json",[dict(task=task,table=world.table(task)) for task in world.allocation(seed)])


if __name__=="__main__":
    phase,directory,key=sys.argv[1:]
    folder=Path(directory)
    seed=Path(key).read_text().strip()
    if phase=="open":
        opening(folder,seed)
    elif phase in ("32","64"):
        stage(folder,seed,int(phase))
    else:
        raise ValueError("unknown phase")
