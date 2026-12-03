"""Evaluator-side exact counts of truth tables using window histograms at certified endpoints."""
from collections import Counter
import json
from pathlib import Path
import sys


def windows(state):
    cells = list(map(int, state))
    n = len(cells)
    return [sum(cells[(i+j) % n] << j for j in range(5)) for i in range(n)]


def columns(pairs):
    histograms = []
    for pair in pairs:
        a = Counter(windows(pair["a"]))
        b = Counter(windows(pair["b"]))
        histograms.append([a[j] - b[j] for j in range(32)])
    return list(zip(*histograms, strict=True))


def half_counts(deltas):
    # In Gray-code order adjacent assignments toggle one local truth-table bit.
    total = [0]*len(deltas[0])
    counts = Counter({tuple(total): 1})
    for step in range(1, 1 << len(deltas)):
        changed = step & -step
        direction = -1 if (step ^ (step >> 1)) & changed == 0 else 1
        row = deltas[changed.bit_length()-1]
        for j,v in enumerate(row):
            total[j] += direction*v
        counts[tuple(total)] += 1
    return counts


def prefix_counts(deltas):
    halves = [half_counts(group) for group in (deltas[:16], deltas[16:])]
    counts = []
    for width in range(len(deltas[0])+1):
        left, right = Counter(), Counter()
        for signature, mass in halves[0].items():
            left[signature[:width]] += mass
        for signature, mass in halves[1].items():
            right[tuple(-x for x in signature[:width])] += mass
        counts.append(sum(mass * right[s] for s,mass in left.items()))
    return counts


def population(table, state):
    return sum((table >> j) & 1 for j in windows(state))


def classify(plan):
    signatures = columns(plan["pairs"])
    counts = prefix_counts(signatures)
    controls = []
    for name, table in (("zero", 0), ("five_way_AND", 1 << 31),
                        ("inherited_f2_fixture", 1768516010)):
        labels = [population(table,s) for s in plan["endpoints"]]
        controls.append(dict(name=name,table=table,populations=labels))
    return dict(equal_after_pairs=counts, tables=1<<32, failures_at_14=counts[0]-counts[3],
                sufficient_at_14_but_fail_elsewhere=counts[3]-counts[-1],
                sufficient_at_every_length=counts[-1], some_failure=counts[0]-counts[-1],
                examples=controls, half_assignments=2*(1<<16))


if __name__ == "__main__":
    result = classify(json.loads(Path(sys.argv[1]).read_text()))
    Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+"\n")
