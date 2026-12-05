"""Fixed hash-addressed pilot roster. No performance measurements occur here."""
from hashlib import sha256
from itertools import permutations
from pathlib import Path

from ..distinction_012d.wire import ROOT, digest, enc, need, read, save

HERE = Path(__file__).resolve().parent
EVID = HERE / "evidence"
SEED = "012E-v1/467904a172bb43c420af979f37cb994fbf6b4180"


def draw(*address):
    return int.from_bytes(sha256("/".join(map(str, (SEED, *address))).encode()).digest(), "big")


def rows_for(group, i):
    def numbers(tag, a, n):
        return [draw(group, i, tag, a, j) for j in range(n)]

    def ordering(values):
        return sorted(range(len(values)), key=values.__getitem__)

    rows = []
    for a in range(4):
        keys = numbers("cell", a, 6)
        row = [k % 6 for k in keys]
        if group == "product":
            p = numbers("two", a, 2)
            q = numbers("three", a, 3)
            row = [3 * (p[s // 3] % 2) + q[s % 3] % 3 for s in range(6)]
        elif group == "reset" and a == 0:
            row = [row[0]] * 6
        elif (group == "reset" and a == 1) or (group != "reset" and i % 2 == 0):
            row = ordering(keys)
        rows.append(row)
    states = ordering(numbers("states", 0, 6))
    actions = ordering(numbers("actions", 0, 4))
    return [[states.index(rows[a][s]) for s in states] for a in actions]


def canonical(rows):
    # p lists the old names in new numerical order. Sorting removes action names.
    return min(tuple(sorted(tuple(p.index(row[s]) for s in p) for row in rows))
               for p in permutations(range(6)))


def historical():
    old = ROOT / "experiments"
    first = read(old / "distinction_012a/evidence", "source.json")
    previous = read(old / "distinction_012d/evidence", "cohort.json")
    return [d["observations"] for d in first] + [
        d["rows"] for batch in previous.values() for d in batch]


def device(group, i):
    rows = rows_for(group, i)
    out = {"id": i, "rows": rows}
    seen = set()
    batches = [("cal", 3), ("val", 3)] + ([] if group == "source" else [("test", 6)])
    for split, words in batches:
        goals, draws, repeats = [], [], 0
        for slot in range(words + words // 3):
            for retry in range(256):
                raw = [draw(group, i, split, slot, retry, j) for j in range(6)]
                goal = list(range(6))
                if slot < words:
                    for action in raw:
                        goal = [rows[action % 4][s] for s in goal]
                else:
                    goal = [x % 6 for x in raw]
                if tuple(goal) not in seen or retry == 255:
                    break
            repeats += tuple(goal) in seen
            seen.add(tuple(goal))
            goals.append(goal)
            draws.append(retry + 1)
        out[split] = dict(goals=goals, draws=draws, repeats=repeats)
    return out


def allocate(folder):
    seen = {canonical(rows) for rows in historical()}
    roster = {}
    for group in ("source", "ordinary", "reset", "product"):
        batch = [device(group, i) for i in range(8)]
        for rec in batch:
            token = canonical(rec["rows"])
            need(token not in seen, "registered roster failed structural novelty")
            seen.add(token)
        roster[group] = batch
    save(folder, "roster.json", roster)
    save(folder, "allocation.json", dict(seed=SEED, sha256=digest(enc(roster))))


if __name__ == "__main__":
    allocate(EVID)

