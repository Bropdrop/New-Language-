"""The instrument owns transitions; an estimator receives only an ordered vector of counts."""
from collections import Counter
from ..distinction_012d.experiment import lookup
from ..distinction_012d.kernel import histogram
from ..distinction_012d.wire import need


def raw_counts(least, goals):
    # Independent of the BFS instrument. Stop at the canonical answer's incoming edge.
    edges = [parent + c for parent in least.values() if len(parent) < 6 for c in "0123"]
    positions = {word: i+1 for i, word in enumerate(edges)}
    result = Counter()
    for goal in goals:
        word = least.get(tuple(goal))
        stop = len(edges) if word is None else positions.get(word, 0)
        result.update(w[-4:] for w in edges[:stop] if len(w) >= 4)
    return result


def profile(service, store, empty, wallet, rules, goals, item):
    cost = lookup(store, empty, goals)
    wallet.reserve(256 + 4*cost + 2*len(rules), item)
    measured = histogram(service.rows, goals)
    need(measured == raw_counts(service.least, goals), "instrument disagrees with raw census")
    return [measured[a] for a, _ in rules]
