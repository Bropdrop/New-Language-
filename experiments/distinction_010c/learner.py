"""Standalone observation-only process. A public library can be compiled before allocation."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys

FULL = 65535
CLASSES = ("base", "sensor", "call", "both")


def wire_bits(p):
    sensor, _, op, _, _ = p
    width = 3 + bool(sensor)
    return 3 + width + (4 + 2 * width if op >= 0 else 0)


def resource(p):
    return int(bool(p[0])) + 2 * int(p[2] >= 0)


def forms(sensor):
    values = []
    for x in range(16):
        z = ((x >> 2) & sensor).bit_count() % 2
        values.append(1 + 2 * (x % 4) + 8 * z)
    return [sum(((x & m).bit_count() % 2) << i for i, x in enumerate(values))
            for m in range(16 if sensor else 8)]


def compile_library():
    best = {}
    counts = {}
    work = Counter()

    def offer(table, p):
        kind = resource(p)
        counts.setdefault(table, [0] * 4)[kind] += 1
        rank = (kind.bit_count(), wire_bits(p), p)
        if table not in best or rank < best[table]:
            best[table] = rank
        work["descriptions"] += 1

    for s in range(4):
        affine = forms(s)
        work["affine_cell_evaluations"] += 16 * len(affine)
        for i, value in enumerate(affine):
            offer(value, (s, i, -1, 0, 0))
        for u, a in enumerate(affine):
            for v, b in enumerate(affine):
                cells = [FULL ^ (a | b), a & (FULL ^ b), b & (FULL ^ a), a & b]
                for op in range(16):
                    out = 0
                    for j in range(4):
                        if op & (1 << j):
                            out |= cells[j]
                    work["truth_cell_tests"] += 4
                    for i, residual in enumerate(affine):
                        offer(out ^ residual, (s, i, op, u, v))
    return [[t, best[t][2], counts[t]] for t in sorted(best)], dict(work)


def certificates(log, work):
    collision = None
    affine = None
    basis = {}
    for i, (x, y) in enumerate(log):
        for u, v in log[:i]:
            work["collision_tests"] += 1
            if (x ^ u) & 3 == 0 and y != v and collision is None:
                collision = [u, x]
        row, sign, support = 1 + 2*x, y, 1 << i
        while row:
            j = row.bit_length() - 1
            work["linear_pivots"] += 1
            if j not in basis:
                basis[j] = row, sign, support
                break
            other, label, used = basis[j]
            row, sign, support = row ^ other, sign ^ label, support ^ used
        if row == 0 and sign and affine is None:
            affine = [z for k, (z, _) in enumerate(log) if support & (1 << k)]
    return collision, affine


def session(library, answer, catalogue=False):
    live = library
    work = Counter()
    log, trace = [], []

    def purchase(x):
        nonlocal live
        y = answer(x)
        if type(y) is not int or y not in (0, 1):
            raise ValueError("invalid observation")
        work["filter_tests"] += len(live)
        live = [entry for entry in live if entry[0] >> x & 1 == y]
        log.append([x, y])

    for x in range(4):
        purchase(x)
    while True:
        seen = {x for x, _ in log}
        col, dep = certificates(log, work) if not catalogue else (None, None)
        totals = [sum(entry[2][k] for entry in live) for k in range(4)]
        work["class_additions"] += 4 * len(live)
        step = dict(functions=len(live), descriptions=totals, collision=col, dependency=dep)
        trace.append(step)
        if not live:
            step["status"] = "bounded exclusion"
            return dict(log=log, trace=trace, program=None, table=None, work=dict(work))
        table, p, _ = live[0]
        if len(live) == 1:
            justified = catalogue or ((not p[0] or col is not None) and (p[2] < 0 or dep is not None))
            if justified:
                step["status"] = "identified under class assumption"
                return dict(log=log, trace=trace, program=p, table=table, work=dict(work))
            step["status"] = "missing installation proof"
        else:
            step["status"] = "insufficient observations"
            other, q, _ = live[1]
            differing = (table ^ other) & -(table ^ other)
            step["ambiguity"] = [p, q, differing.bit_length()-1]
        if len(log) == 16:
            step["status"] = "unresolved"
            return dict(log=log, trace=trace, program=None, table=None, work=dict(work))
        def split(x):
            positives = sum(t >> x & 1 for t, _, _ in live)
            work["split_tests"] += len(live)
            return min(positives, len(live)-positives), -x
        query = max((x for x in range(16) if x not in seen), key=split)
        step["next"] = query
        purchase(query)


if __name__ == "__main__":
    library = json.loads(Path("public.json").read_text())
    def ask(x):
        print(json.dumps({"row": x}), flush=True)
        return json.loads(input())
    result = session(library, ask, sys.argv[1] == "catalogue")
    print(json.dumps({"result": result}), flush=True)
