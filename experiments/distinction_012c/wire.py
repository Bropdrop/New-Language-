from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EVIDENCE = HERE/"evidence"


def encode(x):
    return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()


def digest(x):
    return sha256(x).hexdigest()


def save(folder,name,x):
    (folder/name).write_bytes(encode(x))


def read(folder,name):
    return json.loads((folder/name).read_bytes())


def require(ok,why):
    if not ok:
        raise ValueError(why)


def source():
    return read(HERE.parent/"distinction_012a/evidence","source.json")
