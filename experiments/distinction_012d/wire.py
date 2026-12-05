from pathlib import Path
from hashlib import sha256
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EVID = HERE/"evidence"
SEED = "012D-v1/6d34638af4c3e12c10988359514335a5f9681f2b"


def enc(x):
    return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()


def digest(b):
    return sha256(b).hexdigest()


def save(p,n,x):
    (p/n).write_bytes(enc(x))


def read(p,n):
    return json.loads((p/n).read_bytes())


def need(ok,msg):
    if not ok:
        raise ValueError(msg)
