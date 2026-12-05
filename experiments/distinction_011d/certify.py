"""Independent source/relationship census and exact depth-and-price feasibility checker."""
from collections import Counter
from functools import lru_cache
from itertools import product
from ..distinction_011c.independent import census, mask, scalar
from .wire import need


def rebuild(model):
    rows=[[x,mask(x),int(mask(x).bit_count()==2)] for x in range(64)]
    need(rows==model["source"],"wrong source evidence")
    survivors=census(rows)
    need([[i,*p] for i,p in survivors.items()]==model["survivors"],"incomplete source census")
    worlds=[[i,g] for i in survivors for g in range(16)]
    need(worlds==model["worlds"],"missing joint interpretation")
    # Independent grammar recognition by enumerating all four multiplicities.
    fixtures=[()]
    checks=Counter(histograms=16**4,source_descriptions=4032,source_rows=64*4032)
    for counts in product(range(16),repeat=4):
        nonzero=[v for v in counts if v]
        if (0<sum(counts)<=15 and nonzero[0]<=2 and
            all(b in (a,2*a) for a,b in zip(nonzero,nonzero[1:]))):
            fixtures.append(tuple(j for j,c in enumerate(counts) for _ in range(c)))
    fixtures.sort(key=lambda s:(len(s),s))
    need(len(fixtures)==len(model["probes"]),"missing constructed fixture")
    def reading(i,g,sequence):
        word=0
        for j in reversed(sequence):
            word=2*word+int(bool(g & (1<<j)))
        checks["bridge_and_fold_steps"]+=2*len(sequence)+1
        return scalar(survivors[i][0],len(sequence),word)
    for s,p in zip(fixtures,model["probes"],strict=True):
        answers=[reading(i,g,s) if s else scalar(survivors[i][0],1,0) for i,g in worlds]
        checks["probe_checks"]+=len(worlds)
        need(p=={"stream":list(s),"price":len(s)+3 if s else 6,"answers":answers},"incorrect probe model")
    expected={k:[] for k in ("bridge","dispatch","zero","order")}
    for i,g in worlds:
        # Enumerate the Cartesian product in high-to-low order and interpret low symbol first.
        acc=bytearray(512)
        for x,raw in enumerate(product(range(4),repeat=6)):
            if reading(i,g,raw[::-1])<=3:
                acc[x//8]+=2**(x%8)
        expected["dispatch"].append(int.from_bytes(acc,"little"))
        expected["bridge"].append(g)
        expected["zero"].append(acc[0]%2)
        expected["order"].append(int(reading(i,g,(0,1,2,3))==reading(i,g,(3,2,1,0))))
        checks["outputs"]+=4096+4+2
    need(set(model["targets"])==set(expected),"target scope")
    for name,values in expected.items():
        keys=sorted(set(values))
        need(model["targets"][name]==dict(values=[format(i,"x") for i in keys],labels=[keys.index(v) for v in values]),
             "incorrect full target")
    return dict(checks)


def check_panel(model,key,panel,depth):
    request,permission,condition=key.split("/")
    probes=model["probes"]
    labels=model["targets"][request]["labels"]
    ids=tuple(i for i,a in enumerate(probes[0]["answers"]) if condition=="cold" or a==int(condition[-1]))
    choices=sorted((p["price"],i) for i,p in enumerate(probes) if permission=="open" or 3 not in p["stream"])
    work=Counter()

    @lru_cache(None)
    def partition(hs,q):
        groups={}
        for h in hs:
            groups.setdefault(probes[q]["answers"][h],[]).append(h)
        work["partition_checks"]+=len(hs)
        return {a:tuple(v) for a,v in groups.items()}

    @lru_cache(None)
    def possible(hs,d,budget):
        work["feasibility_calls"]+=1
        work["consensus_checks"]+=len(hs)
        if len({labels[h] for h in hs})==1:
            return True
        if not d:
            return False
        for price,q in choices:
            if price>budget:
                break
            if works(hs,d,budget,price,q):
                return True
        return False

    def works(hs,d,budget,price,q):
        work["query_checks"]+=1
        parts=partition(hs,q)
        return len(parts)>1 and all(possible(part,d-1,budget-price) for part in parts.values())

    def visit(node,hs,d,available):
        work["proof_nodes"]+=1
        need(node["live"]==format(sum(2**h for h in hs),"x"),"incomplete posterior")
        uniform=len({labels[h] for h in hs})==1
        if node["action"]=="release":
            need(uniform and node["bound"]==0 and node["representative"]==min(hs)
                 and node["target_class"]==labels[hs[0]],"nonunanimous release")
            return 0
        need(not uniform,"unnecessary observation or refusal")
        if node["action"]=="refuse":
            need(node["bound"] is None and not possible(hs,d,available),"unsupported refusal")
            a,b,j,y,z=node["witness"]
            need(a in hs and b in hs and y!=z,"false refusal witness")
            values=model["targets"][request]["values"]
            va,vb=(int(values[labels[h]],16) for h in (a,b))
            need([y,z]==[(va>>j)&1,(vb>>j)&1] and (va^vb)&((1<<j)-1)==0,"incorrect witness")
            groups={}
            for h in hs:
                signature=tuple(probes[q]["answers"][h] for _,q in choices)
                groups.setdefault(signature,set()).add(labels[h])
            inseparable=any(len(cs)>1 for cs in groups.values())
            need(node["reason"]==("unobservable" if inseparable else "depth or spend cap"),"refusal scope")
            if inseparable:
                need(all(probes[q]["answers"][a]==probes[q]["answers"][b] for _,q in choices),"observable pair")
            work["refusal_checks"]+=len(hs)*len(choices)
            return None
        q=node["query"]
        c=node["bound"]
        need(node["action"]=="observe" and d>0 and 0<c<=available,"invalid observation or bound")
        price=probes[q]["price"]
        need((price,q) in choices and price<=c,"query authority")
        need(not possible(hs,d,c-1),"cheaper guaranteeing tree exists")
        for other,j in choices:
            if (other,j)>=(price,q):
                break
            need(not works(hs,d,c,other,j),"incorrect price or query tie break")
        groups=partition(hs,q)
        need(len(groups)>1 and {str(y) for y in groups}==set(node["branches"]),"omitted attainable reply")
        costs=[visit(node["branches"][str(y)],part,d-1,available-price) for y,part in groups.items()]
        need(None not in costs and c==price+max(costs),"incorrect guaranteed cost")
        return c
    visit(panel["tree"],ids,depth,24)
    work["feasibility_cache_hits"]=possible.cache_info().hits
    work["partition_cache_hits"]=partition.cache_info().hits
    return dict(work)
