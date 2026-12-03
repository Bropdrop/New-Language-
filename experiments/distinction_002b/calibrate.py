"""Expand local truth tables on the Boolean cube over the integers."""
from hashlib import sha256
from experiments.distinction_002a.contract import canonical, emit
from world import rotate


def multilinear(table):
    coefficients = list(table)
    bit = 1
    while bit < len(table):
        for mask in range(len(table)):
            if mask & bit:
                coefficients[mask] -= coefficients[mask ^ bit]
        bit <<= 1
    return coefficients


def calibration():
    coefficients = []
    for rule in range(256):
        q = multilinear([(rule >> m) & 1 for m in range(8)])
        coefficients.append([q[0], q[1] + q[2] + q[4], q[3] + q[6], q[5], q[7]])
    failures = 0
    for word in range(256):
        left, right = rotate(word, 8, -1), rotate(word, 8, 1)
        measures = [8, word.bit_count(), (word & right).bit_count(),
                    (left & right).bit_count(), (left & word & right).bit_count()]
        local = [((left >> i) & 1) + 2 * ((word >> i) & 1) + 4 * ((right >> i) & 1)
                 for i in range(8)]
        for rule, row in enumerate(coefficients):
            actual = sum((rule >> m) & 1 for m in local)
            failures += actual != sum(c * x for c, x in zip(row, measures))
    return {"rules": 256, "ring_length": 8, "states_per_rule": 256, "checked": 65536,
            "oracle_cell_outputs": 524288, "coefficient_order": ["n", "W", "C1", "C2", "T111"],
            "coefficient_rows_sha256": sha256(canonical(coefficients)).hexdigest(),
            "failures": failures, "model_calls": 0, "paid_inference_calls": 0}


if __name__ == "__main__":
    result = calibration()
    emit(result)
    raise SystemExit(bool(result["failures"]))
