"""Construct a two-stage schedule without access to world definitions or labels."""
from collections import Counter
import json
from pathlib import Path
import sys

from .public import MOTIFS, OLD, RowBasis, measurements


def design():
    references, rows, pairs = {}, {}, []
    contrasts, full = RowBasis(), RowBasis()
    directions = Counter()
    for i in range(1 << 14):
        state = format(i, "014b")
        key, row = measurements(state)
        rows[state] = row
        if key not in references:
            references[key] = state
            continue
        ref = references[key]
        v = tuple(x-y for x,y in zip(row[len(OLD):], rows[ref][len(OLD):]))
        if v not in directions and any(v) and contrasts.insert(v):
            pairs.append({"a":state, "b":ref, "key":key, "contrast":v})
        directions[v] += 1
    diagnostic = list(dict.fromkeys(p[side] for p in pairs for side in ("a","b")))
    for state in diagnostic:
        full.insert(rows[state])
    prefix_rank = len(full.rows)
    completion, scanned = [], 0
    for state,row in rows.items():
        if state in diagnostic:
            continue
        scanned += 1
        if full.insert(row):
            completion.append(state)
        if len(full.rows) == len(OLD)+len(MOTIFS):
            break
    if len(diagnostic)+len(completion) > 32:
        raise ValueError("query cap exceeded")
    return dict(old=OLD, motifs=MOTIFS, pairs=pairs, diagnostic=diagnostic, completion=completion,
                contrast_rank=len(contrasts.rows), prefix_design_rank=prefix_rank, design_rank=len(full.rows),
                work=dict(measured_states=len(rows), full_key_fibres=len(references),
                          reference_differences=sum(directions.values()),
                          nonzero_direction_tests=sum(any(v) for v in directions),
                          design_candidates_after_prefix=scanned, motif_counts=7*len(rows),
                          reduction_cells_proxy=contrasts.reduction_cells+full.reduction_cells,
                          target_disclosures=0))


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(design(),indent=2)+"\n")
