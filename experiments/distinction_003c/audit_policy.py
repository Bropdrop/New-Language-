"""Exercise the actual, unmodified 003B contrast planner on its frozen control transcripts."""
import argparse
from collections import defaultdict
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
B = HERE.parent / "distinction_003b"
A = HERE.parent / "distinction_003a"
sys.path[:0] = [str(B),str(A),str(A/"packet")]
from policy import Limit, Meter, Planner, fit, motif, representation, supports
from settings import LIMITS, SEEDS


def edge_digest(edges):
    stream = sha256()
    for s,t,profiles in sorted(edges):
        item = [s,t,profiles[4],profiles[5]]
        stream.update(json.dumps(item,separators=(",",":")).encode()+b"\n")
    return stream.hexdigest()


def archived_paths():
    paths = []
    for line in (B/"evidence/frozen.jsonl").read_text().splitlines():
        row = json.loads(line)
        world,n,seed,arm = row["condition"]
        if world != "control-identity" or arm != "contrast":
            continue
        meter = Meter.fromkeys(LIMITS,0)
        plan = Planner(arm,n,seed,meter)
        edges = edge_digest(plan.edges)
        initial = dict(meter)
        queries = []
        while len(queries)<32:
            for s in plan.next_batch():
                event = row["events"][len(queries)]
                if event != {"request":{"observe":s},"response":{"population":s.count("1")}}:
                    raise ValueError("frozen control disclosure mismatch")
                plan.record(s,event["response"]["population"])
                queries.append(s)
        attempts = []
        msg = fit(plan,attempts)
        if (msg!=row["events"][-1]["request"] or attempts!=row["attempts"] or meter!=row["work"]
                or json.loads(json.dumps(plan.trace))!=row["contrasts"]):
            raise ValueError("frozen trace or accounting mismatch")
        paths.append(dict(n=n,seed=seed,edges_sha256=edges,edges=len(plan.edges),init_work=initial,
                          queries=queries,work=dict(meter)))
    return paths


def geometry_14():
    # Static measurements for an audit of the caps. No planner or label queries at this size.
    n = 14
    groups = defaultdict(list)
    raw_sizes = defaultdict(int)
    for i in range(1<<n):
        s = format(i,"014b")
        orbit = {s[d:]+s[:d] for d in range(n)}
        if s==min(orbit):
            key = representation(s)
            groups[key].append(s)
            raw_sizes[key] += len(orbit)
    edges = vertices = mixed = nonzero4 = nonzero5 = 0
    for group in groups.values():
        if len(group)<2:
            continue
        vertices += len(group)
        profiles = {s:[tuple(motif(s,p) for p in supports(k)) for k in (4,5)] for s in group}
        informative = False
        for a,b in combinations(group,2):
            edges += 1
            f,g = profiles[a],profiles[b]
            nonzero4 += f[0]!=g[0]
            nonzero5 += f[1]!=g[1]
            informative |= f!=g
        mixed += informative
    return dict(orbits=sum(map(len,groups.values())),edges=edges,incident_reps=vertices,
                nonzero4=nonzero4,nonzero5=nonzero5,informative_fibres=mixed,
                max_raw_class=max(raw_sizes.values()),sum_squared_raw_classes=sum(x*x for x in raw_sizes.values()))


def audit():
    meter = Meter.fromkeys(LIMITS,0)
    try:
        Planner("contrast",14,SEEDS[0],meter)
    except Limit as e:
        failure = str(e)
    else:
        raise ValueError("expected the unchanged 003B priority limit")
    return dict(archived_paths=archived_paths(),static_geometry_14=geometry_14(),
                original_14_constructor=dict(exhausted=failure,spent=dict(meter),observations=0),
                original_limits=LIMITS)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.parse_args().output.write_text(json.dumps(audit(),indent=2)+"\n")
