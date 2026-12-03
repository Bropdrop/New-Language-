"""Trusted deterministic investigator. Staged with only client.py and measure.py."""
from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
import json
import resource
import sys

from client import request
from measure import motif, representation


class Limit(Exception):
    pass


LIMITS = {"signature_states": 4200, "candidate_literal_visits": 120000, "matrix_updates": 200000}


class Meter(dict):
    def charge(self, key, amount=1):
        value = self.get(key, 0) + amount
        if key in LIMITS and value > LIMITS[key]:
            raise Limit(key)
        self[key] = value


def supports(width):
    result = []
    for mask in range(2**width):
        if mask & 1 and mask >> (width-1) and mask.bit_count() >= 3:
            result.append("".join("1" if mask >> j & 1 else "?" for j in range(width)))
    return result


def solve(design, labels, meter):
    width = len(design[0])
    meter.charge("matrix_updates", len(design)*(width+1))
    rows = [list(map(Fraction, row+[y])) for row, y in zip(design, labels)]
    pivots = []
    for col in range(width):
        top = len(pivots)
        pivot = next((i for i in range(top, len(rows)) if rows[i][col]), None)
        if pivot is None:
            continue
        rows[top], rows[pivot] = rows[pivot], rows[top]
        divisor = rows[top][col]
        meter.charge("matrix_updates", width+1)
        rows[top] = [v/divisor for v in rows[top]]
        for i, row in enumerate(rows):
            if i != top and row[col]:
                meter.charge("matrix_updates", width+1)
                factor = row[col]
                rows[i] = [x-factor*y for x, y in zip(row, rows[top])]
        pivots.append(col)
    if any(row[-1] for row in rows[len(pivots):]):
        return "inconsistent", None
    weights = [Fraction(0)]*width
    for i, col in enumerate(pivots):
        weights[col] = rows[i][-1]
    if any(k.denominator != 1 or abs(k)>64 for k in weights):
        return "outside_language", None
    return "fit", list(map(int, weights))


def discover(arm, observe, meter, attempts):
    order = sorted((format(i, "012b") for i in range(4096)),
                   key=lambda s: (sha256(("003A/query/1/"+s).encode()).digest(), s))
    meter.charge("priority_hashes", len(order))
    signatures, buckets = {}, defaultdict(list)

    def signature(s):
        if s not in signatures:
            meter.charge("signature_states")
            signatures[s] = representation(s)
        return signatures[s]

    if arm == "guided":
        for s in order:
            buckets[signature(s)].append(s)
    seen = {}
    witness = None

    def partner(s):
        for t in buckets[signature(s)]:
            meter.charge("partner_tests")
            if t not in seen and t not in s+s:
                return t
        return None

    while len(seen) < 32:
        choice = None
        if arm == "guided" and len(seen) >= 16 and witness is None:
            for anchor in seen:
                choice = partner(anchor)
                if choice is not None:
                    break
            if choice is None:
                choice = next((s for s in order if s not in seen and partner(s) is not None), None)
        if choice is None:
            choice = next(s for s in order if s not in seen)
        key = signature(choice)
        value = observe(choice)
        if witness is None:
            for text, target in seen.items():
                meter.charge("witness_tests")
                if signature(text) == key and target != value:
                    witness = [[text, target], [choice, value]]
                    break
        seen[choice] = value

    old = ["n", "W", *[f"C{d}" for d in range(1,7)], "T111", "f2"]
    design = []
    for s in seen:
        sig = signature(s)
        design.append([12, sig[0], *[sig[0]-d//2 for d in sig[1:7]], *sig[-2:]])
    patterns = []
    for span in (0, 4, 5):
        new = supports(span) if span else []
        for row, s in zip(design, seen):
            for pattern in new:
                meter.charge("candidate_literal_visits", 12*pattern.count("1"))
                row.append(motif(s, pattern))
        patterns.extend(new)
        status, weights = solve(design, list(seen.values()), meter)
        attempts.append({"span": span, "columns": len(design[0]), "status": status})
        if weights is None:
            continue
        prediction = [[k, term] for k, term in zip(weights, old) if k]
        feature = [[k, term] for k, term in zip(weights[len(old):], patterns) if k]
        if feature:
            prediction.append([1, "g"])
        return {"submit": {"feature": feature, "prediction": prediction, "witness": witness}}
    return {"stop": "no_fit"}


def main():
    resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    meter = Meter({key: 0 for key in (*LIMITS, "partner_tests", "witness_tests")})
    attempts = []
    def observe(text):
        reply = request({"observe": text})
        if set(reply) != {"population"}:
            raise RuntimeError("unexpected observation response")
        return reply["population"]
    try:
        decision = discover(sys.argv[1], observe, meter, attempts)
    except Limit:
        decision = {"stop": "resource_exhausted"}
    answer = request(decision)
    if "frozen_sha256" not in answer:
        raise RuntimeError("submission was not frozen")
    print(json.dumps({"discovery_work": meter, "fit_attempts": attempts,
                      "maxrss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}))


if __name__ == "__main__":
    main()
