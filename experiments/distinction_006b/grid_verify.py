"""Independent replay over tuples of bits. Neither broker nor fitter is imported."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import combinations, permutations, product
from pathlib import Path

from experiments.distinction_006a.independent import storage, transducer, require
from .verify import OLD, get

POINTS = tuple(tuple(int(v) for v in f"{i:04b}"[::-1]) for i in range(16))


def calc(body,xyz):
    z = xyz[0]
    for t in body:
        z = scalar(z,t,xyz)
    return z


def scalar(z,t,row):
    if t==0:
        return 1-z
    v = row[(t-1)%4]
    if t<=4:
        return min(z,v)
    if t<=8:
        return max(z,v)
    return int(z!=v)


@lru_cache(maxsize=50000)
def next_state(state,body):
    out = []
    for z,xyz in zip(state,POINTS):
        for t in body:
            z = scalar(z,t,xyz)
        out.append(z)
    return tuple(out)


def vocabulary(lib):
    words = [(t,) for t in range(13)]
    for p in lib:
        for injection in permutations((1,2,3,4),3):
            translate = [0]+[shift+x for shift in (0,4,8) for x in injection]
            words.append(tuple(translate[t] for t in p))
    return words


@lru_cache(None)
def enumerate_fit(lib,cap):
    tokens = vocabulary(lib)
    start = tuple(x[0] for x in POINTS)
    result = {start:()}
    nodes = [start]
    tests = 0
    for _ in range(cap):
        layer = {}
        for key in nodes:
            for idx,p in enumerate(tokens):
                tests += 1
                dest = next_state(key,p)
                if dest not in result and dest not in layer:
                    layer[dest] = result[key]+(idx,)
        result.update(layer)
        nodes = list(layer)
    return result,tests


def mock_library(lib,episode):
    blocked = set(map(transducer,[()]+[(i,) for i in range(10)]))
    found = []
    for i,body in enumerate(lib):
        def rank(p):
            return sha256(f"006B-grid-control/{episode}/{i}/".encode()+bytes(p)).hexdigest(),p
        for p in sorted(product(range(10),repeat=len(body)),key=rank):
            signature = transducer(p)
            if signature not in blocked:
                found.append(p)
                blocked.add(signature)
                break
    require(len(found)==len(lib),"control coverage")
    return tuple(found)


def pattern(grid,w,h,x,y):
    return tuple(grid[((y+dy)%h)*w+(x+dx)%w] for dx,dy in ((0,0),(1,0),(0,1),(1,1)))


@lru_cache(None)
def check_grids(seq,body):
    require(tuple(calc(body,xyz) for xyz in POINTS)==seq,"local predictor mismatch")
    operations = 0
    for w,h in ((1,1),(2,1),(1,2),(2,2),(2,3)):
        for grid in product((0,1),repeat=w*h):
            for y in range(h):
                for x in range(w):
                    xyz = pattern(grid,w,h,x,y)
                    code = sum(b*(2**j) for j,b in enumerate(xyz))
                    require(calc(body,xyz)==seq[code],"wrong grid update")
                    operations += 1
    return operations


def check(data):
    catalog,_ = enumerate_fit((),4)
    expect = []
    for y,p in catalog.items():
        if len(p)!=4:
            continue
        if all(any(y[i]!=y[j] for i,j in combinations(range(16),2) if i^j==2**lane) for lane in range(4)):
            expect.append(int("".join(map(str,y[::-1])),2))
    require(data["tables"]==sorted(expect),"panel coverage")
    seqs = [tuple(map(int,format(t,"016b")[::-1])) for t in sorted(expect)]
    require(data["replies"]==[list(x) for x in seqs],"wrong grid labels")
    outcomes = []
    pool = {key:set() for key in ("restart","memory","control")}
    check_grids.cache_clear()
    totals = {key:Counter() for key in pool}
    discord = Counter()
    example = None
    histories = get(OLD/"train.json")
    for ep,(history,record) in enumerate(zip(histories,data["arms"],strict=True)):
        lib = tuple(map(tuple,history["waves"][-1]["library"]))
        libs = dict(restart=(),memory=lib,control=mock_library(lib,ep))
        require(record.keys()==libs.keys(),"missing grid arm")
        outcome = {}
        fitted = {}
        for arm,defs in libs.items():
            paths,edges = enumerate_fit(defs,3)
            r = record[arm]
            require(r["library"]==[list(b) for b in defs] and r["edges"]==edges,"bad grid library/work")
            vocab = vocabulary(defs)
            stats = Counter(fits=0,excluded=0,search_edges=edges,dictionary_bits=storage(defs),
                            programs_bits=0,expanded_steps_on_probes=0)
            successful = set()
            for idx,(y,sub) in enumerate(zip(seqs,r["programs"],strict=True)):
                pair = next(([i,j] for i,j in combinations(range(16),2) if i%2==j%2 and y[i]!=y[j]),None)
                require(pair is not None and sub["witness"]==pair,"false grid diagnosis")
                path = paths.get(y)
                require(sub["program"]==(list(path) if path is not None else None),"wrong program or exclusion")
                if path is not None:
                    require(arm!="restart" and any(t>=13 for t in path),"missing effective call")
                    successful.add(idx)
                    stats["fits"] += 1
                    body = sum((vocab[t] for t in path),())
                    check_grids(y,body)
                    if example is None and arm=="memory":
                        example = dict(episode=ep,rule=data["tables"][idx],pair=pair,labels=[y[j] for j in pair],
                                       library=defs,program=path,expanded=body,
                                       bindings=[list(permutations(range(4),3))[(t-13)%24] for t in path if t>=13])
                else:
                    stats["excluded"] += 1
                    body = catalog[y]
                # Fallback is a known four-token primitive solution. A cap failure proves four is shortest.
                n = len(path) if path is not None else len(body)
                stats["programs_bits"] += 6*n+2*(n+1).bit_length()-1
                stats["expanded_steps_on_probes"] += 16*len(body)
            fitted[arm] = successful
            pool[arm].update(successful)
            totals[arm].update(stats)
            outcome[arm] = dict(stats)
        discord.update(memory_only=len(fitted["memory"]-fitted["control"]),
                       control_only=len(fitted["control"]-fitted["memory"]),
                       both=len(fitted["memory"]&fitted["control"]))
        outcomes.append(outcome)
    return dict(distinct_worlds=len(seqs),libraries=len(histories),observation_bits_shared=16*len(seqs),
                diagnosed_worlds=len(seqs),totals=totals,per_episode=outcomes,
                distinct_fits={k:len(v) for k,v in pool.items()},paired=discord,example=example,
                distinct_grid_certificates_executed=check_grids.cache_info().misses,
                native_four_bit_base_program_bits_per_rule=21)
