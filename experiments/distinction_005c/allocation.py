"""Evaluator-only allocation. Draws depend on the commitment seed and uniqueness alone."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

from experiments.distinction_004a.allocation import digest

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent/"distinction_005a/evidence/plan.json"
PRIOR = ("004a","004c","005a","005b")


def structured(raw):
    table = 0
    gate = (1,2,4,7,8,11,13,14)[raw[0]%8]
    for w in range(32):
        bits = [(w>>j)&1 for j in range(5)]
        for j in range(4):
            bits = [(gate>>(a+2*b))&1 if raw[1]>>j&1 else a^b
                    for a,b in zip(bits[1:],[(w>>k)&1 for k in range(4-j)])]
        table |= bits[0]<<w
    return table


def allocate(seed,salt):
    seen = set()
    for exp in PRIOR:
        file = HERE.parent/("distinction_"+exp)/"evidence/allocation.json"
        seen.update(json.loads(file.read_text())["tables"])
    tables,draws = [],[]
    for j in range(1024):
        raw = sha256(seed+j.to_bytes(4,"big")).digest()
        t = structured(raw) if len(tables)<4 else int.from_bytes(raw[:4],"big")
        accepted = t not in seen
        draws.append([t,accepted])
        if accepted:
            tables.append(t)
            seen.add(t)
        if len(tables)==8:
            break
    return dict(seed=seed.hex(),salt=salt.hex(),tables=tables,draws=draws,
                status="allocated" if len(tables)==8 else "exhausted",
                protocol_sha256=sha256((HERE/"PROTOCOL.md").read_bytes()).hexdigest())


if __name__=="__main__":
    private,commitment = map(Path,sys.argv[1:])
    if private.exists() or commitment.exists():
        raise FileExistsError("existing allocation")
    obj = allocate(os.urandom(32),os.urandom(32))
    for path,value in ((private,obj),(commitment,dict(allocation_sha256=digest(obj)))):
        with path.open("x") as out:
            print(json.dumps(value,indent=2),file=out)
