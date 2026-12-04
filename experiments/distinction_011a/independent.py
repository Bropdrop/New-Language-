"""Reconstruct the development allocation, labels and source-free forecast without broker imports."""
from collections import Counter
from hashlib import sha256
from itertools import combinations, permutations, count
from math import lcm


def sampler(key, label):
    for i in count():
        yield int(sha256(bytes.fromhex(key)+b"/"+label.encode()+b"/"+i.to_bytes(4,"big")).hexdigest(),16)


def draw(stream, n):
    for v in stream:
        if v < 2**256 - 2**256 % n:
            return v % n


def perm(stream,n):
    result = list(range(n))
    for i in reversed(range(1,n)):
        j = draw(stream,i+1)
        result[i],result[j] = result[j],result[i]
    return result


def reconstruct(seed):
    tasks = []
    for group in range(4):
        for k in range(4):
            s = sampler(seed,"source/"+str(4*group+k))
            if group == 0:
                spec = ["events",[draw(s,2),draw(s,3)]]
            elif group == 1:
                spec = ["links",[perm(s,6),draw(s,2)]]
            elif group == 2:
                spec = ["jobs",[[draw(s,3)+1 for _ in range(6)], draw(s,4)+3, draw(s,2)]]
            else:
                spec = ["codes",perm(s,8)]
            tasks.append(spec)
    shuffled = [tasks[i] for i in perm(sampler(seed,"order"),16)]
    return shuffled + [[name,[]] for name in ("constant","parity","component size","equal halves")]


def target(task, x):
    kind, spec = task
    selected = [i for i in range(6) if (1<<i)&x]
    if kind == "events":
        length = 0
        for i in range(6):
            length = (length+1)%3 if int(i in selected)==spec[0] else 0
        return int(length == spec[1])
    if kind in ("links","component size"):
        wiring = spec[0] if kind=="links" else range(6)
        edges = list(combinations(range(4),2))
        adjacency = [set() for _ in range(4)]
        for i in selected:
            u,v = edges[wiring[i]]
            adjacency[u].add(v)
            adjacency[v].add(u)
        reached = {0}
        todo = [0]
        while todo:
            add = adjacency[todo.pop()]-reached
            reached.update(add)
            todo.extend(add)
        return (int(3 in reached)^spec[1]) if kind=="links" else int(len(reached)==2)
    if kind == "jobs":
        weights,capacity,invert = spec
        left = {0}
        total = 0
        for i in selected:
            total += weights[i]
            left |= {a+weights[i] for a in left}
        return int(any(total-capacity<=a<=capacity for a in left)) ^ invert
    if kind == "codes":
        return int(spec.index(x>>3) == (x&7))
    if kind == "equal halves":
        return int((x^(x>>3))&7 == 0)
    if kind == "constant":
        return 1
    if kind == "parity":
        return len(selected)%2
    raise ValueError("unknown development task")


def prior(lib, hidden):
    # Uniform mixture of four strata; mode of the whole withheld vector.
    banks = [
        (sum(target(["events",[a,b]],x)<<x for x in hidden) for a in (0,1) for b in range(3)),
        (t for _,tabs in lib[2] for t in tabs),
        (tabs[2*c+v] for _,tabs in lib[3] for c in range(3,7) for v in (0,1)),
        (sum(2**(8*k+p[k]) for k in range(8)) for p in permutations(range(8)))
    ]
    sizes = (6,1440,5832,40320)
    common = lcm(*sizes)
    mask = sum(1<<x for x in hidden)
    weights = Counter()
    for bank,size in zip(banks,sizes):
        freq = Counter(t&mask for t in bank)
        assert sum(freq.values()) == size
        for t,n in freq.items():
            weights[t] += n*(common//size)
    mass = max(weights.values())
    return dict(forecast=min(k for k,v in weights.items() if v==mass),
                denominator=4*common, modal_mass=mass, descriptions=sum(sizes), profiles=len(weights))
