"""Second decision on the same observed labels and already frozen candidate pool."""
from collections import Counter
import json

from experiments.distinction_005a.investigator import Columns, witness_for
from experiments.distinction_005b.learner import word_ids
from .investigator import coverage, select


def design(diag):
    anchors = {}
    space = Columns()
    endpoints = set()
    for i,(state,key) in enumerate(diag):
        h = Counter(word_ids(state))
        key = tuple(key)
        if key not in anchors:
            anchors[key] = (i,h)
            continue
        a,previous = anchors[key]
        if space.insert([previous[j]-h[j] for j in range(128)],str(i)):
            endpoints.update((a,i))
            if len(space.rows)==32:
                return sorted(endpoints),dict(states_scanned=i+1,elimination_cells=space.cells)
    raise ValueError("public contrast rank below 32")


def decide(diag,labels,terminal):
    indices,work = design(diag)
    proof = coverage([diag[j] for j in indices],[labels[j] for j in indices])
    action = select(terminal["base40"],terminal["extended40"],terminal["base256"],
                    witness_for(diag,labels),proof)
    return dict(indices=indices,work=work,coverage=proof,action=action)


if __name__=="__main__":
    print(json.dumps(decide(*json.loads(input())),sort_keys=True))
