"""Population-only learner for the established one-step, four-input ring family.

This standalone module is the entire investigator-side program.
"""
from fractions import Fraction
from functools import lru_cache
import json
from math import lcm
import sys


@lru_cache(maxsize=256)
def measurements(state):
    if not isinstance(state, str) or not state or set(state) - {"0", "1"}:
        raise ValueError("expected a nonempty binary ring")
    n = len(state)
    ones = state.count("1")
    mismatch = [sum(x != state[(i+d) % n] for i, x in enumerate(state))
                for d in range(1, n//2 + 1)]

    def motif(pattern):
        return sum(all(bit == "?" or state[(i+j) % n] == bit for j, bit in enumerate(pattern))
                   for i in range(n))

    triple = motif("111")
    f2 = 2*motif("1000") - 4*motif("11000") + 2*motif("11?00") - motif("1?00") + 2*motif("1?000")
    key = (n, ones, *mismatch, triple, f2)
    distances = [0, *mismatch]
    pairs = [ones - distances[min(d % n, -d % n)]//2 for d in (1, 2, 3)]
    row = (n, ones, *pairs, triple, motif("11?1"), motif("1?11"), motif("1111"))
    return key, row


class ExactSystem:
    """Factor a fixed public square matrix once, then apply its scaled integer inverse."""
    def __init__(self, matrix):
        n = len(matrix)
        if not n or any(len(row) != n for row in matrix):
            raise ValueError("expected a square matrix")
        a = [[Fraction(v) for v in row] + [Fraction(i == j) for j in range(n)]
             for i, row in enumerate(matrix)]
        determinant = Fraction(1)
        for j in range(n):
            pivot = next((i for i in range(j, n) if a[i][j]), None)
            if pivot is None:
                raise ValueError("singular public design")
            if pivot != j:
                a[j], a[pivot] = a[pivot], a[j]
                determinant *= -1
            divisor = a[j][j]
            determinant *= divisor
            a[j] = [v/divisor for v in a[j]]
            for i in range(n):
                if i != j and a[i][j]:
                    scale = a[i][j]
                    a[i] = [v-scale*w for v, w in zip(a[i], a[j])]
        self.determinant = int(determinant)
        self.denominator = lcm(*(v.denominator for row in a for v in row[n:]))
        self.numerator = tuple(tuple(int(v*self.denominator) for v in row[n:]) for row in a)

    def solve(self, labels):
        if len(labels) != len(self.numerator):
            raise ValueError("incomplete right-hand side")
        result = []
        for row in self.numerator:
            value, remainder = divmod(sum(x*y for x, y in zip(row, labels)), self.denominator)
            if remainder:
                raise ValueError("non-integral grouped coefficient")
            result.append(value)
        return tuple(result)


class Learner:
    anchors = (1, 3, 5, 6, 7, 8)

    def __init__(self, states):
        if len(states) != 9 or len(set(states)) != 9 or any(len(s) != 14 for s in states):
            raise ValueError("expected nine distinct length-14 query states")
        self.states = tuple(states)
        keys, self.rows = zip(*(measurements(s) for s in states))
        contrasts = []
        for i in (0, 2, 4):
            if keys[i] != keys[i+1]:
                raise ValueError("diagnostic endpoints differ under full R2")
            a, b = self.rows[i], self.rows[i+1]
            contrasts.append([x-y for x, y in zip(a[6:], b[6:])])
        self.new_terms = ExactSystem(contrasts)
        self.old_terms = ExactSystem([self.rows[i][:6] for i in self.anchors])

    def learn(self, populations):
        if (len(populations) != 9
                or any(type(y) is not int or not 0 <= y <= 14 for y in populations)):
            raise ValueError("expected nine integer population observations in [0,14]")
        differences = [populations[i]-populations[i+1] for i in (0, 2, 4)]
        witness = next((j for j, dy in enumerate(differences, 1) if dy), 0)
        theta = self.new_terms.solve(differences)
        residuals = [populations[i] - sum(x*t for x, t in zip(self.rows[i][6:], theta))
                     for i in self.anchors]
        coefficients = self.old_terms.solve(residuals) + theta
        return witness, coefficients


def predict(coefficients, state):
    """Apply the complete learned population predictor to a raw initial ring."""
    _, row = measurements(state)
    return sum(c*v for c, v in zip(coefficients, row, strict=True))


def main():
    # A single nonadaptive query schedule is reused. A line is one independent world.
    # No ordinal, identifier, table, evaluation case or prior response enters learn().
    learner = Learner(json.loads(input()))
    print(json.dumps({"observe": learner.states}), flush=True)
    for line in sys.stdin:
        witness, coefficients = learner.learn(json.loads(line))
        print(json.dumps([witness, coefficients], separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
