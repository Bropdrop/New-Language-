"""Development population and the explicitly privileged comparative catalogue."""
from collections import Counter
from hashlib import sha256
from itertools import product

NONLINEAR = [h for h in range(16) if h.bit_count() % 2]
STRATA = ("base", "measurement", "operation", "both")


def population():
    def parity(x):
        return x.bit_count() & 1
    def table(fn):
        return sum(fn(x) << x for x in range(16))
    base = [table(lambda x: o ^ parity(x & m)) for m, o in product(range(1,4), range(2))]
    def old(x, l):
        return (l & 1) ^ parity(x & (l >> 1))
    sensor = [table(lambda x: old(x,l) ^ parity((x >> 2) & m))
              for l,m in product(range(8),range(1,4))]
    call = [table(lambda x: (h >> (x % 4)) & 1) for h in NONLINEAR]
    both = [table(lambda x: old(x,l) ^ ((h >> (parity(x & u) + 2*parity((x >> 2) & m))) & 1))
            for u,m,h,l in product(range(1,4),range(1,4),NONLINEAR,range(8))]
    return [base,sensor,call,both]


def prior(pools):
    mass = Counter()
    for group in pools:
        for table in group:
            mass[table] += 576 // len(group)
    return mass


def digest(seed, tag):
    return int.from_bytes(sha256(bytes.fromhex(seed) + b"/" + tag.encode()).digest(), "big")


def draw(seed, tag, n):
    j = 0
    while True:
        v = digest(seed,f"{tag}/{j}")
        if v < (1 << 256) // n * n:
            return v % n
        j += 1


def allocation(seed):
    groups = population()
    tasks = [(STRATA[i//4], groups[i//4][draw(seed,f"source/{i}",len(groups[i//4]))])
             for i in sorted(range(16),key=lambda i:digest(seed,f"order/{i}"))]
    return tasks + [("constant",0),("projection",43690),("two hidden bits",61440),
                    ("degree three",sum(int(x & 7 == 7)<<x for x in range(16)))]


def redraw(seed, task, kind):
    groups = population()
    i = draw(seed,f"alternate/{task}/{kind}/group",4)
    return groups[i][draw(seed,f"alternate/{task}/{kind}/table",len(groups[i]))]
