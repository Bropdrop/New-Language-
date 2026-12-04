"""Post-submission audit of the frozen 009B language. No target labels are read."""
import argparse
from collections import Counter, deque
from itertools import product
import json
from pathlib import Path

from experiments.distinction_009b.layout.audit import profiles, space


WORDS = tuple("".join(x) for n in range(5) for x in product("0123", repeat=n))
MAX_WORK = 2_000_000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def strict_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=unique)


def validate_graph(g):
    require(type(g) is dict and set(g) == {"n", "edges"}, "unexpected graph fields")
    n, edges = g["n"], g["edges"]
    require(type(n) is int and 1 <= n <= 32, "graph size")
    require(type(edges) is list and len(edges) <= 4096, "edge count")
    for e in edges:
        require(type(e) is list and len(e) == 3 and all(type(i) is int for i in e), "edge triple")
        require(0 <= e[0] < 4 and 0 <= e[1] < n and 0 <= e[2] < n, "edge range")


class Support:
    """One bit per move set for each arity, initial layout and goal."""

    def __init__(self, labels):
        require(type(labels) is list and len(labels) == len(WORDS), "source scope")
        self.witness = None
        first = {}
        for w, row in zip(WORDS, labels):
            require(type(row) is list and len(row) == 2 and row[0] == w, "source shortlex order")
            y = row[1]
            require(type(y) is int and y in (0, 1), "nonbinary observation")
            counts = tuple(w.count(c) for c in "0123")
            old, value = first.setdefault(counts, (w, y))
            if self.witness is None and y != value:
                self.witness = dict(words=[old, w], labels=[value, y], counts=list(counts))
        self.masks = []
        self.filter_work = 0
        self.by_arity = []
        for k in range(3):
            _, sets, _, starts, goals = space(k)
            masks = [(1 << len(sets)) - 1] * (len(starts) * len(goals))
            for w, label in labels:
                answers = profiles(k, w)
                self.filter_work += len(masks)
                masks = [a & (b if label else ~b) for a, b in zip(masks, answers)]
                if not any(masks):
                    break
            self.masks.append(masks)
            self.by_arity.append(sum(x.bit_count() for x in masks))

    def programs(self):
        for k, masks in enumerate(self.masks):
            moves, sets, _, starts, goals = space(k)
            for group, bits in enumerate(masks):
                start, idx = divmod(group, len(goals))
                goal = ["false", "true"][idx] if idx < 2 else list(goals[idx])
                while bits:
                    low = bits & -bits
                    ids = sets[low.bit_length()-1]
                    yield dict(arity=k, starts=list(starts[start]), goal=goal, moves=[list(moves[i]) for i in ids])
                    bits ^= low


class Exhausted(Exception):
    pass


class Meter:
    def __init__(self, budget):
        require(type(budget) is int and 0 <= budget <= MAX_WORK, "graph work budget")
        self.remaining = budget
        self.counters = Counter()

    def charge(self, kind):
        if self.remaining == 0:
            raise Exhausted
        self.remaining -= 1
        self.counters[kind] += 1


def matrix(g, p, meter):
    """Predecessor closure from accepting configurations, independent of the forward runner."""
    n = g["n"]
    adj = [[set() for _ in range(n)] for _ in range(9)]
    for i in range(n):
        adj[0][i].add(i)
    for a, i, j in g["edges"]:
        meter.charge("edges_read")
        adj[a+1][i].add(j)
        adj[a+5][j].add(i)
    configs = list(product(range(n), repeat=p["arity"]))
    pred = {q: [] for q in configs}
    for q in configs:
        for move in p["moves"]:
            meter.charge("moves_inspected")
            for dest in product(*(sorted(adj[d][v]) for v, d in zip(q, move))):
                meter.charge("product_edges")
                pred[dest].append(q)
    rows = [0]*n
    # Cache by the complete accepting set. Anchors may affect both acceptance and the seed.
    closures = {}
    for u,v in product(range(n), repeat=2):
        marked = []
        for q in configs:
            meter.charge("acceptance_tests")
            goal = p["goal"]
            refs = (u,v) + q
            if goal == "true" or (type(goal) is list and refs[goal[0]] == refs[goal[1]]):
                marked.append(q)
        key = tuple(marked)
        if key not in closures:
            reached = set(marked)
            queue = deque(marked)
            while queue:
                for predecessor in pred[queue.popleft()]:
                    meter.charge("predecessors_read")
                    if predecessor not in reached:
                        reached.add(predecessor)
                        queue.append(predecessor)
            closures[key] = reached
        init = tuple((u,v)[a] for a in p["starts"])
        if init in closures[key]:
            rows[u] |= 1 << v
    return tuple(rows)


def contrast(matrices):
    (a, p), (b, q) = list(matrices.items())[:2]
    i = next(i for i in range(len(a)) if a[i] != b[i])
    diff = a[i] ^ b[i]
    j = (diff & -diff).bit_length() - 1
    return dict(pair=[i,j], values=[a[i] >> j & 1, b[i] >> j & 1], programs=[p,q])


def classify(support, graph, budget=MAX_WORK, *, enumerate_all=False):
    validate_graph(graph)
    meter = Meter(budget)
    matrices = {}
    completed = 0
    total = sum(support.by_arity)
    cutoff = False
    try:
        for p in support.programs():
            mat = matrix(graph, p, meter)
            matrices.setdefault(mat, p)
            completed += 1
            if len(matrices) > 1 and not enumerate_all:
                break
    except Exhausted:
        cutoff = True
    full = completed == total
    if not total:
        status = "source_class_excluded"
    elif len(matrices) >= 2:
        status = "certified_ambiguous"
    elif full:
        status = "conditionally_identified"
    else:
        status = "resource_exhausted"
    report = dict(status=status, observations=len(WORDS), source_count_collision=support.witness,
                  compatible_by_arity=support.by_arity, source_mask_intersections=support.filter_work,
                  graph_programs_completed=completed, full_coverage=full, budget_exhausted=cutoff,
                  matrices_seen=len(matrices), graph_work=dict(meter.counters))
    if status == "conditionally_identified":
        report["matrix"] = list(next(iter(matrices)))
    if status == "certified_ambiguous":
        report["contrast"] = contrast(matrices)
    return report, matrices


def packet(document, budget):
    require(type(document) is dict and set(document) == {"observations","graph"}, "unexpected audit packet fields")
    validate_graph(document["graph"])
    return classify(Support(document["observations"]), document["graph"], budget)[0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument("--budget", type=int, default=MAX_WORK)
    args = parser.parse_args()
    print(json.dumps(packet(strict_json(args.packet.read_bytes()), args.budget), indent=2))
