"""Bit-packed proposal evaluation. Only a frozen proposal enters the reserved pass."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256

from world import nonlinear_step, parse_state, rotate, spectrum, text_state
from .contract import Exhausted, Invalid, canonical, frozen, save, validate
from experiments.distinction_002a.contract import emit


def starting(word, n):
    return spectrum(word, n), (word & rotate(word, n, 1) & rotate(word, n, 2)).bit_count()


def motif_count(pattern, word, n):
    selected = (1 << n) - 1
    for j, char in enumerate(pattern):
        if char != "?":
            shifted = rotate(word, n, j)
            selected &= shifted if char == "1" else ~shifted
    return selected.bit_count()


def prediction(terms, n, phi, triple, feature):
    values = {"one": 1, "n": n, "W": phi[0], "T111": triple, "f2": feature}
    value = 0
    for weight, symbol in terms:
        if symbol not in values:
            d = int(symbol[1:]) % n
            k = min(d, n - d)
            mismatch = phi[k] if k else 0
            values[symbol] = mismatch if symbol[0] == "D" else phi[0] - mismatch // 2
        value += weight * values[symbol]
    return value


def observe(p, word, n):
    phi, triple = starting(word, n)
    feature = sum(k * motif_count(s, word, n) for k, s in p["feature"])
    predicted = prediction(p["prediction"], n, phi, triple, feature)
    state = word
    path = [text_state(state, n)]
    for _ in range(p["horizon"]):
        state = nonlinear_step(state, n)
        path.append(text_state(state, n))
    return {"path": path, "phi": list(phi), "T111": triple, "f2": feature,
            "prediction": predicted, "target": state.bit_count()}


def work(p, n, count):
    cells = n * count
    literals = sum(sum(c != "?" for c in s) for _, s in p["feature"])
    return {"oracle_queries": count, "oracle_cell_updates": cells * p["horizon"],
            "pair_comparisons_proxy": cells * (n // 2), "T111_reads_proxy": 3 * cells,
            "feature_evaluations": count, "feature_literal_reads_proxy": cells * literals,
            "prediction_terms_proxy": count * len(p["prediction"])}


def certificate(p):
    validate(p)
    rows = [observe(p, parse_state(w["initial"]), len(w["initial"])) for w in p["witness"]]
    a, b = rows
    checks = {"equal_length": len(a["path"][0]) == len(b["path"][0]),
              "equal_R1": (a["phi"], a["T111"]) == (b["phi"], b["T111"]),
              "different_targets": a["target"] != b["target"], "different_f2": a["f2"] != b["f2"],
              "accurate_targets": all(w["target"] == row["target"] for w, row in zip(p["witness"], rows))}
    cost = Counter()
    for w in p["witness"]:
        cost.update(work(p, len(w["initial"]), 1))
    return {"observations": rows, "checks": checks, "passed": all(checks.values()), "work": dict(cost)}


def summarize(buckets, full):
    summary = {"classes": len(buckets), "ambiguous": sum(len(h) > 1 for h in buckets.values()),
               "optimal_correct": sum(max(h.values()) for h in buckets.values())}
    if full:
        summary["histograms"] = [[list(key), sorted(map(list, hist.items()))]
                                 for key, hist in sorted(buckets.items())]
    return summary


def evaluate(p, lengths):
    validate(p)
    sizes = []
    cost = Counter()
    first = None
    for n in lengths:
        buckets = {name: defaultdict(Counter) for name in ("Phi", "R1", "R2")}
        checked = failures = 0
        digest = sha256()
        for word in range(2**n):
            row = observe(p, word, n)
            digest.update(canonical(row) + b"\n")
            target = row["target"]
            phi = tuple(row["phi"])
            r1 = phi + (row["T111"],)
            for name, key in (("Phi", phi), ("R1", r1), ("R2", r1 + (row["f2"],))):
                buckets[name][key][target] += 1
            checked += 1
            if row["prediction"] != target:
                failures += 1
                if first is None:
                    first = row
        ceilings = {name: summarize(group, n == len(p["witness"][0]["initial"])) for name, group in buckets.items()}
        sizes.append({"n": n, "checked": checked, "failures": failures,
                      "rows_sha256": digest.hexdigest(), "ceilings": ceilings})
        cost.update(work(p, n, checked))
    return {"status": "verified_finite" if first is None else "refuted_claim", "by_size": sizes,
            "checked": sum(r["checked"] for r in sizes), "failures": sum(r["failures"] for r in sizes),
            "first_counterexample": first, "work": dict(cost), "model_calls": 0, "paid_inference_calls": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory")
    directory = parser.parse_args().directory
    try:
        result = evaluate(frozen(directory), range(13, 17))
    except (Invalid, Exhausted) as exc:
        emit({"status": exc.status, "reason": str(exc)})
        raise SystemExit(4 if isinstance(exc, Exhausted) else 2)

    save(directory, "reserved.json", result)
    raise SystemExit(0 if result["status"] == "verified_finite" else 3)
