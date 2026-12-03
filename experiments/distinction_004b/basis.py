"""Public geometry only. No table, observations, or simulator are inputs to this planner."""
import json
from pathlib import Path
import sys

from experiments.distinction_004a.public import MOTIFS, RowBasis, measurements

NORMAL = (1, 1, -2, 1, -1, -1, 2)


def necklaces(n):
    """Binary necklaces in lexicographic order; return the word and its least period."""
    bits = [0] * (n + 1)

    def extend(i, period):
        if i > n:
            if n % period == 0:
                yield "".join(map(str, bits[1:])), period
            return
        bits[i] = bits[i - period]
        yield from extend(i + 1, period)
        if bits[i - period] == 0:
            bits[i] = 1
            yield from extend(i + 1, i)

    yield from extend(1, 1)


def length_basis(n, cumulative, pairs):
    references = {}
    local = RowBasis()
    directions = set()
    local_pairs = []
    state_count = 0
    orbit_count = 0
    for state, period in necklaces(n):
        state_count += period
        orbit_count += 1
        key, row = measurements(state)
        features = row[-7:]
        if key not in references:
            references[key] = state, features
            continue
        anchor, origin = references[key]
        delta = tuple(a - b for a, b in zip(features, origin, strict=True))
        if not any(delta) or delta in directions:
            continue
        directions.add(delta)
        if sum(a*b for a,b in zip(delta,NORMAL,strict=True)):
            raise ValueError("f2 hyperplane violated")
        if local.insert(delta):
            pair = dict(a=state, b=anchor, key=key, features_a=features,
                        features_b=origin, contrast=delta)
            local_pairs.append(pair)
            if cumulative.insert(delta):
                pairs.append(pair)
    if state_count != 1 << n:
        raise ValueError("incomplete rotation enumeration")
    return dict(n=n, states=state_count, rotation_classes=orbit_count, fibres=len(references),
                reference_differences=orbit_count-len(references), nonzero_directions=len(directions),
                local_rank=len(local.rows), cumulative_rank=len(cumulative.rows),
                local_pairs=local_pairs, local_reduction_cells_proxy=local.reduction_cells)


def design():
    cumulative = RowBasis()
    pairs, domains = [], []
    for n in range(14, 23):
        domains.append(length_basis(n,cumulative,pairs))
        if len(cumulative.rows)==6:
            break
    endpoints = list(dict.fromkeys(s for pair in pairs for s in (pair["a"],pair["b"])))
    return dict(motifs=MOTIFS, normal=NORMAL, domains=domains, pairs=pairs, endpoints=endpoints,
                cumulative_reduction_cells_proxy=cumulative.reduction_cells, planning_queries=0)


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(design(),indent=2)+"\n")
