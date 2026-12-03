"""Evaluator-side Boolean-prefix counterexample and long-ring query constructions."""
from collections import Counter
from math import gcd
import json
from pathlib import Path
import sys

from experiments.distinction_004b.family import windows

MASKS = (0,1,3,5,9,7,11,13,15,17,19,21,23,25,27,29,31)


def prefix_pair(plan):
    direction = [row[-1] for row in plan["inverse_numerator"]]
    factor = gcd(*direction)
    c = [v//factor for v in direction]
    local = [sum(v for m,v in zip(MASKS,c) if i&m==m) for i in range(32)]
    # Adding a vertex-potential difference leaves every closed walk sum unchanged.
    # Bound each adjusted edge value by -1 and +1 using difference constraints.
    edges = [(i&15,i>>1,1-v) for i,v in enumerate(local)]+[(i>>1,i&15,1+v) for i,v in enumerate(local)]
    potential = [0]*16
    for _ in range(15):
        for a,b,limit in edges:
            potential[b] = min(potential[b],potential[a]+limit)
    delta = [v+potential[i>>1]-potential[i&15] for i,v in enumerate(local)]
    if not all(abs(x)<=1 for x in delta):
        raise ValueError("bounded prefix construction unsuccessful")
    tables = [sum(1<<i for i,v in enumerate(delta) if v==sign) for sign in (1,-1)]
    ys = [[sum(t>>j&1 for j in windows(s)) for s in plan["states"]] for t in tables]
    return dict(tables=tables,observations=ys,null_direction=c,vertex_potential=potential)


def record(plan):
    states = plan["states"]
    tail = states[12:]
    if not all(s.startswith("0000") for s in tail):
        raise ValueError("tail walks lack a common base vertex")
    hist = [Counter(windows(s)) for s in states]
    packed = "".join(s*15**i for i,s in enumerate(tail))
    h = Counter(windows(packed))
    if any(h[j]!=sum(15**i*g[j] for i,g in enumerate(hist[12:])) for j in range(32)):
        raise ValueError("tail concatenation")
    giant = [1+sum(33**(i+1)*g[j] for i,g in enumerate(hist)) for j in range(32)]
    return dict(prefix=prefix_pair(plan),tail=dict(base=15,length=len(packed),edge_counts=[h[i] for i in range(32)]),
                unrestricted=dict(base=33,length=sum(giant),edge_counts=giant,materialized=False))


if __name__=="__main__":
    plan = json.loads(Path(sys.argv[1]).read_text())
    Path(sys.argv[2]).write_text(json.dumps(record(plan),indent=2)+"\n")
