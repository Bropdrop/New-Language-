"""Independent evaluator. No import from the 003D planner, investigator, oracle or predictor."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from math import gcd
from pathlib import Path
import struct

from experiments.distinction_003c.verify import direct_values, histogram, measurements

HERE = Path(__file__).resolve().parent
COLUMNS = ["n","W","C1","C2","C3","T111","M(11?1)","M(1?11)","M(1111)"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def elimination(matrix):
    """Independent fraction-free row operations. Return rank and square determinant."""
    rows = [list(row) for row in matrix]
    rank = 0
    scale = Fraction(1)
    for j in range(len(rows[0])):
        i = next((k for k in range(rank, len(rows)) if rows[k][j]), None)
        if i is None:
            continue
        if i != rank:
            rows[i], rows[rank] = rows[rank], rows[i]
            scale *= -1
        pivot = rows[rank][j]
        for k in range(rank+1, len(rows)):
            factor = rows[k][j]
            if factor:
                row = [pivot*x-factor*y for x,y in zip(rows[k], rows[rank])]
                divisor = gcd(*row) or 1
                rows[k] = [v//divisor for v in row]
                scale *= Fraction(divisor, pivot)
        rank += 1
    determinant = None
    if len(rows) == len(rows[0]):
        if rank == len(rows):
            for i, row in enumerate(rows):
                scale *= row[i]
            require(scale.denominator == 1, "non-integer determinant")
            determinant = int(scale)
        else:
            determinant = 0
    return rank, determinant


def check_plan(plan):
    archive = json.loads((HERE.parent/"distinction_003c/evidence/bases.json").read_text())
    domain = next(d for d in archive["domains"] if d["n"] == 14)
    states = [p[side]["state"] for p in domain["basis"] for side in ("a","b")]
    rows = [direct_values(s) for s in states]
    delta = []
    for i in (0,2,4):
        r, f = measurements(states[i])
        t, g = measurements(states[i+1])
        require(r == t, "unequal full-R2 pair")
        delta.append([x-y for x,y in zip(f,g)])
    require(elimination(rows)[0] == 6, "six original rows must be independent")
    scan = []
    for i in range(1 << 14):
        s = format(i, "014b")
        if s in states:
            continue
        row = direct_values(s)
        rank, _ = elimination(rows + [row])
        added = rank > len(rows)
        scan.append(dict(state=s, added=added, rank_after=rank))
        if added:
            rows.append(row)
            states.append(s)
        if rank == 9:
            break
    require(rank == 9, "incomplete public design")
    old = [rows[i][:6] for i in (1,3,5,6,7,8)]
    expected = dict(columns=COLUMNS, states=states, rows=list(map(list, rows)),
                    augmentation_scan=scan, candidate_states_rank_tested=6+len(scan),
                    solver_matrix_orders=[3,6], diagnostic_determinant=elimination(delta)[1],
                    old_term_determinant=elimination(old)[1], full_determinant=elimination(rows)[1],
                    planning_label_queries=0, inherited_length14_planning=domain["work"])
    require(plan == expected, "public plan differs from independent reconstruction")
    costs = dict(new_rank_test_states=6+len(scan), retained_seed_states=6,
                 augmentation_states_scanned=len(scan), accepted_augmentations=sum(t["added"] for t in scan),
                 planning_disclosures=0, public_factorizations_in_planner=[3,6,9],
                 inherited_003c_length14_states=domain["work"]["states"])
    return states, costs


SHAPES = [(), (0,), (0,1), (0,2), (0,3), (0,1,2), (0,1,3), (0,2,3), (0,1,2,3)]
PROPER_SUBSETS = [[u for u in range(mask) if u & mask == u] for mask in range(16)]


def shape_index(mask):
    bits = [j for j in range(4) if (mask >> j) & 1]
    return SHAPES.index(tuple(j-bits[0] for j in bits))


INDICES = [shape_index(m) for m in range(16)]


def canonical(table):
    # Interpolate in increasing support-mask order. Each proper subset is already known.
    local = []
    grouped = [0]*9
    for mask, subsets in enumerate(PROPER_SUBSETS):
        c = ((table >> mask) & 1) - sum(local[u] for u in subsets)
        local.append(c)
        grouped[INDICES[mask]] += c
    return tuple(grouped)


def check_submission(labels, witness, weights, expected_labels, truth):
    require(labels == expected_labels, "false population disclosure")
    first = next((i+1 for i in range(3) if labels[2*i] != labels[2*i+1]), 0)
    require(witness == first, "false diagnosis")
    require(bool(first) == any(truth[6:]), "diagnosis disagrees with all-length criterion")
    require(weights[6:] == truth[6:], "incorrect contrast coefficients")
    require(weights[:6] == truth[:6], "incorrect old coefficients")


def evaluation_states():
    return ["".join(bits) for n in range(1,7) for bits in product("01", repeat=n)] + [
        "101100010110001","0010111001011011"]


def check_forecasts(actual, expected, table):
    if actual != expected:
        index = next(i for i,(a,b) in enumerate(zip(actual,expected)) if a!=b)
        raise ValueError(f"incorrect held-out prediction for table {table}, state {evaluation_states()[index]}")


def verify(directory, forecasts):
    plan_file = directory/"plan.json"
    states, planning_costs = check_plan(json.loads(plan_file.read_text()))
    raw = (directory/"submissions.bin").read_bytes()
    seal = json.loads((directory/"freeze.json").read_text())
    require(seal == json.loads((HERE/"evidence/freeze.json").read_text()), "changed frozen commitment")
    require(len(raw) == 65536*19 and seal["records_sha256"] == sha256(raw).hexdigest(),
            "changed frozen submissions or missing cases")
    require(seal["plan_sha256"] == sha256(plan_file.read_bytes()).hexdigest(), "changed plan")
    require(seal["learner_sha256"] == sha256((HERE/"learner.py").read_bytes()).hexdigest(), "changed learner")
    tests = evaluation_states()
    require(len(tests) == 128 and len(set(tests)) == 128 and not set(tests).intersection(states),
            "held-out scope")
    windows = [[(i,count) for i,count in enumerate(histogram(s)) if count] for s in states+tests]
    predictions = forecasts.read_bytes()
    require(len(predictions) == 65536*len(tests), "missing held-out forecasts")
    witnesses = Counter()
    distinct = set()
    first_by_prefix = {}
    ambiguous = None
    for table, record in enumerate(struct.iter_unpack("!9BB9b", raw)):
        labels, witness, weights = record[:9], record[9], record[10:]
        bits = [(table >> u) & 1 for u in range(16)]
        targets = [sum(bits[u]*k for u,k in h) for h in windows]
        truth = canonical(table)
        check_submission(labels,witness,weights,tuple(targets[:9]),truth)
        witnesses[witness] += 1
        distinct.add(weights)
        start = table*len(tests)
        check_forecasts(predictions[start:start+len(tests)], bytes(targets[9:]), table)
        if ambiguous is None:
            other, other_weights = first_by_prefix.setdefault(labels[:8], (table,weights))
            if other_weights != weights:
                require(raw[19*other+8] != labels[8], "distinct vectors on identical full-rank labels")
                ambiguous = dict(tables=[other,table], equal_first_eight=labels[:8], state=states[8],
                                 different_labels=[raw[19*other+8],labels[8]])
    require(ambiguous is not None, "missing eight-label ambiguity control")
    return dict(diagnosis=dict(witnessed=sum(witnesses[i] for i in (1,2,3)),old_sufficient=witnesses[0],
                               first_witness_by_pair=[witnesses[i] for i in (1,2,3)]),
                identification=dict(tables=65536,exact_theta=65536,exact_full_vectors=65536,
                                    distinct_population_predictors=len(distinct),wrong_grouped_coefficients=0,
                                    eight_labels_insufficient_example=ambiguous),
                certification=dict(disclosures_recomputed=9*65536, independent_table_expansions=65536,
                                   all_length_basis="003C cyclic identity and exact equality of all nine coefficients",
                                   ring_sizes=[1,2,3,4,5,6,15,16], states_per_table=len(tests),
                                   direct_held_out_predictions=len(predictions),prediction_errors=0,
                                   held_out_cell_updates_equivalent=65536*sum(map(len,tests)),
                                   held_out_predictions_sha256=sha256(predictions).hexdigest()),
                planning=planning_costs,
                investigator=dict(population_observations_per_table=9,diagnosis_prefix=6,
                                  additional_observations=3,worlds=65536,disclosures=9*65536,
                                  old_residual_products_per_world=18,inverse_matrix_products_per_world=45),
                experimental_model_calls=0,paid_inference_calls=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence",type=Path)
    parser.add_argument("forecasts",type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.evidence,args.forecasts),indent=2))
