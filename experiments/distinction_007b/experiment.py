"""Prepare label-free trees, acquire experience, then run frozen target policies."""
import argparse
import hashlib
import itertools
import json
from math import lcm
from pathlib import Path
from .learner import design, infer_context
from .world import catalogue, restricted_session

HERE = Path(__file__).resolve().parent
ARMS = ("learned", "matched", "mixture", "uniform", "minimax", "oracle")


def save(path, value):
    path.write_text(json.dumps(value, separators=(",", ":"), sort_keys=True) + "\n")


def read(path):
    return json.loads(path.read_text())


def orbit(t):
    values = []
    for p in itertools.permutations(range(4)):
        perm = [sum(((q >> i) & 1) << p[i] for i in range(4)) for q in range(16)]
        values += [sum(((t >> j) & 1) << i for i, j in enumerate(perm)),
                   sum((1 - ((t >> (15 - j)) & 1)) << i for i, j in enumerate(perm))]
    return min(values)


def weights():
    prototypes = []
    for j in range(8):
        mask = 1 << (j % 4) if j < 4 else 15 ^ (1 << (j % 4))
        prototypes.append(sum(1 << q for q in range(16) if q & mask == mask))
    return prototypes


def public():
    tables = sorted(catalogue())
    reps = {t: orbit(t) for t in tables}
    groups = sorted(set(reps.values()), key=lambda g: (hashlib.sha256(str(g).encode()).digest(), g))
    source = [t for t in tables if groups.index(reps[t]) % 2 == 0]
    target = sorted(set(tables) - set(source))
    rows = [{t: 1 << (16 - (p ^ t).bit_count()) for t in tables} for p in weights()]
    return tables, source, target, rows


def freeze():
    tables, source, target, rows = public()
    target_set = set(target)
    totals = [sum(w[t] for t in target) for w in rows]
    scale = lcm(*totals)
    regimes = [[w[t] if t in target_set else 0 for t in tables] for w in rows]
    mixture = [sum(scale // total * v[i] for v, total in zip(regimes, totals))
               for i in range(len(tables))]
    policies = {str(z): design(tables, w) for z, w in enumerate(regimes)}
    policies["mixture"] = design(tables, mixture)
    policies["uniform"] = design(tables, [int(t in target_set) for t in tables])
    policies["minimax"] = design(tables, [1] * len(tables), minimax=True)
    return {"source": source, "target": target, "policies": policies}


class Stream:
    def __init__(self, seed, name):
        if len(bytes.fromhex(seed)) != 32:
            raise ValueError("seed must be 256 bits")
        self.prefix = (seed + "/" + name + "/").encode()
        self.counter = 0

    def below(self, n):
        bound = 2**256 - 2**256 % n
        while True:
            value = int.from_bytes(hashlib.sha256(self.prefix + str(self.counter).encode()).digest(), "big")
            self.counter += 1
            if value < bound:
                return value % n


def draws(pool, row, count, stream):
    from bisect import bisect_right
    from itertools import accumulate
    upper = list(accumulate(row[t] for t in pool))
    return [pool[bisect_right(upper, stream.below(upper[-1]))] for _ in range(count)]


def order(seed):
    stream = Stream(seed, "order")
    z = list(range(8))
    for i in range(7, 0, -1):
        j = stream.below(i + 1)
        z[i], z[j] = z[j], z[i]
    return z


def session(program, tree):
    transcript, release = restricted_session(program, tree)
    if release["status"] != "exact_given_monotonicity":
        raise RuntimeError("unresolved leaf")
    return {"observed": [2*q + y for q, y in transcript], "release": release["table"]}


def train(seed, frozen):
    programs = catalogue()
    _, pool, _, rows = public()
    totals = [sum(w[t] for t in pool) for w in rows]
    episodes = []
    for i, regime in enumerate(order(seed)):
        rules = draws(pool, rows[regime], 16, Stream(seed, f"source/{i}"))
        sessions = [session(programs[t], frozen["policies"]["minimax"]["tree"]) for t in rules]
        choice = infer_context([s["release"] for s in sessions], rows, totals)
        episodes.append({"sessions": sessions, "memory": choice})
    return {"source_seed": seed, "episodes": episodes}


def evaluate(seed, frozen, acquired):
    programs = catalogue()
    _, _, pool, rows = public()
    episodes = []
    memories = [e["memory"] for e in acquired["episodes"]]
    for i, z in enumerate(order(acquired["source_seed"])):
        rules = draws(pool, rows[z], 64, Stream(seed, f"target/{i}"))
        keys = (str(memories[i]), str(memories[(i+1) % 8]), "mixture", "uniform", "minimax", str(z))
        arms = {}
        for arm, key in zip(ARMS, keys, strict=True):
            tree = frozen["policies"][key]["tree"]
            arms[arm] = [session(programs[t], tree) for t in rules]
        episodes.append({"regime": z, "targets": rules, "arms": arms})
    return {"target_seed": seed, "episodes": episodes}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("freeze", "train", "evaluate"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("--seed")
    args = parser.parse_args()
    d = args.directory
    if args.stage == "freeze":
        save(d/"design.json", freeze())
    elif args.stage == "train":
        save(d/"selection.json", train(args.seed, read(d/"design.json")))
    else:
        save(d/"sessions.json", evaluate(args.seed, read(d/"design.json"), read(d/"selection.json")))


if __name__ == "__main__":
    main()
