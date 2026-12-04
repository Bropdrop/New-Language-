"""Observation-only certificate rules and exact public query-tree design."""
from functools import cache


def bounds(transcript, *, monotone):
    """Return least/greatest possible truth tables given exact labelled queries."""
    ones = zeros = 0
    for q, y in transcript:
        if type(q) is not int or not 0 <= q < 16 or type(y) is not int or y not in (0, 1):
            raise ValueError("malformed observation")
        forced = 1 << q
        if monotone:
            forced = sum(1 << x for x in range(16)
                         if (q & x == q if y else q & x == x))
        if y:
            ones |= forced
        else:
            zeros |= forced
    if zeros & ones:
        raise ValueError("contradictory transcript")
    return ones, 65535 ^ zeros


def certificate(transcript, *, monotone):
    low, high = bounds(transcript, monotone=monotone)
    if low != high:
        return {"status": "provisional", "completions": [low, high]}
    return {"status": "exact_given_monotonicity" if monotone else "exact_unrestricted",
            "table": low}


def design(tables, weights, *, minimax=False):
    """A version is a bitset of compatible rules; priors only rank queries."""
    positive = [sum(1 << i for i, t in enumerate(tables) if t >> q & 1)
                for q in range(16)]
    choices = {}
    work = {"states": 0, "candidate_inputs": 0, "informative_splits": 0}

    @cache
    def visit(version):
        work["states"] += 1
        if version.bit_count() == 1:
            return 0, 0, weights[version.bit_length() - 1]
        best = None
        for q, mask in enumerate(positive):
            work["candidate_inputs"] += 1
            yes = version & mask
            no = version ^ yes
            if not yes or not no:
                continue
            work["informative_splits"] += 1
            c0, d0, w0 = visit(no)
            c1, d1, w1 = visit(yes)
            mass = w0 + w1
            cost = mass + c0 + c1
            depth = 1 + max(d0, d1)
            key = (depth, cost, q) if minimax else (cost, depth, q)
            if best is None or key < best:
                best = key
                out = cost, depth, mass
                choices[version] = q
        return out

    def encode(v):
        if v.bit_count() == 1:
            return "."
        q = choices[v]
        yes = v & positive[q]
        return format(q, "x") + encode(v ^ yes) + encode(yes)

    full = (1 << len(tables)) - 1
    cost, depth, mass = visit(full)
    tree = encode(full)
    visit.cache_clear()
    return {"tree": tree, "weighted_path": cost, "mass": mass,
            "depth": depth, "work": work}


@cache
def decode(tree):
    def read(i):
        if tree[i] == ".":
            return None, i + 1
        q = int(tree[i], 16)
        left, j = read(i + 1)
        right, j = read(j)
        return (q, left, right), j

    root, end = read(0)
    if end != len(tree):
        raise ValueError("extra tree bytes")
    return root


def collect(observe, tree, budget=16):
    """Private world data are unavailable to the query policy."""
    if type(budget) is not int or not 0 <= budget <= 16:
        raise ValueError("invalid budget")
    node = decode(tree)
    transcript = []
    while node is not None and len(transcript) < budget:
        q, left, right = node
        y = observe(q)
        if type(y) is not int or y not in (0, 1):
            raise ValueError("invalid label")
        transcript.append((q, y))
        node = right if y else left
    return transcript


def infer_context(certified, weight_rows, source_totals):
    """Exact maximum likelihood with the normalizing constant of each source law."""
    from fractions import Fraction
    from math import prod
    scores = [Fraction(prod(w[t] for t in certified), total ** len(certified))
              for w, total in zip(weight_rows, source_totals, strict=True)]
    return max(range(len(scores)), key=scores.__getitem__)

