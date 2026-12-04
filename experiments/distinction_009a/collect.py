"""Source observation broker, memory installation and transfer proposal freeze."""
import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from . import allocation as a
from .prior import PROBES,compile_prior

HERE = Path(__file__).resolve().parent
ARMS = ("empty","learned","shuffled","matched0","matched1","matched2","matched3","mixture")


def encode(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":")).encode()+b"\n"


def write(folder,name,obj):
    (folder/name).write_bytes(encode(obj))


@contextmanager
def investigator(mode):
    with TemporaryDirectory() as tmp:
        script = Path(tmp)/"investigator.py"
        shutil.copyfile(HERE/"investigator.py",script)
        with subprocess.Popen([sys.executable,"-I","-B",str(script)],cwd=tmp,env={},
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE) as child:
            def send(obj):
                child.stdin.write(encode(obj))
                child.stdin.flush()
            def receive():
                line = child.stdout.readline(8193)
                if not line or len(line)>8192:
                    raise ValueError("investigator reply missing or oversized")
                return json.loads(line)
            try:
                send(mode)
                yield send,receive
                child.stdin.close()
                if child.wait(timeout=10)!=0 or child.stdout.read(1):
                    raise ValueError("investigator exit")
            finally:
                if child.poll() is None:
                    child.kill()


def source_run(machine):
    observed = {}
    with investigator("source") as (send,receive):
        while True:
            record = receive()
            if set(record)=={"submit"}:
                return {"observed":list(observed.items()),"submission":record["submit"]}
            word = record.get("observe")
            if (set(record)!={"observe"} or not isinstance(word,str) or set(word)-set("01")
                    or len(word)>6 or word in observed or len(observed)>=127):
                raise ValueError("source query out of contract")
            value = a.label(machine,word)
            observed[word] = value
            send(value)


def source_phase(seed,folder):
    trials = [source_run(machine) for machine in a.source_tasks(seed)]
    learned = [row["submission"].get("table") if row["submission"]["status"]=="constructed" else None
               for row in trials[:12]]
    memories = []
    for i,table in enumerate(learned):
        s = len(table or ())
        group = [j for j,t in enumerate(learned) if len(t or ())==s]
        donor = group[(group.index(i)+1)%len(group)]
        mem = dict(empty=None,learned=table,shuffled=learned[donor])
        for k in range(4):
            mem[f"matched{k}"] = a.Draw(seed,f"matched/{i}/{k}").pick(a.graphs(s)) if s else None
        memories.append(dict(donor=donor,arms=mem))
    write(folder,"source.json",trials)
    write(folder,"memory.json",memories)


def target_phase(seed,folder):
    memories = json.loads((folder/"memory.json").read_bytes())
    sources = a.source_tasks(seed)
    policy,work = compile_prior()
    blocks = []
    # The staged solver is stateless across messages; every reply is a pure fit to that one packet.
    with investigator("target") as (send,receive):
        for i,memory in enumerate(memories):
            trials = []
            for _,machine in a.target_tasks(seed,i,sources[i]):
                observed = [[word,a.label(machine,word)] for word in PROBES]
                arms = {}
                for arm,table in memory["arms"].items():
                    send({"observed":observed,"memory":table})
                    arms[arm] = receive()
                y = tuple(v for _,v in observed)
                witness = arms["empty"]["witness"]
                arms["mixture"] = dict(wire=policy.get(y),witness=witness,status="posterior" if y in policy else "abstain",
                                       work={"policy_lookups":1})
                trials.append(dict(observed=observed,arms=arms))
            blocks.append(trials)
    write(folder,"target.json",dict(blocks=blocks,prior=work))


def freeze(folder,names,filename):
    (folder/filename).write_text("".join(sha256((folder/name).read_bytes()).hexdigest()+"  "+name+"\n" for name in names))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase",choices=("source","target"))
    parser.add_argument("seed_file",type=Path)
    parser.add_argument("folder",type=Path)
    args = parser.parse_args()
    seed = args.seed_file.read_text().strip()
    source_phase(seed,args.folder) if args.phase=="source" else target_phase(seed,args.folder)


if __name__=="__main__":
    main()
