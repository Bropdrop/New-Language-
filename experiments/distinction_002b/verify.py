"""Independent replay with cell-list dynamics and overlapping string-pattern counts."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import re

from .contract import Exhausted, Invalid, canonical, frozen, read, validate
from .verify_algebra import (Refuted, check_calibration, check_candidates, cyclic_identity,
                             match, simulation_baseline)
from experiments.distinction_002a.contract import emit


def states(n):
    for word in range(2**n):
        yield format(word, f"0{n}b")[::-1]


def signature(x):
    n = len(x)
    phi = [sum(x)]
    for d in range(1, n//2 + 1):
        phi.append(sum(a != b for a, b in zip(x, x[d:] + x[:d])))
    triple = sum(x[i-1] * x[i] * x[(i+1) % n] for i in range(n))
    return phi, triple


def trajectory(x, h):
    path = ["".join(map(str, x))]
    for _ in range(h):
        x = [int(x[i-1] != max(x[i], x[(i+1) % len(x)])) for i in range(len(x))]
        path.append("".join(map(str, x)))
    return path


def compile_feature(terms):
    return [(weight, len(s), re.compile("(?=" + s.replace("?", "[01]") + ")")) for weight, s in terms]


def measure(text, patterns):
    total = 0
    for weight, width, pattern in patterns:
        extended = (text * width)[:len(text) + width - 1]
        total += weight * sum(1 for _ in pattern.finditer(extended))
    return total


def observe(p, text, patterns):
    n = len(text)
    if not 1 <= n <= 16 or any(c not in "01" for c in text):
        raise Invalid("bad replay state")
    cells = list(map(int, text))
    phi, triple = signature(cells)
    f = measure(text, patterns)
    sources = {"W": phi[0], "f2": f, "T111": triple, "n": n, "one": 1}
    predicted = 0
    for c, term in p["prediction"]:
        if term[0] in "DC":
            j = int(term[1:]) % n
            d = j if j <= n//2 else n-j
            delta = phi[d] if d else 0
            value = delta if term.startswith("D") else (2*phi[0]-delta)//2
        else:
            value = sources[term]
        predicted += c * value
    path = trajectory(cells, p["horizon"])
    return {"path": path, "phi": phi, "T111": triple, "f2": f,
            "target": path[-1].count("1"), "prediction": predicted}


def cost(p, visits):
    queries = sum(visits.values())
    positions = sum(n*k for n, k in visits.items())
    literals = sum(len(s) - s.count("?") for _, s in p["feature"])
    return {"oracle_queries": queries, "oracle_cell_updates": positions*p["horizon"],
            "T111_reads_proxy": positions*3,
            "pair_comparisons_proxy": sum((n//2)*n*k for n, k in visits.items()),
            "feature_evaluations": queries, "feature_literal_reads_proxy": positions*literals,
            "prediction_terms_proxy": queries*len(p["prediction"])}


def check_certificate(p):
    validate(p)
    patterns = compile_feature(p["feature"])
    rows = [observe(p, w["initial"], patterns) for w in p["witness"]]
    lengths = Counter(len(r["path"][0]) for r in rows)
    a, b = rows
    checks = {"equal_length": len(lengths) == 1, "equal_R1": a["phi"] == b["phi"] and a["T111"] == b["T111"],
              "accurate_targets": [r["target"] for r in rows] == [w["target"] for w in p["witness"]],
              "different_targets": a["target"] != b["target"], "different_f2": a["f2"] != b["f2"]}
    return {"observations": rows, "checks": checks, "passed": all(checks.values()), "work": cost(p, lengths)}


def check_search(h):
    lengths = Counter()
    witness = None
    for n in range(1, 13):
        seen = {}
        for text in states(n):
            cells = list(map(int, text))
            phi, triple = signature(cells)
            key = (*phi, triple)
            row = {"initial": text, "target": trajectory(cells, h)[-1].count("1")}
            lengths[n] += 1
            if key in seen and seen[key]["target"] != row["target"]:
                witness = [seen[key], row]
                break
            if key not in seen:
                seen[key] = row
        if witness:
            break
    proxy = cost({"horizon": h, "feature": [], "prediction": []}, lengths)
    return {"horizon": h, "scanned_by_length": list(lengths.values()), "witness": witness,
            "status": "obstruction" if witness else "domain_exhausted",
            "work": {k: proxy[k] for k in ("oracle_queries", "oracle_cell_updates",
                                           "pair_comparisons_proxy", "T111_reads_proxy")}}


def check_evaluation(p, report, domain):
    validate(p)
    match([r["n"] for r in report["by_size"]], list(domain), "evaluation lengths")
    patterns = compile_feature(p["feature"])
    lengths = Counter()
    total_failures = 0
    first = None
    sizes = []
    for n in domain:
        digest = sha256()
        hist = [defaultdict(Counter) for _ in range(3)]
        misses = 0
        for text in states(n):
            row = observe(p, text, patterns)
            digest.update(canonical(row) + b"\n")
            lengths[n] += 1
            key = list(row["phi"])
            for i, addition in enumerate(([], [row["T111"]], [row["f2"]])):
                key.extend(addition)
                hist[i][tuple(key)][row["target"]] += 1
            if row["target"] != row["prediction"]:
                misses += 1
                if first is None:
                    first = row
        ceilings = {}
        for label, groups in zip(("Phi", "R1", "R2"), hist):
            result = {"classes": len(groups), "optimal_correct": sum(max(g.values()) for g in groups.values()),
                      "ambiguous": sum(len(g) != 1 for g in groups.values())}
            if n == len(p["witness"][0]["initial"]):
                result["histograms"] = [[list(k), [[y, g[y]] for y in sorted(g)]] for k, g in sorted(groups.items())]
            ceilings[label] = result
        sizes.append({"n": n, "checked": lengths[n], "failures": misses,
                      "rows_sha256": digest.hexdigest(), "ceilings": ceilings})
        total_failures += misses
    result = {"status": "refuted_claim" if total_failures else "verified_finite", "checked": sum(lengths.values()),
              "failures": total_failures, "by_size": sizes, "first_counterexample": first,
              "work": cost(p, lengths), "model_calls": 0, "paid_inference_calls": 0}
    match(report, result, "observations, ceilings, verdict or work")
    return result


def verify(directory):
    p = frozen(directory)
    calibration = check_calibration()
    match(read(directory, "calibration.json"), calibration, "three-cell calibration")
    match(calibration["failures"], 0, "calibration failures")
    search = []
    for h in (2, 3):
        search.append(check_search(h))
        if search[-1]["witness"]:
            break
    match(p["horizon"], h, "selected horizon")
    match(p["witness"], search[-1]["witness"], "first development obstruction")
    candidates = read(directory, "candidates.json")
    winner = check_candidates(h, candidates)
    for field in ("feature", "prediction"):
        match(p[field], winner[field], field + " selected by rank")

    cert = check_certificate(p)
    match(cert["passed"], True, "actual R1 collision and f2 separation")
    dev = read(directory, "development.json")
    evaluated = check_evaluation(p, dev["evaluation"], range(1, 13))
    N = 2**(2*h+1)
    sizes = {"feature_bytes": len(canonical(p["feature"])), "feature_terms": len(p["feature"]),
             "feature_literals": sum(s.count("1")+s.count("0") for _, s in p["feature"]),
             "prediction_bytes": len(canonical(p["prediction"])), "prediction_terms": len(p["prediction"]),
             "submission_bytes": len(canonical(p))}
    match(dev, {"search": search, "model_calls": 0, "paid_inference_calls": 0,
                "selected_polarity": winner["polarity"], "description_size": sizes,
                "baseline": simulation_baseline(h), "certificate": cert,
                "status": evaluated["status"], "evaluation": evaluated,
                "derivation_work": {"local_table_rows": N, "polarity_candidates": len(candidates),
                                    "local_rule_calls": N*sum(range(1, 2*h, 2)),
                                    "coefficient_subtractions": N*(2*h+1)*(N//2)}}, "development record")
    reserved = check_evaluation(p, read(directory, "reserved.json"), range(13, 17))
    identity = cyclic_identity(p)
    candidate_sizes = [{"polarity": c["polarity"], "feature_bytes": len(canonical(c["feature"])),
                        "prediction_bytes": len(canonical(c["prediction"]))} for c in candidates]
    return {"status": "refuted_claim" if evaluated["failures"] or reserved["failures"] else "verified_finite",
            "calibration_cases": calibration["checked"], "algebraic_candidates": len(candidates),
            "candidate_description_sizes": candidate_sizes, "cyclic_identity": identity,
            "algebra_replay_work": {"calibration_oracle_cell_outputs": calibration["oracle_cell_outputs"],
                                    "candidate_local_rule_calls": N*h*h,
                                    "interpolation_subset_summands": N*3**(2*h+1),
                                    "identity_local_rule_calls": N*h*h},
            "development_cases": evaluated["checked"], "reserved_cases": reserved["checked"],
            "prediction_failures": evaluated["failures"] + reserved["failures"],
            "replay_work": {"search": [row["work"] for row in search], "witness": cert["work"],
                            "development": evaluated["work"], "reserved": reserved["work"]},
            "model_calls": 0, "paid_inference_calls": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory")
    directory = parser.parse_args().directory
    try:
        result = verify(directory)
    except (Invalid, Exhausted, Refuted) as exc:
        result = {"status": exc.status, "reason": str(exc)}
    except (KeyError, TypeError, IndexError) as exc:
        result = {"status": "invalid_input", "reason": "malformed evidence: " + str(exc)}
    emit(result)
    raise SystemExit({"verified_finite": 0, "invalid_input": 2, "refuted_claim": 3,
                      "resource_exhausted": 4}[result["status"]])
