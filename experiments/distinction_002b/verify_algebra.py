"""Independent truth-table interpolation, cyclic identities and calibration."""
from collections import defaultdict
from hashlib import sha256
from itertools import combinations

from .contract import canonical


class Refuted(ValueError):
    status = "refuted_claim"


def match(observed, expected, field):
    if canonical(observed) != canonical(expected):
        raise Refuted("replay disagrees on " + field)


def subsets(items):
    for size in range(len(items) + 1):
        yield from combinations(items, size)


def check_calibration():
    rows = []
    failures = checked = 0
    for rule in range(256):
        g = [(rule >> i) % 2 for i in range(8)]
        # Explicit inclusion-exclusion differences, with translation of the two adjacent pairs.
        a = g[0]
        b = g[1] + g[2] + g[4] - 3*a
        c = g[3] + g[6] - g[1] - 2*g[2] - g[4] + 2*a
        d = g[5] - g[1] - g[4] + a
        e = g[7] - g[3] - g[5] - g[6] + g[1] + g[2] + g[4] - a
        rows.append([a, b, c, d, e])
        for word in range(256):
            x = [int(bit) for bit in format(word, "08b")]
            target = sum(g[x[i-1] + 2*x[i] + 4*x[(i+1) % 8]] for i in range(8))
            pred = 8*a + b*sum(x)
            for i in range(8):
                left, centre, right = x[i-1], x[i], x[(i+1) % 8]
                pred += c*left*centre + d*left*right + e*left*centre*right
            checked += 1
            failures += pred != target
    return {"rules": len(rows), "ring_length": 8, "states_per_rule": 256, "checked": checked,
            "oracle_cell_outputs": 8*checked, "coefficient_order": ["n", "W", "C1", "C2", "T111"],
            "coefficient_rows_sha256": sha256(canonical(rows)).hexdigest(),
            "failures": failures, "model_calls": 0, "paid_inference_calls": 0}


def local_bits(h):
    width = 2*h + 1
    target = []
    for i in range(2**width):
        x = [int(c) for c in format(i, f"0{width}b")[::-1]]
        while len(x) > 1:
            x = [int(x[j-1] != max(x[j], x[j+1])) for j in range(1, len(x)-1)]
        target.append(x[0])
    return target


def check_candidates(h, candidates):
    width = 2*h + 1
    table = local_bits(h)
    rebuilt = []
    for polarity in range(len(table)):
        old, new = defaultdict(int), defaultdict(int)
        for support in subsets(range(width)):
            # Finite difference at zero in the chosen polarity coordinates.
            coefficient = sum((-1)**(len(support)-len(s)) * table[polarity ^ sum(2**j for j in s)]
                              for s in subsets(support))
            if not coefficient:
                continue
            if len(support) > 2 and support[-1] - support[0] > 2:
                pattern = ["?"] * (1 + support[-1] - support[0])
                for j in support:
                    pattern[j-support[0]] = "0" if (polarity >> j) % 2 else "1"
                new["".join(pattern)] += coefficient
            else:
                positive = {j for j in support if not (polarity >> j) % 2}
                for raw in subsets(support):
                    if positive.issubset(raw):
                        if len(raw) == 2:
                            source = "C" + str(raw[1]-raw[0])
                        else:
                            source = {0: "n", 1: "W", 3: "T111"}[len(raw)]
                        old[source] += coefficient * (-1)**(len(raw)-len(positive))
        feature = [[weight, symbol] for symbol, weight in sorted(new.items()) if weight]
        prediction = [[weight, symbol] for symbol, weight in sorted(old.items()) if weight]
        literals = sum(s.count("0")+s.count("1") for _, s in feature)
        rank = [len(feature), literals, len(prediction), polarity]
        rebuilt.append({"polarity": polarity, "feature": feature, "prediction": prediction + [[1, "f2"]],
                        "rank": rank, "selection": "ranked_behind_selected"})
    winner = min(rebuilt, key=lambda row: row["rank"])
    winner["selection"] = "selected"
    match(candidates, rebuilt, "all ranked algebraic candidates")
    return winner


def simulation_baseline(h):
    terms = [["cell", j] for j in range(-h, h+1)]
    while len(terms) > 1:
        terms = [["xor", terms[j], ["or", terms[j+1], terms[j+2]]] for j in range(len(terms)-2)]
    expr = ["count", terms[0]]
    return {"expression": expr, "canonical_bytes": len(canonical(expr)),
            "unshared_cell_reads_per_position": 3**h, "simulation_rule_calls_per_position": h}


def cyclic_identity(p):
    # Edge u -> v shifts a window by one cell. A difference H(v)-H(u)
    # sums to zero on every cyclic ring, including repeated short windows.
    h = p["horizon"]
    width = 2*h + 1
    table = local_bits(h)
    vertices = 2**(width-1)
    edges = []
    for word, target in enumerate(table):
        bits = format(word, f"0{width}b")[::-1]
        f = sum(k for k, motif in p["feature"]
                if all(c == "?" or c == b for c, b in zip(motif, bits)))
        values = {"n": 1, "W": int(bits[0]), "T111": int(bits.startswith("111")), "f2": f}
        for d in range(1, width):
            values["C"+str(d)] = int(bits[0] == bits[d] == "1")
        density = sum(k * values[s] for k, s in p["prediction"])
        edges.append((word % vertices, word // 2, target-density))
    potential = {0: 0}
    for _ in range(width-1):
        for u, v, diff in edges:
            if u in potential:
                potential.setdefault(v, potential[u]+diff)
    match(len(potential), vertices, "potential coverage")
    for u, v, diff in edges:
        match(potential[v]-potential[u], diff, "local cyclic identity")
    return {"neighbourhoods_checked": len(edges), "potential_by_vertex": [potential[i] for i in range(vertices)],
            "failures": 0}
