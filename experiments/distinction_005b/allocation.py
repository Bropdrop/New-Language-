"""Evaluator-only unscreened allocation and commitment. The three known fixtures come first."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

from experiments.distinction_004a.allocation import canonical, digest

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent/"distinction_005a/evidence/plan.json"


def allocate(seed,salt):
    used = set()
    for exp in ("004a","004c","005a"):
        used.update(json.loads((HERE.parent/("distinction_"+exp)/"evidence/allocation.json").read_text())["tables"])
    fixed = [1<<31,0xAAAAAAAA,sum(1<<i for i in range(32) if (i&19).bit_count()%2)]
    draws,attempts = [],[]
    while len(draws)<4:
        t = int.from_bytes(sha256(seed+len(attempts).to_bytes(4,"big")).digest()[:4],"big")
        take = t not in used and t not in fixed+draws
        attempts.append([t,take])
        if take:
            draws.append(t)
    return dict(seed=seed.hex(),salt=salt.hex(),attempts=attempts,tables=fixed+draws,
                protocol_sha256=sha256((HERE/"PROTOCOL.md").read_bytes()).hexdigest())


if __name__=="__main__":
    private,public = map(Path,sys.argv[1:])
    if private.exists() or public.exists():
        raise FileExistsError("allocation already exists")
    obj = allocate(os.urandom(32),os.urandom(32))
    with private.open("x") as f:
        print(json.dumps(obj,indent=2),file=f)
    with public.open("x") as f:
        print(json.dumps({"allocation_sha256":digest(obj)},indent=2),file=f)
