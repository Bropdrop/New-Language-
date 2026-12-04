"""Exact finite Bayes decisions from masses on output vectors. No oracle interface."""
from collections import Counter


def plan(masses,fee):
    work=Counter()
    def best(hist,remaining,depth):
        work["posterior_states"]+=1
        work["leaf_vector_visits"]+=len(hist)
        total=sum(hist.values())
        mode=min(hist,key=lambda v:(-hist[v],v))
        value=256*(total-hist[mode])
        winner={"guess":mode}
        if depth==0 or value==0:
            return value,winner
        for bit in remaining:
            work["probe_vector_visits"]+=len(hist)
            split=[{},{}]
            for v,w in hist.items():
                split[(v>>bit)&1][v]=w
            if not all(split):
                continue
            available=tuple(i for i in remaining if i!=bit)
            l,left=best(split[0],available,depth-1)
            r,right=best(split[1],available,depth-1)
            cost=fee*total+l+r
            if cost<value:
                value=cost
                winner=dict(ask=bit,branches=[left,right])
        return value,winner
    loss,node=best(masses,tuple(range(8)),2)
    return dict(tree=node,risk_numerator=loss,mass=sum(masses.values()),fee=fee,work=dict(work))


def follow(tree,truth):
    observations=[]
    while "ask" in tree:
        i=tree["ask"]
        y=(truth>>i)&1
        observations.append([i,y])
        tree=tree["branches"][y]
    return tree["guess"],observations
