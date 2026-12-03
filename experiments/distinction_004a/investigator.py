"""Two batches of population observations, followed by one bounded motif synthesis."""
from itertools import combinations
import json
import sys

from .public import MOTIFS, OLD, RowBasis, measurements


def diagnose(states, labels):
    previous = {}
    for state,y in zip(states,labels,strict=True):
        key,_ = measurements(state)
        for other,z in previous.get(key,[]):
            if y != z:
                return [[other,z],[state,y]]
        previous.setdefault(key,[]).append((state,y))
    return None


def solve(rows, labels, columns):
    system = RowBasis()
    for row,y in zip(rows,labels,strict=True):
        system.insert([row[j] for j in columns]+[y])
    width = len(columns)
    cells = system.reduction_cells
    if width in system.rows:
        return "inconsistent", None, cells
    if len(system.rows) != width:
        return "dependent", None, cells
    weights = [0]*width
    for j in reversed(range(width)):
        row = system.rows[j]
        b = row[-1]-sum(row[k]*weights[k] for k in range(j+1,width))
        q, rem = divmod(b,row[j])
        if rem or abs(q)>64:
            return "outside_language", None, cells
        weights[j] = q
    return "fit", weights, cells


def synthesize(states, labels, witness):
    rows = [measurements(s)[1] for s in states]
    attempts = []
    for k in range(len(MOTIFS)+1):
        for subset in combinations(range(len(MOTIFS)),k):
            for use_f2 in (True, False):
                old = list(range(len(OLD) if use_f2 else len(OLD)-1))
                columns = old + [len(OLD)+j for j in subset]
                status, weights, cells = solve(rows,labels,columns)
                attempts.append(dict(subset=subset, use_f2=use_f2, status=status, reduction_cells_proxy=cells))
                if weights is not None:
                    prediction = [[v,OLD[i]] for i,v in zip(old,weights) if v]
                    feature = [[v,MOTIFS[j]] for j,v in zip(subset,weights[len(old):]) if v]
                    if feature:
                        prediction.append([1,"g"])
                    return dict(status="submitted",witness=witness,feature=feature,prediction=prediction), attempts
    return dict(status="no_fit",witness=witness), attempts


def request(msg):
    print(json.dumps(msg,separators=(",",":")),flush=True)
    return json.loads(input())


def observe(message):
    reply = request(message)
    if (type(reply) is not list or len(reply)!=len(message["observe"])
            or any(type(y) is not int or not 0<=y<=14 for y in reply)):
        raise ValueError("invalid population batch")
    return reply


def main():
    diagnostic,completion = json.loads(input())
    first = observe({"observe":diagnostic})
    witness = diagnose(diagnostic,first)
    rest = observe({"diagnosis":witness,"observe":completion})
    proposal, attempts = synthesize(diagnostic+completion,first+rest,witness)
    print(json.dumps({"terminal":proposal,"attempts":attempts},separators=(",",":")),flush=True)


if __name__=="__main__":
    main()
