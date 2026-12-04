"""Label-free distribution control. Inputs are exclusively the public graph and its six replies."""
from collections import Counter
from .worlds import hidden_relation, matchings, render


def choose(graph, observations):
    weights = Counter()
    for m in matchings():
        rel = hidden_relation(graph,m)
        for name in ("direct","transpose","twice","common_end","common_start"):
            prediction = render(graph,m,name,rel)
            if all((prediction[i]>>j)&1==y for i,j,y in observations):
                weights[prediction] += 1
    identity = tuple(1<<i for i in range(graph["n"]))
    if all((identity[i]>>j)&1==y for i,j,y in observations):
        weights[identity] += 20
    best = min(weights,key=lambda p:(-weights[p],p),default=None)
    return dict(matrix=best,work=dict(descriptions=61,compatible_matrices=len(weights)))

