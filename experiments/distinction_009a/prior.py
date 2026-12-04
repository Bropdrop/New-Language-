"""Source-free comparison with complete knowledge of the development distribution."""
from collections import Counter,defaultdict
from itertools import permutations,product
from . import allocation as a

PROBES = tuple("".join(w) for n in range(3) for w in product("012",repeat=n))+("012","120","201")


def canonical(machine):
    table,mask = machine
    groups = [int(mask>>q&1) for q in range(len(table))]
    while True:
        signatures = [(groups[q],*(groups[t] for t in row)) for q,row in enumerate(table)]
        order = list(dict.fromkeys(signatures))
        refined = [order.index(key) for key in signatures]
        if len(set(refined))==len(set(groups)):
            groups = refined
            break
        groups = refined
    seen = [groups[0]]
    rows = []
    accept = 0
    for i,g in enumerate(seen):
        rep = groups.index(g)
        accept |= ((mask>>rep)&1)<<i
        row = []
        for t in table[rep]:
            h = groups[t]
            if h not in seen:
                seen.append(h)
            row.append(seen.index(h))
        rows.append(row)
    size = len(rows)
    width = (size-1).bit_length()
    body = "".join(format(t,f"0{width}b") for row in rows for t in row) if width else ""
    return "10"+format(size-1,"02b")+body+format(accept,f"0{size}b")


def compile_prior(cap=100000):
    buckets = defaultdict(Counter)
    descriptions = 0
    def add(machine,mass):
        nonlocal descriptions
        if descriptions==cap:
            raise RuntimeError("prior compilation budget exhausted")
        descriptions += 1
        sig = tuple(a.label(machine,w) for w in PROBES)
        buckets[sig][canonical(machine)] += mass
    pool = a.graphs(3)
    structured = len(pool)*24*3
    for graph,s in product(pool,("00","01","10","11")):
        for images in permutations(("0","1",s)):
            table = a.mapped(graph,images)
            for mask in (3,5,6):
                add((table,mask),42)
    for mask in range(1,8):
        add(a.parity(mask),structured)
    policy = {key:min(votes,key=lambda w:(-votes[w],len(w),w)) for key,votes in buckets.items()}
    return policy,dict(descriptions=descriptions,graphs=len(pool),buckets=len(policy),
                       distinct_functions=sum(len(v) for v in buckets.values()),
                       local_steps=descriptions*sum(map(len,PROBES)))
