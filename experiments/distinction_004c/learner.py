"""Public, population-only learner. The staged interpreter receives exactly one world."""
import json
import sys
from math import gcd

from experiments.distinction_003d.learner import ExactSystem
from experiments.distinction_004a.public import MOTIFS, OLD, RowBasis, measurements

B = OLD[:-1]
V = (1,1,-2,1,-1,-1,2)
H = (0,3,-4,-3,-3,6,4,3,-6,-2)


def grouped(row):
    return row[:10] + row[11:]


def independent(rows):
    space = RowBasis()
    indices = [i for i,row in enumerate(rows) if space.insert(row)]
    return indices, space.reduction_cells


def diagnosis(states, labels):
    if len(states)!=12 or len(labels)!=12:
        raise ValueError("incomplete diagnostic")
    first = None
    for i in range(0,12,2):
        a,b = states[i:i+2]
        ka,ra = measurements(a)
        kb,rb = measurements(b)
        if ka!=kb:
            raise ValueError("unequal full K")
        if labels[i]!=labels[i+1] and first is None:
            first = dict(states=[a,b], key=ka, populations=labels[i:i+2],
                         contrast=[x-y for x,y in zip(ra[11:],rb[11:],strict=True)])
    return first


def terms(weights,names):
    return [[w,k] for w,k in zip(weights,names,strict=True) if w]


def submission(coeff, witness):
    beta,theta = coeff[:10],coeff[10:]
    if witness is None:
        t = theta[0]
        if tuple(theta)!=tuple(t*x for x in V):
            return dict(status="inconsistent",reason="null diagnosis disagrees with theta")
        weights = [2*b-t*h for b,h in zip(beta,H,strict=True)]+[t]
        common = gcd(2,*weights)
        divisor = 2//common
        feature = []
        predictor = terms([w//common for w in weights],OLD)
    else:
        feature = terms(theta,MOTIFS)
        predictor = terms(beta,B)+[[1,"g"]]
        divisor = 1
    if (any(type(c) is not int or abs(c)>64 for c in coeff)
            or any(len(expr)>16 or any(abs(w)>64 for w,_ in expr) for expr in (feature,predictor))):
        return dict(status="out_of_contract",reason="coefficient or size bound")
    return dict(status="submitted",coefficients=coeff,feature=feature,predictor=predictor,divisor=divisor)


def fit(states,labels,witness):
    rows = [grouped(measurements(s)[1]) for s in states]
    active,cells = independent(rows)
    if len(active)!=17:
        raise ValueError("rank-deficient design")
    system = ExactSystem([rows[i] for i in active])
    try:
        c = system.solve([labels[i] for i in active])
    except ValueError as exc:
        return dict(status="out_of_contract",reason=str(exc))
    if any(sum(x*y for x,y in zip(c,row,strict=True))!=y for row,y in zip(rows,labels,strict=True)):
        return dict(status="inconsistent",reason="surplus observations")
    result = submission(c,witness)
    result["fit_work"] = dict(systems=1,rank_reduction_cells=cells,inverse_order=17,
                              inverse_apply_products=17**2,exact_quotients=17,consistency_products=17*len(rows))
    return result


def evaluate(p,row):
    g = sum(w*row[11+MOTIFS.index(m)] for w,m in p["feature"])
    numerator = sum(w*(g if name=="g" else row[OLD.index(name)]) for w,name in p["predictor"])
    y,r = divmod(numerator,p["divisor"])
    if r:
        raise ValueError("inexact prediction")
    return g,y


def observe(request):
    print(json.dumps(request),flush=True)
    ys = json.loads(input())
    states = request["observe"]
    if type(ys) is not list or len(ys)!=len(states) or any(type(y) is not int or not 0<=y<=len(s)
                                                            for s,y in zip(states,ys)):
        raise ValueError("invalid observations")
    return ys


def main():
    first,rest = json.loads(input())
    if len(first)!=12 or len(first+rest)>29 or len(set(first+rest))!=len(first+rest):
        raise ValueError("invalid public schedule")
    labels = observe({"observe":first})
    witness = diagnosis(first,labels)
    extra = observe({"witness":witness,"observe":rest})
    print(json.dumps(fit(first+rest,labels+extra,witness)),flush=True)


if __name__=="__main__":
    main()
