"""Broker deterministic observations. Only replies and frozen dictionaries cross stdin."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from .allocation import HERE, commitment, save


def bit(t,a,b,c):
    return (t>>(a+2*b+4*c))&1


def word(t,s,letters):
    for b,c in letters:
        s = bit(t,s,b,c)
    return s


def tree(t,node):
    if isinstance(node,int):
        return node
    left,right,c = node
    return bit(t,tree(t,left),tree(t,right),c)


def observe(t,domain):
    replies = []
    for i in range(8):
        a,b,c = i&1,(i>>1)&1,i>>2
        replies.append(word(t,a,[(b,c)]) if domain=="word" else tree(t,(a,b,c)))
    return replies


def investigator(request):
    with tempfile.TemporaryDirectory() as sandbox:
        shutil.copyfile(HERE/"learner.py",Path(sandbox)/"learner.py")
        output = subprocess.run([sys.executable,"-I","-B","learner.py"],cwd=sandbox,
                                input=json.dumps(request),text=True,capture_output=True,check=True)
    return json.loads(output.stdout)


def freeze(folder,files):
    return {f:hashlib.sha256((folder/f).read_bytes()).hexdigest() for f in files}


def collect(phase,private,folder):
    if json.loads((folder/"commitment.json").read_bytes())!=commitment(private):
        raise ValueError("allocation commitment mismatch")
    if phase=="train":
        episodes = []
        for ep in private["episodes"]:
            replies = [observe(t,"word") for t in ep["source"]]
            waves = [investigator(dict(phase="train",replies=replies[:n])) for n in (8,16)]
            episodes.append(dict(replies=replies,waves=waves))
        save(folder/"train.json",episodes)
        save(folder/"source_freeze.json",freeze(folder,["commitment.json","train.json"]))
    elif phase=="transfer":
        if json.loads((folder/"source_freeze.json").read_bytes())!=freeze(folder,["commitment.json","train.json"]):
            raise ValueError("source freeze mismatch")
        training = json.loads((folder/"train.json").read_bytes())
        episodes = []
        for ep,history in zip(private["episodes"],training,strict=True):
            replies = [observe(t,"tree") for t in ep["targets"]]
            libraries = [w["library"] for w in history["waves"]]
            submissions = investigator(dict(phase="transfer",libraries=libraries,replies=replies))
            episodes.append(dict(replies=replies,arms=submissions))
        save(folder/"transfer.json",episodes)
        save(folder/"submission_freeze.json",freeze(folder,["source_freeze.json","transfer.json"]))
    else:
        raise ValueError("unknown phase")


if __name__=="__main__":
    collect(sys.argv[1],json.loads(Path(sys.argv[2]).read_bytes()),Path(sys.argv[3]))
