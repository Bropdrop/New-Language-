"""Minimax conditional planning over complete posterior sets, with explicit refusal."""
from collections import Counter
from functools import lru_cache


def indices(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length()-1
        mask -= bit


def panel(model, request, permission, condition, depth):
    work = Counter()
    probes = model["probes"]
    target = model["targets"][request]
    labels = target["labels"]
    root = sum(1<<i for i,v in enumerate(probes[0]["answers"]) if condition=="cold" or v==int(condition[-1]))
    allowed = sorted((p["price"],q) for q,p in enumerate(probes)
                     if permission=="open" or 3 not in p["stream"])
    partitions = {}
    for _,q in allowed:
        bins = {}
        for i,v in enumerate(probes[q]["answers"]):
            bins[v] = bins.get(v,0) | 1<<i
        partitions[q] = sorted(bins.items())
        work["partition_cells"] += len(labels)
    targets = {}
    for i,c in enumerate(labels):
        targets[c] = targets.get(c,0) | 1<<i
    work["partition_cells"] += len(labels)

    @lru_cache(None)
    def optimal(live,d):
        work["subproblems"] += 1
        first = (live & -live).bit_length()-1
        if live & ~targets[labels[first]] == 0:
            return 0,None
        best,chosen = 25,None
        if d:
            for price,q in allowed:
                if price>=best:
                    break
                work["candidate_queries"] += 1
                worst = 0
                for _,block in partitions[q]:
                    work["intersections"] += 1
                    child = live & block
                    if child==live:
                        worst=25
                        break
                    if child:
                        worst=max(worst,optimal(child,d-1)[0])
                        if price+worst>=best:
                            break
                if price+worst<best:
                    best,chosen=price+worst,q
        return best,chosen

    def build(live,d):
        cost,q = optimal(live,d)
        hs = list(indices(live))
        node = {"live":format(live,"x"),"bound":None if cost==25 else cost}
        if cost==0:
            node.update(action="release",representative=hs[0],target_class=labels[hs[0]])
        elif cost==25:
            pair=None
            closed=None
            for a in hs:
                for b in hs:
                    work["witness_pair_tests"]+=1
                    if a>=b or labels[a]==labels[b]:
                        continue
                    if pair is None:
                        pair=(a,b)
                    for _,k in allowed:
                        work["witness_reply_tests"]+=1
                        if probes[k]["answers"][a]!=probes[k]["answers"][b]:
                            break
                    else:
                        closed=(a,b)
                        break
                if closed:
                    break
            a,b=closed or pair
            va,vb=(int(target["values"][labels[i]],16) for i in (a,b))
            pos=((va^vb)&-(va^vb)).bit_length()-1
            node.update(action="refuse",reason="unobservable" if closed else "depth or spend cap",
                        witness=[a,b,pos,(va>>pos)&1,(vb>>pos)&1])
        else:
            node.update(action="observe",query=q,branches={str(y):build(live&block,d-1)
                        for y,block in partitions[q] if live&block})
        return node
    tree = build(root,depth)
    work["memo_hits"]=optimal.cache_info().hits
    return {"tree":tree,"work":dict(work)}
