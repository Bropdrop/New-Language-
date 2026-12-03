"""Extend the public 004B endpoints to an exact 17-column row basis."""
import json
from pathlib import Path
import sys

from .learner import B, MOTIFS, ExactSystem, RowBasis, grouped, measurements

HERE = Path(__file__).resolve().parent


def design():
    inherited = json.loads((HERE.parent/"distinction_004b/evidence/basis.json").read_text())
    states = inherited["endpoints"].copy()
    trials,active,rows = [],[],[]
    space = RowBasis()
    for i,s in enumerate(states):
        key,row = measurements(s)
        if list(key)!=inherited["pairs"][i//2]["key"]:
            raise ValueError("incorrect inherited pair")
        z = grouped(row)
        rows.append(z)
        if space.insert(z):
            active.append(i)
    prefix_rank = len(active)
    for n in (14,15,17,18):
        for i in range(1<<n):
            s = format(i,f"0{n}b")
            if s in states:
                trials.append(dict(state=s,disposition="already observed",rank=len(active)))
                continue
            z = grouped(measurements(s)[1])
            added = space.insert(z)
            if added:
                active.append(len(states))
                states.append(s)
                rows.append(z)
            trials.append(dict(state=s,disposition="added" if added else "dependent",rank=len(active)))
            if len(active)==17:
                break
        if len(active)==17:
            break
    if len(active)!=17:
        raise RuntimeError("public design exhausted")
    inv = ExactSystem([rows[i] for i in active])
    return dict(columns=B+MOTIFS,states=states,rows=rows,prefix_rank=prefix_rank,active=active,
                candidates=trials,determinant=inv.determinant,inverse_numerator=inv.numerator,
                inverse_denominator=inv.denominator,work=dict(visited=12+len(trials),
                rank_tests=12+sum(t["disposition"]!="already observed" for t in trials),
                rank_reduction_cells=space.reduction_cells,population_queries=0))


if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(design(),indent=2)+"\n")
