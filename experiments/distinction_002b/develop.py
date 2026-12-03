"""Bounded witness search and signed-motif derivation on development data only."""
import argparse
from collections import Counter
from pathlib import Path

from world import evolve, text_state
from .calibrate import multilinear
from .contract import Exhausted, VERSION, canonical, save, seal, validate
from .run import certificate, evaluate, starting


def search(horizon):
    visits, cells, pairs = 0, 0, 0
    scanned = []
    witness = None
    for n in range(1, 13):
        first = {}
        for word in range(1 << n):
            key = starting(word, n)
            target = evolve(word, n, horizon, nonlinear=True).bit_count()
            visits += 1
            cells += n
            pairs += n * (n // 2)
            previous, old_target = first.setdefault(key, (word, target))
            if target != old_target:
                witness = [{"initial": text_state(w, n), "target": y}
                           for w, y in ((previous, old_target), (word, target))]
                break
        scanned.append(word + 1)
        if witness:
            break
    return {"horizon": horizon, "scanned_by_length": scanned, "witness": witness,
            "status": "obstruction" if witness else "domain_exhausted",
            "work": {"oracle_queries": visits, "oracle_cell_updates": cells * horizon,
                     "pair_comparisons_proxy": pairs, "T111_reads_proxy": cells * 3}}


def local_table(h):
    table = []
    for mask in range(1 << (2*h + 1)):
        cells = [(mask >> j) & 1 for j in range(2*h + 1)]
        for _ in range(h):
            cells = [a ^ (b | c) for a, b, c in zip(cells, cells[1:], cells[2:])]
        table.append(cells[0])
    return table


def old_symbol(positions):
    if not positions:
        return "n"
    if len(positions) == 1:
        return "W"
    if len(positions) == 2:
        return f"C{max(positions) - min(positions)}"
    return "T111"


def derive(table, width, polarity):
    coefficients = multilinear([table[m ^ polarity] for m in range(len(table))])
    old, residual = Counter(), Counter()
    for mask, weight in enumerate(coefficients):
        if weight == 0:
            continue
        support = [j for j in range(width) if mask & (1 << j)]
        zeros = [j for j in support if polarity & (1 << j)]
        ones = [j for j in support if j not in zeros]
        if len(support) <= 2 or (len(support) == 3 and max(support) - min(support) == 2):
            # Expand complemented factors. Every resulting count belongs to R1.
            for subset in range(1 << len(zeros)):
                extra = [j for i, j in enumerate(zeros) if subset & (1 << i)]
                old[old_symbol(ones + extra)] += weight * (-1)**len(extra)
        else:
            motif = "".join("0" if j in zeros else "1" if j in ones else "?"
                            for j in range(min(support), max(support) + 1))
            residual[motif] += weight
    feature = [[v, k] for k, v in sorted(residual.items()) if v]
    prediction = [[v, k] for k, v in sorted(old.items()) if v] + [[1, "f2"]]
    rank = [len(feature), sum(len(s.replace("?", "")) for _, s in feature), len(prediction)-1, polarity]
    return {"polarity": polarity, "rank": rank, "feature": feature, "prediction": prediction}


def baseline(h):
    def unroll(offset, ticks):
        if not ticks:
            return ["cell", offset]
        left, centre, right = [unroll(offset+j, ticks-1) for j in (-1, 0, 1)]
        return ["xor", left, ["or", centre, right]]
    expr = ["count", unroll(0, h)]
    return {"expression": expr, "canonical_bytes": len(canonical(expr)),
            "unshared_cell_reads_per_position": 3**h, "simulation_rule_calls_per_position": h}


def develop(directory):
    attempts = []
    for h in (2, 3):
        attempt = search(h)
        attempts.append(attempt)
        if attempt["witness"]:
            break
    record = {"search": attempts, "model_calls": 0, "paid_inference_calls": 0}
    if not attempt["witness"]:
        save(directory, "development.json", {**record, "status": "domain_exhausted"})
        return False
    width = 2*h + 1
    table = local_table(h)
    candidates = [derive(table, width, polarity) for polarity in range(len(table))]
    best = min(candidates, key=lambda c: c["rank"])
    for c in candidates:
        c["selection"] = "selected" if c is best else "ranked_behind_selected"
    save(directory, "candidates.json", candidates)
    p = {"version": VERSION, "horizon": h,
         "origin": "Integer multilinear derivation and deterministic polarity ranking during DISTINCTION-002B",
         "feature": best["feature"], "prediction": best["prediction"], "witness": attempt["witness"]}
    save(directory, "proposal.json", p)
    record.update({"selected_polarity": best["polarity"], "baseline": baseline(h),
                   "derivation_work": {"local_table_rows": len(table),
                                       "local_rule_calls": len(table)*h*h,
                                       "polarity_candidates": len(candidates),
                                       "coefficient_subtractions": len(candidates)*width*(len(table)//2)}})
    try:
        record["description_size"] = validate(p)
    except Exhausted as exc:
        save(directory, "development.json", {**record, "status": exc.status, "reason": str(exc)})
        return False
    record["certificate"] = certificate(p)
    if record["certificate"]["passed"]:
        record["evaluation"] = evaluate(p, range(1, 13))
        record["status"] = record["evaluation"]["status"]
    else:
        record["status"] = "refuted_claim"
    save(directory, "development.json", record)
    if record["status"] == "verified_finite":
        save(directory, "freeze.json", seal(directory))
        return True
    return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    raise SystemExit(not develop(parser.parse_args().directory))
