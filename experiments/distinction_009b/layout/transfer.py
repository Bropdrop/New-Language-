"""Score frozen layouts on fresh development graphs using the frozen executable."""
from collections import Counter
from itertools import permutations
import json
from .. import worlds
from ..check_source import MATCH,require
from ..check_graph import cases, perm as shuffled_indices, stream, semantic_library
from .execute import matrix


def rename(program,perm):
    def digit(d):
        return 0 if not d else 1+4*((d-1)//4)+perm[(d-1)%4]
    return dict(program,moves=[[digit(d) for d in move] for move in program["moves"]])


def evaluate(seed,programs):
    results=[]
    for index,(generated,reconstructed) in enumerate(zip(worlds.allocate(seed),cases(seed),strict=True)):
        i,family,kind,g,m,op=generated
        require(generated==reconstructed,"new public allocation")
        # Slot zero is the first related graph before shuffling, not the first in shuffled order.
        # Keep its independently regenerated graph via the original per-slot generator stream.
        slot=shuffled_indices(stream(seed,f"shuffle/{i}"),8)[index%8] % 4
        if slot not in (0,2):
            continue
        lib,eye=semantic_library(g)
        target=worlds.render(g,m,"direct")
        require(target==lib[m,"direct"],"graph oracle disagreement")
        weights=Counter(lib[labels,"direct"] for labels in MATCH)
        prior=min(weights,key=lambda values:(-weights[values],values))
        bank={"learned":programs[i],"reassigned":programs[(i+1)%12]}
        bank.update({f"matched{k:02}":rename(programs[i],perm) for k,perm in enumerate(permutations(range(4)))})
        actual={}
        def verdict(pred,work):
            diff=[(u,v) for u,row in enumerate(pred) for v in range(g["n"]) if ((row^target[u])>>v)&1]
            return dict(exact=not diff,errors=len(diff),counterexample=[*diff[0],(pred[diff[0][0]]>>diff[0][1])&1,
                        (target[diff[0][0]]>>diff[0][1])&1] if diff else None,work=dict(work))
        cache={}
        for arm,p in bank.items():
            key=json.dumps(p,sort_keys=True)
            if key not in cache:
                cache[key]=matrix(g,p)
            pred,work=cache[key]
            # Independent special-case semantics justified separately for every actual body.
            require(p["arity"]==2 and p["starts"]==[0,1] and p["goal"]==[2,3],"invalid transfer proof")
            edges=tuple(sorted((a-1,b-5) for a,b in p["moves"]))
            require(pred==lib[edges,"direct"],"coordinate interpreter semantics")
            actual[arm]=verdict(pred,work)
        actual["empty"]=verdict(eye,{})
        actual["prior"]=verdict(prior,{"descriptions":12})
        results.append(dict(block=i+1,family=family,kind=kind,graph=g,matching=m,truth=list(target),arms=actual))
    require(len(results)==48 and len({(t["block"],t["family"],t["kind"]) for t in results})==48,"layout transfer scope")
    return results

