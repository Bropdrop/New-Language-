"""Small exact world and feature language. Python standard library only."""
from itertools import combinations


def rotate(word, n, distance):
    if n < 1 or not 0 <= word < (1 << n):
        raise ValueError("Invalid cyclic binary state")
    d = distance % n
    return ((word >> d) | (word << (n - d))) & ((1 << n) - 1) if d else word


def step(word, n):
    return word ^ rotate(word, n, 1)


def nonlinear_step(word, n):
    return rotate(word, n, -1) ^ (word | rotate(word, n, 1))


def evolve(word, n, ticks, nonlinear=False):
    if ticks < 0:
        raise ValueError("Negative horizon")
    update = nonlinear_step if nonlinear else step
    for _ in range(ticks):
        word = update(word, n)
    return word


def parity_count(word, n, offsets):
    output = 0
    for offset in offsets:
        output ^= rotate(word, n, offset)
    return output.bit_count()


def spectrum(word, n):
    return (word.bit_count(),) + tuple(parity_count(word, n, (0, d))
                                       for d in range(1, n // 2 + 1))


def text_state(word, n):
    """Display position zero at the LEFT; avoids implicit endian ambiguity."""
    return ''.join(str((word >> i) & 1) for i in range(n))


def parse_state(text):
    if not text or any(c not in '01' for c in text):
        raise ValueError("Expected a nonempty binary string")
    return sum((c == '1') << i for i, c in enumerate(text))


def templates(span=7):
    return [tuple((0,) + rest) for size in range(span + 1)
            for rest in combinations(range(1, span + 1), size)]


def polynomial_support(horizon):
    """Repeated formal multiplication by (1+z), without ring reduction."""
    support = {0}
    for _ in range(horizon):
        shifted = {d + 1 for d in support}
        support ^= shifted
    return tuple(sorted(support))
