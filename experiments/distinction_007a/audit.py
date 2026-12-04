"""Independent reconstruction of the frozen trees from scalar program semantics."""
from functools import lru_cache
from itertools import combinations
from pathlib import Path

from experiments.distinction_006b.grid_verify import enumerate_fit, mock_library
from experiments.distinction_006c.wire import read, require

HERE = Path(__file__).resolve().parent
STRATEGIES = ("fixed","balance","joint","joint_stop")


def dictionaries(i):
    learned = tuple(map(tuple,read(HERE.parent/"distinction_006a"/"evidence"/"train.json")[i]["waves"][-1]["library"]))
    return {"restart":(),"learned":learned,**{f"control{j}":mock_library(learned,i+8*j) for j in range(4)}}


@lru_cache(None)
def catalog(lib):
    paths,edges = enumerate_fit(lib,3)
    ranked = sorted(((int("".join(map(str,values[::-1])),2),p) for values,p in paths.items()),
                    key=lambda item:(len(item[1]),item[1]))
    return dict(ranked),edges


def projection(history):
    def witness(bits):
        for a,b in combinations(sorted(history),2):
            if history[a]!=history[b] and (a&bits)==(b&bits):
                return [a,b]
        return None
    for k in range(4):
        options = sorted(1+sum(1<<j for j in selected) for selected in combinations((1,2,3),k))
        for bits in options:
            if witness(bits) is None:
                removed = [[j,witness(bits-(1<<j))] for j in (1,2,3) if bits&(1<<j)]
                require(all(pair is not None for _,pair in removed),"unjustified coordinate")
                return dict(mask=bits,witness=witness(1),deletions=removed)
    raise AssertionError("full coordinates must be feasible")


def audit(lib,strategy):
    paths,edges = catalog(lib)
    work = dict(nodes=0,leaves=0,candidate_queries_scored=0,grammar_edges=edges,language_size=len(paths))
    even = sorted(i for i in range(16) if bin(i).count("1")%2==0)
    def has_fit(facts):
        mask = sum(1<<q for q,_ in facts)
        value = sum(y<<q for q,y in facts)
        return any(t&mask==value for t in paths)
    def build(facts,options):
        work["nodes"] += 1
        history = dict(facts)
        rep = projection(history)
        n = len(options)
        result = dict(candidates=n,representation=rep)
        free = sorted(set(range(16))-history.keys())
        stop = n==0
        if n==1:
            y = options[0]
            depends_on_first_only = all(((y>>q)^(y>>(q%2)))&1==0 for q in range(16))
            stop = depends_on_first_only or rep["witness"] is not None
        if len(history)==8 or (stop and strategy=="joint_stop"):
            work["leaves"] += 1
            if not n:
                core = list(facts)
                for q,_ in facts:
                    without = [item for item in core if item[0]!=q]
                    if not has_fit(without):
                        core = without
                require(not has_fit(core) and all(has_fit(core[:j]+core[j+1:]) for j in range(len(core))),
                        "invalid impossibility certificate")
                result.update(status="excluded",program=None,core=core)
            else:
                y = options[0]
                alt = y^(2**free[0])
                require(all(((alt>>q)&1)==bit for q,bit in facts),"alternative disagrees with observation")
                result.update(status="conditional_singleton" if n==1 else "ambiguous",
                              program=paths[y],unrestricted_alternative=alt)
                if n>1:
                    other = options[1]
                    disagreement = next(q for q in free if ((y>>q)^(other>>q))&1)
                    result["challenger"] = [paths[other],disagreement]
            return result
        if strategy=="fixed":
            q = even[len(facts)]
        else:
            scores = []
            work["candidate_queries_scored"] += len(free)
            for q in free:
                counts = [0,0]
                for t in options:
                    counts[(t>>q)&1] += 1
                refute = 0
                if strategy!="balance":
                    for previous,bit in facts:
                        if (previous&rep["mask"])==(q&rep["mask"]):
                            refute = counts[1-bit]
                            break
                scores.append((counts[0]*counts[1]*2+refute*n,-q))
            q = -max(scores)[1]
        result["ask"] = q
        result["answers"] = [build(facts+[(q,bit)],[t for t in options if t>>q&1==bit]) for bit in range(2)]
        return result
    root = build([],list(paths))
    return dict(version=1,library=lib,policy=dict(root=root,strategy=strategy,work=work))
