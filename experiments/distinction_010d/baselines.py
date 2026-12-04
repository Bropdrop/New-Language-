"""Predictive baselines. The catalogue supplies executable generators to this arm alone."""
from . import world


def fit(rows,arm,work):
    if arm=="raw":
        work["pack_bits"]+=len(rows)
        return sum(y<<x for x,y in rows)
    for group in range(4):
        for params in world.parameters(group):
            work["descriptions_tried"]+=1
            for x,y in rows:
                work["generator_evaluations"]+=1
                if world.outcome(group,params,x)!=y:
                    break
            else:
                return [group,list(params)]
    return None


def certify(rows,arm,pg,work):
    if len(rows)!=16 or len(dict(rows))!=16 or pg is None:
        return None
    t=0
    for x,y in rows:
        pred=(pg>>x)&1 if arm=="raw" else world.outcome(*pg,x)
        work["full_domain_predictions"]+=1
        if pred!=y:
            return None
        t|=pred<<x
    return t
