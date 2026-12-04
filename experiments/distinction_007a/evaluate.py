"""Exhaustive scoring on disjoint transcript cells. Domain bit i denotes complete Boolean rule i."""
from collections import Counter
from functools import lru_cache

from experiments.distinction_006a.independent import storage
from experiments.distinction_006b.grid_verify import POINTS, calc, vocabulary
from experiments.distinction_006c.wire import require
from .audit import catalog

ALL = (1<<65536)-1


def members(ids):
    raw = bytearray(8192)
    for t in ids:
        raw[t//8] |= 1<<(t%8)
    return int.from_bytes(raw,"little")


COLUMNS = tuple(members(t for t in range(65536) if t&(1<<q)) for q in range(16))


@lru_cache(None)
def factors(mask):
    if mask==15:
        return ALL
    patterns = sorted({i&mask for i in range(16)})
    blocks = [sum(1<<j for j in range(16) if j&mask==x) for x in patterns]
    tables = [0]
    for block in blocks:
        tables += [t|block for t in tables]
    return members(tables)


@lru_cache(None)
def execute(lib,program):
    tokens = vocabulary(lib)
    primitives = sum((tokens[t] for t in program),())
    table = sum(calc(primitives,xyz)<<q for q,xyz in enumerate(POINTS))
    return table,len(primitives)


def evaluate(model,panel):
    lib = tuple(map(tuple,model["library"]))
    available = members(catalog(lib)[0])
    cohorts = dict(grid=panel,uniform=ALL,realizable=available,misspecified=ALL^available)
    costs = {name:Counter(tasks=0,exact=0,repairs=0,observed_obstructions=0,refuted=0,no_fit=0,
                          ambiguous=0,singletons=0,exact_singletons=0,queries=0,coordinate_changes=0,
                          replacements=0,sufficient_measurements=0,program_bits=0,install_bits=storage(lib),
                          archive_bits=storage(lib),expanded_ops=0,macro_calls=0,certification_patterns=0)
             for name in cohorts}
    successful = 0
    covered = 0
    def visit(node,worlds,facts,last_mask,changes,replacements):
        nonlocal covered,successful
        rep = node["representation"]
        mask = rep["mask"]
        changes += last_mask!=mask
        replacements += bool(last_mask & ~mask)
        if "ask" in node:
            q = node["ask"]
            require(q not in dict(facts) and len(facts)<8,"query contract")
            yes = COLUMNS[q]&worlds
            visit(node["answers"][0],worlds^yes,facts+[(q,0)],mask,changes,replacements)
            visit(node["answers"][1],yes,facts+[(q,1)],mask,changes,replacements)
            return
        require(not (covered&worlds) and worlds.bit_count()==1<<(16-len(facts)),"overlapping/incomplete leaf")
        covered |= worlds
        require((worlds&available).bit_count()==node["candidates"],"wrong version-space cardinality")
        pair = rep["witness"]
        if pair is not None:
            a,b = pair
            require(a%2==b%2 and dict(facts)[a]!=dict(facts)[b],"false diagnostic")
        p = node["program"]
        solution = ops = codebits = calls = 0
        if p is not None:
            t,ops = execute(lib,tuple(p))
            solution = 1<<t
            require(bool(worlds&solution) and bool(available&solution),"submitted expression inconsistent")
            codebits = 6*len(p)+2*(len(p)+1).bit_length()-1
            calls = sum(i>=13 for i in p)
            if pair is not None:
                successful |= panel&solution
        for name,cohort in cohorts.items():
            block = cohort&worlds
            n = block.bit_count()
            if not n:
                continue
            exact = int(bool(solution&block))
            unique = node["status"]=="conditional_singleton"
            out = costs[name]
            out.update(tasks=n,exact=exact,repairs=exact*int(pair is not None),queries=n*len(facts),
                       observed_obstructions=n*int(pair is not None),sufficient_measurements=(block&factors(mask)).bit_count(),
                       refuted=n-exact if p is not None else 0,no_fit=n*int(p is None),
                       ambiguous=n*int(node["status"]=="ambiguous"),singletons=n*unique,
                       exact_singletons=exact*unique,coordinate_changes=n*changes,replacements=n*replacements,
                       program_bits=n*codebits,archive_bits=n+exact*codebits+16*(n-exact),
                       expanded_ops=n*16*ops,macro_calls=n*16*calls,certification_patterns=n*16*int(p is not None))
    visit(model["policy"]["root"],ALL,[],1,0,0)
    require(covered==ALL,"incomplete public domain")
    for name,rows in costs.items():
        require(rows["tasks"]==cohorts[name].bit_count() and
                rows["tasks"]==rows["refuted"]+rows["exact"]+rows["no_fit"],"case counts")
    require(costs["uniform"]["exact"]<=model["policy"]["work"]["leaves"]<=256,"eight-bit ceiling")
    require(costs["misspecified"]["exact"]==0,"out-of-class exact prediction")
    return dict(cohorts=costs,planning=model["policy"]["work"]),successful


def trace(model,t):
    node = model["policy"]["root"]
    observations = []
    while "ask" in node:
        q = node["ask"]
        y = (t>>q)&1
        observations.append(dict(ask=q,label=y,mask=node["representation"]["mask"],candidates=node["candidates"]))
        node = node["answers"][y]
    return dict(observations=observations,result=node)
