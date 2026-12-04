"""Draw an orbit-disjoint development split, and select memory using calibration feedback only."""
import argparse
from functools import lru_cache
from hashlib import sha256
from itertools import permutations
from pathlib import Path
from secrets import token_hex

from experiments.distinction_006b.grid_learner import LANES, apply, control, dictionary, search
from experiments.distinction_006c.wire import digest, read, require, save
from ..design import HERE, artifact, library

OUT = HERE/"calibration"/"evidence"
NAMES = ("learned",)+tuple(f"control{i}" for i in range(8))
MAPPINGS = tuple(tuple(sum(((i>>j)&1)<<k for j,k in enumerate(order)) for i in range(16))
                 for order in permutations(range(4)))


@lru_cache(None)
def orbit(t):
    alternatives = []
    for mapping in MAPPINGS:
        image = sum(((t>>j)&1)<<i for i,j in enumerate(mapping))
        alternatives.extend((image,65535-image))
    return min(alternatives)


def groups():
    grid = read(HERE.parent/"distinction_006b"/"evidence"/"grid.json")["tables"]
    def extra_order(t):
        return sha256(f"VCE-007A-deployment/{t}".encode()).digest(),t
    extra = sorted(set(range(65536))-set(grid),key=extra_order)[:64]
    used = set(map(orbit,grid+extra))
    catalog,_ = search((),5)
    result = {}
    for t,p in sorted(catalog.items()):
        if len(p)!=5 or not all(any((t>>i ^ t>>(i^(1<<j)))&1 for i in range(16)) for j in range(4)):
            continue
        key = orbit(t)
        if key not in used:
            result.setdefault(key,[]).append(t)
    return result


def allocate(seed):
    require(len(bytes.fromhex(seed))==32,"seed width")
    bins = groups()
    order = sorted(bins,key=lambda t:(sha256(bytes.fromhex(seed)+str(t).encode()).digest(),t))
    if len(order)<4:
        return dict(seed=seed,status="insufficient_groups",groups=len(order))
    k = len(order)//2
    def panel(keys):
        return sorted(t for key in keys for t in bins[key])
    return dict(seed=seed,status="allocated",groups=len(order),
                calibration=panel(order[:k]),test=panel(order[k:]))


def menu(i):
    source = library(i,"learned")
    return [source]+[tuple(control(i+8*j,source)) for j in range(8)]


def lock():
    seen = {}
    rows = []
    for i in range(8):
        row = []
        for lib in menu(i):
            if lib not in seen:
                seen[lib] = digest(artifact(lib,"joint"))
            row.append(seen[lib])
        rows.append(row)
    return dict(checkpoints=rows,distinct_trees=len(seen))


def training_result(model,t,vocab):
    node = model["policy"]["root"]
    for _ in range(8):
        q = node["ask"]
        node = node["answers"][(t>>q)&1]
    p = node["program"]
    if p is None:
        return 0,17
    prediction = apply(LANES[0],sum((vocab[instruction] for instruction in p),()))
    exact = prediction==t
    cost = 6*len(p)+2*(len(p)+1).bit_length()-1
    return int(exact and node["representation"]["witness"] is not None),1+(cost if exact else 16)


def train(calibration,commitment):
    rows = []
    for i,digests in enumerate(commitment["checkpoints"]):
        evidence = []
        for lib,expected in zip(menu(i),digests,strict=True):
            model = artifact(lib,"joint")
            require(digest(model)==expected,"mutable query policy")
            fits = 0
            bits = 2+sum(3+4*len(p) for p in lib)
            vocab = dictionary(lib)
            for t in calibration:
                repair,price = training_result(model,t,vocab)
                fits += repair
                bits += price
            evidence.append(dict(repairs=fits,archive_bits=bits))
        def choose(ids):
            return NAMES[min(ids,key=lambda j:(-evidence[j]["repairs"],evidence[j]["archive_bits"],j))]
        rows.append(dict(choice=choose(range(9)),with_word=choose([0,*range(2,9)]),
                         without_word=choose(range(1,9)),training=evidence))
    return dict(calibration_sha256=digest(calibration),source_labels=16*len(calibration),checkpoints=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("phase",choices=["freeze","draw","train"])
    mode = parser.parse_args().phase
    dest = OUT/({"freeze":"freeze","draw":"allocation","train":"selection"}[mode]+".json")
    require(not dest.exists(),"retain existing stage")
    if mode=="freeze":
        data = lock()
    elif mode=="draw":
        data = allocate(token_hex(32))
    else:
        allocated = read(OUT/"allocation.json")
        data = train(allocated["calibration"],read(OUT/"freeze.json")) if allocated["status"]=="allocated" else allocated
    save(dest,data)
