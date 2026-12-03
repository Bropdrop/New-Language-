"""Evaluate a JSON proposal using bit-parallel operations on the initial word."""
import argparse
from collections import Counter, defaultdict
from contextlib import nullcontext
from hashlib import sha256

from world import nonlinear_step, parse_state, rotate, spectrum, text_state
from .contract import (EXIT, EXPERIMENT, MAX_PROPOSAL_BYTES, Exhausted, Invalid,
                       canonical, emit, load_json, validate)


def mask(expr, word, n):
    op, *args = expr
    if op == "cell":
        return rotate(word, n, args[0])
    if op == "bit":
        return ((1 << n) - 1) * args[0]
    left = mask(args[0], word, n)
    if op == "not":
        return left ^ ((1 << n) - 1)
    right = mask(args[1], word, n)
    if op == "and":
        return left & right
    if op == "or":
        return left | right
    if op == "xor":
        return left ^ right
    raise Invalid("unknown Boolean operator")


def predict(expr, n, phi, feature):
    op, *args = expr
    if op == "W":
        return phi[0]
    if op == "feature":
        return feature
    if op == "int":
        return args[0]
    if op in ("C", "D"):
        d = args[0] % n
        distance = min(d, n - d)
        mismatch = phi[distance] if distance else 0
        return mismatch if op == "D" else phi[0] - mismatch // 2
    if op == "scale":
        return args[0] * predict(args[1], n, phi, feature)
    left, right = (predict(arg, n, phi, feature) for arg in args)
    if op == "add":
        return left + right
    if op == "sub":
        return left - right
    raise Invalid("unknown arithmetic operator")


def measure(p, word, n):
    phi = spectrum(word, n)
    feature = mask(p["feature"][1], word, n).bit_count()
    prediction = predict(p["prediction"], n, phi, feature)
    return phi, feature, prediction, nonlinear_step(word, n)


def observation(n, word, phi, feature, prediction, future):
    return {"initial": text_state(word, n), "next": text_state(future, n),
            "phi": list(phi), "feature": feature, "prediction": prediction,
            "target": future.bit_count()}


def ceiling(classes):
    return {"classes": len(classes), "ambiguous": sum(len(h) > 1 for h in classes.values()),
            "optimal_correct": sum(max(h.values()) for h in classes.values()),
            "cases": sum(h.total() for h in classes.values()),
            "histograms": [{"key": list(key), "target_counts": sorted(map(list, hist.items()))}
                           for key, hist in sorted(classes.items())]}


def cost(size, batches):
    # (ring length, observations actually made). The bit engine evaluates a
    # whole column at once; these are portable semantic operation counts.
    cases = sum(k for n, k in batches)
    cells = sum(n * k for n, k in batches)
    return {"oracle_queries": cases, "oracle_cell_updates": cells,
            "pair_comparisons_proxy": sum(n * (n // 2) * k for n, k in batches),
            "feature_evaluations": cases,
            "feature_node_visits_proxy": cells * (size["feature_nodes"] - 1) + cases,
            "prediction_node_visits_proxy": cases * size["prediction_nodes"]}


def evaluate_domain(p, case_file):
    batches = []
    by_size = []
    first_failure = None
    old, extended = defaultdict(Counter), defaultdict(Counter)
    totals = Counter()
    for n in range(1, 17):
        digest = sha256()
        checked = failures = 0
        split = "development" if n <= 8 else "reserved"
        for word in range(1 << n):
            phi, f, prediction, future = measure(p, word, n)
            y = future.bit_count()
            row = [text_state(word, n), phi, f, prediction, text_state(future, n), y]
            line = canonical(row) + b"\n"
            digest.update(line)
            if case_file is not None:
                case_file.write(line)
            checked += 1
            if prediction != y:
                failures += 1
                if first_failure is None:
                    first_failure = observation(n, word, phi, f, prediction, future)
            if n == 8:
                old[phi][y] += 1
                extended[phi + (f,)][y] += 1
        batches.append((n, checked))
        totals[split] += checked
        by_size.append({"n": n, "split": split, "checked": checked,
                        "failures": failures, "cases_sha256": digest.hexdigest()})
    evaluation = {"by_size": by_size, "split_cases": dict(totals),
                  "checked": totals.total(), "failures": sum(r["failures"] for r in by_size),
                  "first_counterexample": first_failure,
                  "ceiling_n8": {"old": ceiling(old), "extended": ceiling(extended)}}
    return evaluation, batches


def run(p, case_file=None):
    size = validate(p)
    states = []
    witness_batches = []
    for row in p["witness"]:
        n = len(row["initial"])
        word = parse_state(row["initial"])
        states.append(observation(n, word, *measure(p, word, n)))
        witness_batches.append((n, 1))
    a, b = states
    checks = {"same_length": len(a["initial"]) == len(b["initial"]),
              "equal_phi": a["phi"] == b["phi"], "different_targets": a["target"] != b["target"],
              "different_features": a["feature"] != b["feature"],
              "true_target_claims": all(s["target"] == r["target"] for s, r in zip(states, p["witness"]))}
    batches = []
    report = {"experiment": EXPERIMENT, "proposal": p, "description_size": size,
              "certificate": {"observations": states, "checks": checks},
              "status": "refuted_claim", "evaluation": None}
    if all(checks.values()):
        report["evaluation"], batches = evaluate_domain(p, case_file)
        if report["evaluation"]["failures"] == 0:
            report["status"] = "verified_finite"
    report["cost"] = {"witness": cost(size, witness_batches), "exhaustive": cost(size, batches),
                      "model_calls": 0, "paid_inference_calls": 0}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proposal")
    parser.add_argument("--cases", help="write the exhaustive JSONL observations to a new file")
    args = parser.parse_args()
    try:
        proposal = load_json(args.proposal, MAX_PROPOSAL_BYTES)
        stream = open(args.cases, "xb") if args.cases else nullcontext()
        with stream as case_file:
            result = run(proposal, case_file)
    except (Invalid, Exhausted) as exc:
        result = {"status": exc.status, "reason": str(exc)}
    emit(result)
    return EXIT[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
