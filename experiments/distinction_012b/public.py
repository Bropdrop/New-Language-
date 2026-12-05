"""Read only the pre-existing source experience. Request constructors are evaluator-owned."""
from hashlib import sha256
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def data(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()


def hashbytes(b):
    return sha256(b).hexdigest()


def check(ok,why):
    if not ok:
        raise ValueError(why)


def source():
    return json.loads((HERE.parent/"distinction_012a/evidence/source.json").read_bytes())


def goals(rows,split,device):
    sizes = {"val":(8,2),"reserved":(24,4)}
    counts = sizes[split]
    requests = []
    for kind,cap in zip(("word","raw"),counts):
        for slot in range(cap):
            values = [int.from_bytes(sha256(f"012B-v1/{split}/{device}/{kind}/{slot}/{j}".encode()).digest(),
                                     "big") for j in range(6)]
            if kind=="word":
                g = list(range(6))
                for v in values:
                    g = [rows[v%4][i] for i in g]
            else:
                g = [v%6 for v in values]
            requests.append(g)
    return requests
