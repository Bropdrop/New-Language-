"""Independent coverage of all syntactically legal paths on actual cyclic endpoints."""
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from math import gcd

from experiments.distinction_005a.audit import check, full_key


def build(batch):
    groups = defaultdict(list)
    for j,(s,k) in enumerate(batch):
        check(k == full_key(s), "false inherited measurements")
        groups[tuple(k)].append(j)
    all_edges = sorted(((v[0],i) for v in groups.values() for i in v[1:]),key=lambda e:e[1])
    edges = [all_edges[(len(all_edges)-1)*j//31] for j in range(32)]
    strings = [batch[i][0] for pair in edges for i in pair]
    n = len(strings[0])
    check(all(len(s)==n for s in strings),"ring length")
    blocks = len(strings)
    initial = sum(int(s,2) << (i*n) for i,s in enumerate(strings))
    low = sum(1 << (n*i) for i in range(blocks))
    full = (1 << (blocks*n))-1
    width = (1<<n)-1

    @lru_cache(maxsize=None)
    def direction(field):
        values = []
        for _ in edges:
            values.append((field & width).bit_count() - ((field>>n) & width).bit_count())
            field >>= 2*n
        return normalized(values)

    results = []
    for table in [None,*range(16)]:
        # Enumerate the syntax tree with no pruning. Deduplicate only final packed fields.
        fields = set()
        paths = 0
        def walk(x, depth, shifts):
            nonlocal paths
            fields.add(x)
            paths += 1
            if depth == 10:
                return
            if shifts < 6:
                rot = ((x<<1) & (full^low)) | ((x>>(n-1)) & low)
                walk(rot,depth+1,shifts+1)
            walk(x^initial,depth+1,shifts)
            if table is not None:
                # Shannon expansion on the initial bit, separately from the learner's LUT.
                rows = [0, full^x, x, full]
                mapped = (rows[table&3] & (full^initial)) | (rows[table>>2] & initial)
                walk(mapped,depth+1,shifts)
        walk(initial,0,0)
        dirs = {direction(v) for v in fields}
        dirs.discard(())
        wire = b"".join(sorted(bytes(z+32 for z in v) for v in dirs))
        results.append((dirs,dict(table=table,paths=paths,observable_fields=len(fields),
                                   directions=len(dirs),digest=sha256(wire).hexdigest())))
    return edges,results


def normalized(v):
    first = next((x for x in v if x),0)
    if first == 0:
        return ()
    divisor = gcd(*v) * (1 if first>0 else -1)
    return tuple(x//divisor for x in v)


def verify_coverage(geom,labels,claim):
    edges,results = geom
    if claim["status"] == "coverage_exhausted":
        # Do not issue any exclusion from partial coverage.
        return False,False
    check(claim["status"]=="covered" and claim["pairs"]==[list(p) for p in edges],"wrong projection")
    check(len(claim["tables"])==17,"omitted operator")
    y = normalized([labels[a]-labels[b] for a,b in edges])
    exclusions = []
    for (dirs,stats),c in zip(results,claim["tables"],strict=True):
        excluded = bool(y and y not in dirs)
        check(all(c[k]==stats[k] for k in ("table","digest","directions")) and
              c["excluded"] is excluded,"false direction certificate")
        exclusions.append(excluded)
    check(sum(row["transitions"] for row in claim["tables"])<=1_500_000,"coverage limit")
    return exclusions[0],all(exclusions)
