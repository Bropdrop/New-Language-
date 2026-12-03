"""Replay a proposal and its evidence with cell lists. No runner or world imports."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product

from .contract import (EXIT, EXPERIMENT, MAX_EVIDENCE_BYTES, MAX_PROPOSAL_BYTES,
                       Exhausted, Invalid, canonical, emit, keys, load_json, validate)


class Mismatch(ValueError):
    status = "refuted_claim"

    def __init__(self, field, cost):
        super().__init__("evidence disagrees on " + field)
        self.cost = cost


def size_of(tree):
    return 1 + sum(size_of(child) for child in tree[1:] if isinstance(child, list))


def cell_test(node, cells, i):
    op = node[0]
    if op == "cell":
        return cells[(i + node[1]) % len(cells)]
    if op == "bit":
        return node[1]
    a = cell_test(node[1], cells, i)
    if op == "not":
        return 1 - a
    b = cell_test(node[2], cells, i)
    if op == "and":
        return a * b
    if op == "or":
        return max(a, b)
    if op == "xor":
        return int(a != b)
    raise Invalid("unsupported Boolean expression")


def arithmetic(node, n, signature, extension):
    op = node[0]
    if op == "feature":
        return extension
    if op == "int":
        return node[1]
    if op == "W":
        return signature[0]
    if op in ("D", "C"):
        k = abs(node[1]) % n
        if k > n // 2:
            k = n - k
        delta = 0 if k == 0 else signature[k]
        if op == "C":
            return (2 * signature[0] - delta) // 2
        return delta
    if op == "scale":
        return arithmetic(node[2], n, signature, extension) * node[1]
    a = arithmetic(node[1], n, signature, extension)
    b = arithmetic(node[2], n, signature, extension)
    if op == "sub":
        return a - b
    if op == "add":
        return a + b
    raise Invalid("unsupported prediction expression")


def replay(cells, p):
    n = len(cells)
    phi = [sum(cells)]
    for d in range(1, n // 2 + 1):
        shifted = cells[d:] + cells[:d]
        phi.append(sum(a != b for a, b in zip(cells, shifted)))
    f = sum(cell_test(p["feature"][1], cells, i) for i in range(n))
    y_hat = arithmetic(p["prediction"], n, phi, f)
    following = [int(bool(cells[i - 1]) != bool(cells[i] or cells[(i + 1) % n])) for i in range(n)]
    return phi, f, y_hat, following


def describe(cells, phi, f, y_hat, following):
    return {"initial": "".join(map(str, cells)), "phi": phi, "feature": f, "prediction": y_hat,
            "next": "".join(map(str, following)), "target": sum(following)}


def summarize_histograms(buckets):
    rows = []
    ambiguous = correct = total = 0
    for key in sorted(buckets):
        outcomes = buckets[key]
        counts = list(outcomes.values())
        total += sum(counts)
        correct += max(counts)
        ambiguous += len(counts) > 1
        rows.append({"key": list(key), "target_counts": [[y, outcomes[y]] for y in sorted(outcomes)]})
    return {"histograms": rows, "cases": total, "ambiguous": ambiguous,
            "classes": len(rows), "optimal_correct": correct}


def work(lengths, p):
    boolean_nodes = size_of(p["feature"][1])
    arithmetic_nodes = size_of(p["prediction"])
    calls = sum(lengths.values())
    return {"feature_evaluations": calls, "oracle_queries": calls,
            "oracle_cell_updates": sum(n * count for n, count in lengths.items()),
            "pair_comparisons_proxy": sum(count * (n // 2) * n for n, count in lengths.items()),
            "feature_node_visits_proxy": sum(count * (1 + n * boolean_nodes) for n, count in lengths.items()),
            "prediction_node_visits_proxy": calls * arithmetic_nodes}


def census(p):
    sizes = []
    old, extended = defaultdict(Counter), defaultdict(Counter)
    lengths = Counter()
    first = None
    errors = 0
    for n in range(1, 17):
        digest = sha256()
        misses = 0
        for reversed_cells in product((0, 1), repeat=n):
            # First cell varies fastest, matching the stated counterexample order.
            cells = list(reversed(reversed_cells))
            phi, f, prediction, following = replay(cells, p)
            target = sum(following)
            row = ["".join(map(str, cells)), phi, f, prediction, "".join(map(str, following)), target]
            digest.update(canonical(row) + b"\n")
            lengths[n] += 1
            if prediction != target:
                misses += 1
                if first is None:
                    first = describe(cells, phi, f, prediction, following)
            if n == 8:
                old[tuple(phi)][target] += 1
                extended[(*phi, f)][target] += 1
        sizes.append({"n": n, "split": "reserved" if n > 8 else "development",
                      "checked": lengths[n], "failures": misses, "cases_sha256": digest.hexdigest()})
        errors += misses
    splits = {"development": sum(lengths[n] for n in range(1, 9)),
              "reserved": sum(lengths[n] for n in range(9, 17))}
    evaluation = {"by_size": sizes, "split_cases": splits, "checked": sum(lengths.values()),
                  "failures": errors, "first_counterexample": first,
                  "ceiling_n8": {"old": summarize_histograms(old), "extended": summarize_histograms(extended)}}
    return evaluation, lengths


def verify(p, evidence):
    validate(p)
    witness_lengths, lengths = Counter(), Counter()

    def costs():
        return {"witness": work(witness_lengths, p), "exhaustive": work(lengths, p),
                "model_calls": 0, "paid_inference_calls": 0}

    def match(actual, expected, field):
        # JSON distinguishes integers from booleans, unlike Python equality.
        if canonical(actual) != canonical(expected):
            raise Mismatch(field, costs())

    keys(evidence, ("experiment", "proposal", "description_size", "certificate",
                    "status", "evaluation", "cost"))
    match(evidence["experiment"], EXPERIMENT, "experiment")
    match(evidence["proposal"], p, "submitted definition and witness")
    sizes = {"proposal_bytes": len(canonical(p))}
    for field in ("feature", "prediction"):
        sizes[field + "_bytes"] = len(canonical(p[field]))
        sizes[field + "_nodes"] = size_of(p[field])
    match(evidence["description_size"], sizes, "description size")

    observations = []
    claims_true = True
    for row in p["witness"]:
        state = row["initial"]
        if not 1 <= len(state) <= 16 or any(bit not in "01" for bit in state):
            raise Invalid("invalid witness state")
        cells = [int(bit) for bit in state]
        obs = describe(cells, *replay(cells, p))
        observations.append(obs)
        witness_lengths[len(cells)] += 1
        if obs["target"] != row["target"]:
            claims_true = False
    left, right = observations
    checks = {"same_length": len(witness_lengths) == 1, "true_target_claims": claims_true,
              "equal_phi": left["phi"] == right["phi"], "different_targets": left["target"] != right["target"],
              "different_features": left["feature"] != right["feature"]}
    match(evidence["certificate"], {"checks": checks, "observations": observations}, "witness")

    actual = None
    status = "refuted_claim"
    if all(checks.values()):
        actual, lengths = census(p)
        if actual["failures"] == 0:
            status = "verified_finite"
    match(evidence["evaluation"], actual, "exhaustive domain, predictions or histograms")
    replay_cost = costs()
    match(evidence["cost"], replay_cost, "work accounting")
    match(evidence["status"], status, "proposal verdict")
    return {"status": status, "evidence_agrees": True, "witness_checks": checks,
            "replayed_cases": sum(lengths.values()), "prediction_failures": actual["failures"] if actual else None,
            "independent_replay_cost": replay_cost}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proposal", help="original submission, supplied separately from its report")
    parser.add_argument("evidence")
    args = parser.parse_args()
    try:
        p = load_json(args.proposal, MAX_PROPOSAL_BYTES)
        evidence = load_json(args.evidence, MAX_EVIDENCE_BYTES)
        result = verify(p, evidence)
    except Mismatch as exc:
        result = {"status": exc.status, "reason": str(exc), "evidence_agrees": False,
                  "independent_replay_cost": exc.cost}
    except (Invalid, Exhausted) as exc:
        result = {"status": exc.status, "reason": str(exc), "evidence_agrees": False}
    except RecursionError:
        result = {"status": "resource_exhausted", "reason": "evidence nesting exceeds comparison capacity",
                  "evidence_agrees": False}
    emit(result)
    return EXIT[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
