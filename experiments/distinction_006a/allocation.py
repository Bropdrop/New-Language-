"""Evaluator-only cluster allocation. No learned-library outcomes enter the draw."""
import hashlib
from itertools import product
import json
from pathlib import Path
from secrets import token_bytes
import sys

from . import learner

HERE = Path(__file__).resolve().parent


def encoded(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()


def digest(obj):
    return hashlib.sha256(encoded(obj)).hexdigest()


def save(path,obj):
    path.write_bytes(encoded(obj))


def split(t):
    return hashlib.sha256(f"VCE-006A-split-{t}".encode()).digest()[0]&1


def pools():
    paths,_ = learner.catalogue()
    lanes = [learner.column(j) for j in range(3)]
    contexts = [c for k in range(3) for c in product(range(10),repeat=k)]
    eligible = {}
    for t,body in paths.items():
        if len(body) not in (3,4):
            continue
        tables = {learner.apply(lanes[0],c[:i]+body+c[i:],lanes,255)
                  for c in contexts for i in range(len(c)+1)}
        bins = {(part,hard): sorted(u for u in tables if split(u)==part and (len(paths[u])>3)==hard)
                for part in range(2) for hard in (False,True)}
        if all(len(bins[key])>=size for key,size in [((0,False),8),((0,True),8),((1,False),4),((1,True),8)]):
            eligible[t] = bins
    return eligible


def allocate(seed,salt):
    bins = pools()
    def pick(values,label,k):
        prefix = bytes.fromhex(seed)+label.encode()+b"\0"
        return sorted(values,key=lambda t:(hashlib.sha256(prefix+str(t).encode()).digest(),t))[:k]
    motifs = pick(bins,"motif",8)
    episodes = []
    if len(motifs)==8:
        for i,m in enumerate(motifs):
            def draw(key,phase,k):
                return pick(bins[m][key],f"{i}/{phase}",k)
            h,e = draw((0,True),"train/hard",8),draw((0,False),"train/easy",8)
            targets = draw((1,True),"test/hard",8)+draw((1,False),"test/easy",4)
            controls = pick([t for t in range(256) if split(t) and t not in targets],f"{i}/control",4)
            episodes.append(dict(motif=m,source=h[:4]+e[:4]+h[4:]+e[4:],targets=targets+controls))
    return dict(seed=seed,salt=salt,eligible=len(bins),episodes=episodes,
                status="allocated" if episodes else "insufficient_eligible_motifs")


def commitment(private):
    return dict(allocation_sha256=digest(private),
                source_manifest_sha256=hashlib.sha256((HERE/"SOURCE.sha256").read_bytes()).hexdigest())


if __name__=="__main__":
    private_path,out = map(Path,sys.argv[1:])
    private = allocate(token_bytes(32).hex(),token_bytes(32).hex())
    with private_path.open("xb") as f:
        f.write(encoded(private))
    with (out/"commitment.json").open("xb") as f:
        f.write(encoded(commitment(private)))
