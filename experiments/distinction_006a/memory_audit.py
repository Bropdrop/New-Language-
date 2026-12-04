"""Secondary, fixed-cohort cross-assignment audit. No training or new observations."""
from collections import Counter
from fractions import Fraction
from itertools import permutations
from pathlib import Path
import json

from . import independent, learner

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE/"evidence"/name).read_bytes())


def matrix(libraries, panels, replay):
    grid = []
    for panel in panels:
        row = []
        for lib in libraries:
            if replay:
                closure = independent.canonical(lib)
                cap,_,complete = independent.bounded(lib)
                independent.require(complete,"incomplete cap enumeration")
                cases = [tuple(seq) for seq in panel]
                hits = sum(y in cap for y in cases[:8])
                size = independent.storage(lib)+sum(independent.bits(len(closure[y])) for y in cases)
            else:
                paths,_ = learner.catalogue(lib)
                fits = [paths[learner.observed(seq)] for seq in panel]
                hits = sum(len(p)<=3 for p in fits[:8])
                size = learner.definition_bits(lib)+sum(learner.program_bits(len(p)) for p in fits)
            row.append([hits,size])
        grid.append(row)
    return grid


def all_assignments():
    records = read("train.json")
    libs = [tuple(map(tuple,episode["waves"][-1]["library"])) for episode in records]
    panels = [episode["replies"][:12] for episode in read("transfer.json")]
    grid = matrix(libs,panels,False)
    if grid!=matrix(libs,panels,True):
        raise ValueError("counterfactual replay mismatch")
    def totals(assignment):
        selected = [row[j] for row,j in zip(grid,assignment,strict=True)]
        return tuple(map(sum,zip(*selected)))
    identity = totals(range(len(libs)))
    histogram = Counter(totals(p) for p in permutations(range(len(libs))))
    n = histogram.total()
    report = {}
    for i,key in enumerate(("hard_fits","related_bits")):
        values = [v[i] for v in histogram]
        better = sum(freq for v,freq in histogram.items() if (v[i]>identity[i] if i==0 else v[i]<identity[i]))
        equal = sum(freq for v,freq in histogram.items() if v[i]==identity[i])
        report[key] = dict(actual=identity[i],lower=min(values),upper=max(values),
                           mean=str(Fraction(sum(v[i]*freq for v,freq in histogram.items()),n)),
                           better=better,equal=equal,worse=n-better-equal)
    return dict(assignments=n,grid=grid,summary=report,
                histogram=[[hits,size,count] for (hits,size),count in sorted(histogram.items())],
                extra_observations=0)


if __name__=="__main__":
    print(json.dumps(all_assignments(),sort_keys=True,separators=(",",":")))
