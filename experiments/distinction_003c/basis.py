"""Label-free certificate generator. One reference state per (length, full R2) fibre."""
from collections import Counter
from fractions import Fraction
from itertools import permutations
from math import prod
import argparse
import json
from pathlib import Path

FEATURES = ("11?1", "1?11", "1111")
F2 = ((2, "1000"), (-4, "11000"), (2, "11?00"), (-1, "1?00"), (2, "1?000"))


def measure(word, n):
    mask = (1 << n) - 1
    shifts = [word]
    for d in range(1, max(4, n//2) + 1):
        j = d % n
        shifts.append(((word << j) & mask) | (word >> (n-j)))

    def motif(pattern):
        hits = mask
        for j, bit in enumerate(pattern):
            if bit == "1":
                hits &= shifts[j]
            elif bit == "0":
                hits &= ~shifts[j]
        return hits.bit_count()

    r2 = (word.bit_count(), *[(word ^ shifts[d]).bit_count() for d in range(1, n//2+1)],
          motif("111"), sum(weight*motif(p) for weight, p in F2))
    return r2, tuple(motif(p) for p in FEATURES)


def insert(delta, rows):
    v = list(map(Fraction, delta))
    for pivot in sorted(rows):
        factor = v[pivot]
        v = [x-factor*y for x,y in zip(v, rows[pivot])]
    for j, value in enumerate(v):
        if value:
            rows[j] = [x/value for x in v]
            return True
    return False


def minor(matrix, columns):
    return sum((-1)**sum(i > j for a,i in enumerate(perm) for j in perm[a+1:])
               * prod(row[columns[j]] for row,j in zip(matrix,perm))
               for perm in permutations(range(len(columns))))


def certificate(n):
    reference, echelon = {}, {}
    contrasts, pairs = Counter(), []

    def endpoint(index, key, f):
        return {"state": format(index, f"0{n}b"), "R2": key, "F": f}

    for word in range(1 << n):
        r2, f = measure(word,n)
        if r2 not in reference:
            reference[r2] = word, f
            continue
        anchor, origin = reference[r2]
        v = tuple(a-b for a,b in zip(f,origin))
        if v not in contrasts and any(v) and insert(v,echelon):
            pairs.append({"a": endpoint(word,r2,f), "b": endpoint(anchor,r2,origin), "delta": v})
        contrasts[v] += 1

    cols = sorted(echelon)
    return {"n": n, "basis": pairs, "rank": len(pairs), "minor_columns": cols,
            "signed_minor": minor([p["delta"] for p in pairs],cols),
            "endpoints": len({p[side]["state"] for p in pairs for side in ("a","b")}),
            "reference_contrasts": [[v,count] for v,count in sorted(contrasts.items())],
            "work": {"states": 1 << n, "fibres": len(reference), "target_queries": 0,
                     "reference_differences": sum(contrasts.values()),
                     "distinct_nonzero_rank_tests": sum(any(v) for v in contrasts),
                     "bit_rotations": (1 << n)*max(4,n//2),
                     "mismatch_popcounts": (1 << n)*(n//2), "motif_popcounts": (1 << n)*9}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--runtime", type=Path, help="separate Linux process measurements")
    args = parser.parse_args()
    domains, runtime = [], []
    if args.runtime:
        import resource
        import time
    for n in (12,13,14):
        if args.runtime:
            start, cpu = time.monotonic(), time.process_time()
        domains.append(certificate(n))
        if args.runtime:
            runtime.append(dict(n=n, wall_seconds=time.monotonic()-start,
                                process_cpu_seconds=time.process_time()-cpu,
                                cumulative_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    if args.runtime:
        args.runtime.write_text(json.dumps(runtime,indent=2)+"\n")
    definitions = {"fibre_key": ["n","W","D1..Dfloor(n/2)","M(111)","f2"],
                   "D": "cyclic mismatch count", "f2": F2, "F": FEATURES,
                   "orientation": "position zero left; forward cyclic offsets; overlapping matches",
                   "domain": "all binary strings at the stated length, lexicographic order",
                   "contrast": "F(current) minus F(first state in fibre)"}
    report = {"definitions": definitions, "domains": domains}
    args.output.write_text(json.dumps(report, indent=2) + "\n")
