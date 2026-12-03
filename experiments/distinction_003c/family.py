"""Operator certification using the Boolean subset transform and selected endpoint counts."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import pack

from basis import measure

# Support bits run from left (bit zero) to right (bit three).
GROUPS = ((0,), (1,2,4,8), (3,6,12), (5,10), (9,), (7,14), (11,), (13,), (15,))


def transform(values, sign):
    v = values.copy()
    for bit in (1,2,4,8):
        for mask in range(16):
            if mask & bit:
                v[mask] += sign*v[mask ^ bit]
    return v


def inputs(s):
    n = len(s)
    r2, f = measure(int(s,2),n)
    def pair(d):
        k = min(d % n, -d % n)
        return r2[0] - (r2[k]//2 if k else 0)
    return (n,r2[0],pair(1),pair(2),pair(3),r2[-2],*f)


def windows(s):
    return Counter(sum(int(s[(i+j)%len(s)]) << j for j in range(4)) for i in range(len(s)))


def analyze(certs):
    states = sorted({p[t]["state"] for d in certs for p in d["basis"] for t in ("a","b")} |
                    {format(i,f"0{n}b") for n in (1,2,3) for i in range(1<<n)})
    measurements = [inputs(s) for s in states]
    histograms = [windows(s) for s in states]
    pairs = [[(states.index(p["a"]["state"]),states.index(p["b"]["state"])) for p in d["basis"]]
             for d in certs]
    detected = [0]*len(certs)
    maxima = [0]*9
    zero = 0
    stream = sha256()
    for table in range(65536):
        bits = [(table >> m) & 1 for m in range(16)]
        coeff = transform(bits,-1)
        if transform(coeff,1) != bits:
            raise ValueError("local expansion failed")
        weights = [sum(coeff[i] for i in group) for group in GROUPS]
        maxima = [max(m,abs(x)) for m,x in zip(maxima,weights)]
        zero += not any(weights[6:])
        populations = [sum(bits[w]*k for w,k in h.items()) for h in histograms]
        for values,y in zip(measurements,populations):
            if sum(x*k for x,k in zip(values,weights)) != y:
                raise ValueError("global expansion failed")
        for i,(domain,edges) in enumerate(zip(certs,pairs)):
            found = any(populations[a]!=populations[b] for a,b in edges)
            predicted = any(sum(x*k for x,k in zip(v,weights[6:])) != 0
                            for v,_ in domain["reference_contrasts"])
            if found != predicted:
                raise ValueError("basis detection failed")
            detected[i] += found
        stream.update(pack("9b",*weights)+bytes(populations))
    fixture = 40960  # local product at offsets 0, 2 and 3
    example = {"table":fixture,"populations":[sum(k*((fixture>>w)&1) for w,k in h.items())
                                               for h in histograms]}
    return {"example":example,"tables":65536, "local_cases":65536*16, "global_states_per_table":states,
            "direct_populations":65536*len(states), "max_abs_grouped_coefficients":maxima,
            "zero_theta_tables":zero, "tables_detected_by_length":dict(zip(("12","13","14"),detected)),
            "weights_and_populations_sha256":stream.hexdigest()}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bases",type=Path)
    p.add_argument("output",type=Path)
    args = p.parse_args()
    domains = json.loads(args.bases.read_text())["domains"]
    args.output.write_text(json.dumps(analyze(domains),indent=2)+"\n")
