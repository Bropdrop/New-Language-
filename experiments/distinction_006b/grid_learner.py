"""The four-lane adapter. Input contains only source definitions and focal-cell replies."""
import hashlib
from itertools import permutations, product
import json
import sys

LANES = tuple(sum((i>>j&1)<<i for i in range(16)) for j in range(4))
BINDINGS = tuple(permutations(range(4),3))


def apply(z,body):
    for op in body:
        if op==0:
            z ^= 65535
        else:
            lane = LANES[(op-1)%4]
            z = (z&lane,z|lane,z^lane)[(op-1)//4]
    return z


def dictionary(lib):
    tokens = [(i,) for i in range(13)]
    for body in lib:
        for order in BINDINGS:
            tokens.append(tuple(0 if t==0 else 1+4*((t-1)//3)+order[(t-1)%3] for t in body))
    return tokens


def search(lib,depth):
    tokens = dictionary(lib)
    front = [LANES[0]]
    paths = {front[0]:()}
    edges = 0
    for _ in range(depth):
        following = []
        for z in front:
            for op,body in enumerate(tokens):
                nxt = apply(z,body)
                edges += 1
                if nxt not in paths:
                    paths[nxt] = paths[z]+(op,)
                    following.append(nxt)
        front = following
    return paths,edges


def signature(body):
    # Independent incoming z is the fourth lane in the signature space.
    translated = [0 if not t else 1+4*((t-1)//3)+(t-1)%3 for t in body]
    return apply(LANES[3],translated)


def control(i,lib):
    old = {signature((t,)) for t in range(10)}|{signature(())}
    chosen = []
    for slot,body in enumerate(lib):
        prefix = f"006B-grid-control/{i}/{slot}/".encode()
        options = (p for p in product(range(10),repeat=len(body)) if signature(p) not in old)
        picked = min(options,key=lambda p:(hashlib.sha256(prefix+bytes(p)).digest(),p))
        chosen.append(picked)
        old.add(signature(picked))
    return chosen


def fit(lib,replies):
    paths,edges = search(lib,3)
    reports = []
    for seq in replies:
        if len(seq)!=16 or any(type(x) is not int or x not in (0,1) for x in seq):
            raise ValueError("invalid grid observations")
        y = sum(b<<j for j,b in enumerate(seq))
        witness = next(([j,k] for j in range(16) for k in range(j+2,16,2) if seq[j]!=seq[k]),None)
        reports.append(dict(witness=witness,program=paths.get(y)))
    return dict(edges=edges,library=lib,programs=reports)


if __name__=="__main__":
    request = json.load(sys.stdin)
    print(json.dumps(fit(request["library"],request["replies"]),separators=(",",":")))
