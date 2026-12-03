"""Private evaluator allocation. Input entropy is drawn only for the original run."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

from experiments.distinction_004a.allocation import canonical, digest, controls

HERE = Path(__file__).resolve().parent


def allocate(seed,salt):
    excluded = set()
    for earlier in ("distinction_004a","distinction_004c"):
        excluded.update(json.loads((HERE.parent/earlier/"evidence/allocation.json").read_text())["tables"])
    parity,_,fixture = controls()
    fixed = [parity,fixture,sum(1<<i for i in range(32) if (i&19).bit_count()%2),1<<31]
    draws,attempts = [],[]
    while len(draws)<8:
        i = len(attempts)
        t = int.from_bytes(sha256(seed+i.to_bytes(4,"big")).digest()[:4],"big")
        keep = t not in excluded and t not in draws+fixed
        attempts.append([t,keep])
        if keep:
            draws.append(t)
    return dict(seed=seed.hex(),salt=salt.hex(),attempts=attempts,tables=draws+fixed,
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
