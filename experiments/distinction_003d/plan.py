"""Extend the published label-free 003C endpoints with the first independent public rows."""
import argparse
import json
from pathlib import Path

from experiments.distinction_003c.basis import insert, measure
from .learner import ExactSystem, Learner

HERE = Path(__file__).resolve().parent


def public_row(state):
    n = len(state)
    r, f = measure(int(state, 2), n)
    return (n, r[0], *(r[0]-d//2 for d in r[1:4]), r[-2], *f)


def plan():
    cert = json.loads((HERE.parent/"distinction_003c/evidence/bases.json").read_text())
    domain = next(d for d in cert["domains"] if d["n"] == 14)
    states = [p[side]["state"] for p in domain["basis"] for side in ("a", "b")]
    reduced = {}
    trials = []
    for s in states:
        if not insert(public_row(s), reduced):
            raise ValueError("published endpoints are dependent")
    for i in range(1 << 14):
        s = format(i, "014b")
        if s in states:
            continue
        added = insert(public_row(s), reduced)
        trials.append({"state": s, "added": added, "rank_after": len(reduced)})
        if added:
            states.append(s)
        if len(reduced) == 9:
            break
    rows = [public_row(s) for s in states]
    learner = Learner(states)
    return {"columns": ["n","W","C1","C2","C3","T111","M(11?1)","M(1?11)","M(1111)"],
            "states": states, "rows": rows, "augmentation_scan": trials,
            "candidate_states_rank_tested": 6+len(trials), "solver_matrix_orders": [3, 6],
            "diagnostic_determinant": learner.new_terms.determinant,
            "old_term_determinant": learner.old_terms.determinant,
            "full_determinant": ExactSystem(rows).determinant, "planning_label_queries": 0,
            "inherited_length14_planning": domain["work"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.parse_args().output.write_text(json.dumps(plan(), indent=2)+"\n")
