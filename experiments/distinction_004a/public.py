"""Public initial-state measurements and exact row-space operations."""
from math import gcd

from experiments.distinction_003c.basis import measure

OLD = ("n", "W", "C1", "C2", "C3", "T111", "M(11?1)", "M(1?11)", "M(1111)", "C4", "f2")
MOTIFS = tuple("".join("1" if mask & (1 << j) else "?" for j in range(5))
               for mask in range(32) if mask & 17 == 17 and mask.bit_count() >= 3)


def measurements(state):
    n = len(state)
    if not n or set(state) - {"0", "1"}:
        raise ValueError("invalid binary ring")
    word = int(state, 2)
    r2, four = measure(word, n)
    def pair(d):
        j = min(d % n, -d % n)
        return r2[0] - (r2[j]//2 if j else 0)
    old = (n, r2[0], pair(1), pair(2), pair(3), r2[-2], *four, pair(4), r2[-1])
    mask = (1 << n)-1
    shifts = [((word << (j % n)) & mask) | (word >> (n-j % n)) for j in range(5)]
    new = []
    for pattern in MOTIFS:
        hits = mask
        for j, char in enumerate(pattern):
            if char == "1":
                hits &= shifts[j]
        new.append(hits.bit_count())
    return (n, *r2, *four), old + tuple(new)


class RowBasis:
    """Integer echelon basis. Normalize each residual by its integer content."""
    def __init__(self):
        self.rows = {}
        self.reduction_cells = 0

    def insert(self, values):
        v = list(values)
        for j, row in sorted(self.rows.items()):
            if v[j]:
                factor = v[j]
                v = [row[j]*x - factor*y for x, y in zip(v, row, strict=True)]
                divisor = gcd(*v) or 1
                v = [x//divisor for x in v]
                self.reduction_cells += len(v)
        pivot = next((j for j,x in enumerate(v) if x), None)
        if pivot is None:
            return False
        self.rows[pivot] = v
        return True


def values(proposal, row):
    g = sum(k*row[len(OLD)+MOTIFS.index(p)] for k,p in proposal["feature"])
    y = sum(k*(g if term == "g" else row[OLD.index(term)]) for k,term in proposal["prediction"])
    return g, y


def predict(proposal, state):
    return values(proposal, measurements(state)[1])[1]
