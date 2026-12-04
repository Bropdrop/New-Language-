"""Run staged investigator packets over stdin/stdout. Hidden allocated tasks stay in the broker."""
import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from . import worlds
from .prior import choose

HERE = Path(__file__).resolve().parent


def encode(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()


def store(folder,name,value):
    (folder/name).write_bytes(encode(value))


@contextmanager
def worker(mode):
    with TemporaryDirectory() as directory:
        script = Path(directory)/"investigator.py"
        shutil.copyfile(HERE/"investigator.py",script)
        p = subprocess.Popen([sys.executable,"-I","-B",str(script),mode],cwd=directory,env={},
                             stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        def put(data):
            p.stdin.write(encode(data))
            p.stdin.flush()
        def get():
            line = p.stdout.readline(16385)
            if len(line)>16384 or not line:
                raise ValueError("missing or oversized investigator reply")
            return json.loads(line)
        try:
            yield put,get
            p.stdin.close()
            if p.wait(timeout=15)!=0 or p.stdout.read(1):
                raise ValueError("unexpected worker exit")
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
            p.stdout.close()


def source_phase(folder):
    sources = []
    for task in [*worlds.matchings(),"empty","even","nested"]:
        observed = {}
        with worker("source") as (put,get):
            while True:
                msg = get()
                if set(msg)=={"submission"}:
                    sub = msg["submission"]
                    break
                word = msg.get("observe")
                if (set(msg)!={"observe"} or not isinstance(word,str) or set(word)-set("0123") or
                        len(word) not in (0,1,2,3,4,8) or len(observed)>=353 or word in observed):
                    raise ValueError("illegal membership query")
                observed[word] = worlds.target_word(task,word)
                put(observed[word])
        sources.append(dict(observed=list(observed.items()),submission=sub))
    store(folder,"sources.json",sources)
    memories = [s["submission"].get("clauses") if s["submission"].get("witness") else None for s in sources[:12]]
    store(folder,"memory.json",memories)
    freeze(folder,"source",["sources.json","memory.json"])


def controls(memory,block):
    shape = memory[block]
    bank = {"empty":None,"learned":shape,"reassigned":memory[(block+1)%12]}
    for k,m in enumerate(worlds.matchings()):
        bank[f"matched{k:02}"] = ["",*(str(a)+"R"+str(b) for a,b in m)] if shape is not None else None
    return bank


def target_phase(folder,seed):
    memory = json.loads((folder/"memory.json").read_bytes())
    results = []
    with worker("graph") as (put,get):
        for block,_,_,graph,matching,name in worlds.allocate(seed):
            truth = worlds.render(graph,matching,name)
            labels = [[i,j,(truth[i]>>j)&1] for i,j in worlds.probes(graph)]
            arms = {}
            for arm,body in controls(memory,block).items():
                put(dict(graph=graph,observations=labels,memory=body))
                arms[arm] = get()
            arms["prior"] = choose(graph,labels)
            results.append(dict(graph=graph,observations=labels,arms=arms))
    store(folder,"graphs.json",results)
    freeze(folder,"target",["graphs.json"])


def freeze(folder,name,files):
    (folder/(name+".sha256")).write_text("".join(sha256((folder/f).read_bytes()).hexdigest()+"  "+f+"\n" for f in files))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("phase",choices=["source","target"])
    parser.add_argument("folder",type=Path)
    parser.add_argument("--seed",type=Path)
    args=parser.parse_args()
    if args.phase=="source":
        source_phase(args.folder)
    else:
        target_phase(args.folder,args.seed.read_text().strip())

