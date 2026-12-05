"""Public model construction. A call receives source triples, never a hidden bridge."""
from collections import Counter
from itertools import combinations, product
from ..distinction_011b import machine

REQUESTS = ("bridge", "dispatch", "zero", "order")
PERMISSIONS = ("open", "masked")
CONDITIONS = ("cold", "anchor0", "anchor1")


def fixtures(work):
    streams = set()
    for runs in range(1, 5):
        for symbols in combinations(range(4), runs):
            for choices in product((1, 2), repeat=runs):
                stream = []
                repeats = 1
                for symbol, factor in zip(symbols, choices):
                    repeats *= factor
                    stream.extend([symbol]*repeats)
                work["fixture_construction"] += 1 + len(stream)
                if len(stream) <= 15:
                    streams.add(tuple(stream))
    return [()] + sorted(streams, key=lambda s:(len(s),s))


def bits(bridge, stream):
    return sum(((bridge >> j) & 1) << k for k,j in enumerate(stream))


def compile_model(rows):
    work = Counter()
    masks = {m for _,m,_ in rows}
    survivors = []
    for b,body in enumerate(machine.bodies()):
        values = {m:machine.fold(body,4,m) for m in masks}
        work["source_fold_steps"] += 4*len(masks)
        for rel,k in product(range(3),range(8)):
            outputs = {m:int(machine.accepts((rel,k),v)) for m,v in values.items()}
            checks = [outputs[m]==label for _,m,label in rows]
            work["source_tests"] += len(masks)+len(rows)+1
            if all(checks):
                survivors.append([24*b+8*rel+k,body,[rel,k]])
    if not survivors:
        raise ValueError("inconsistent source")
    worlds = [[i,g] for i,_,_ in survivors for g in range(16)]
    bodies = {i:tuple(body) for i,body,_ in survivors}
    cache = {}
    def read(i,width,x):
        key = bodies[i],width,x
        work["scalar_lookups"] += 1
        if key not in cache:
            cache[key] = machine.fold(key[0],width,x)
            work["scalar_steps"] += width
        return cache[key]
    probes = []
    for stream in fixtures(work):
        responses = []
        for i,g in worlds:
            work["probe_symbols"] += len(stream)
            responses.append(read(i,len(stream),bits(g,stream)) if stream else read(i,1,0))
        probes.append(dict(stream=list(stream),price=3+len(stream) if stream else 6,answers=responses))
    tables = {key:[] for key in REQUESTS}
    for i,g in worlds:
        packed = bytearray(512)
        for x in range(4096):
            stream = [(x >> (2*k)) & 3 for k in range(6)]
            if read(i,6,bits(g,stream))<=3:
                packed[x//8] |= 1 << (x%8)
        a,b = bits(g,range(4)),bits(g,reversed(range(4)))
        tables["order"].append(int(read(i,4,a)==read(i,4,b)))
        tables["zero"].append(packed[0]&1)
        tables["bridge"].append(g)
        tables["dispatch"].append(int.from_bytes(packed,"little"))
        work["target_construction"] += 4096*8+8+4
    classes = {}
    for key,answers in tables.items():
        distinct = sorted(set(answers))
        index = {v:j for j,v in enumerate(distinct)}
        classes[key] = dict(values=[format(v,"x") for v in distinct],labels=[index[v] for v in answers])
    return dict(source=rows,survivors=survivors,worlds=worlds,probes=probes,targets=classes,work=dict(work))
