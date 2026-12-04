"""Target-blind compilation. This phase takes only the archived source checkpoint."""
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import sys

from experiments.distinction_006b.grid_learner import control, search
from .wire import ARMS, HERE, read, save

PROBES = tuple(i for i in range(16) if i.bit_count()%2==0)


def projection(table):
    return sum(((table>>i)&1)<<j for j,i in enumerate(PROBES))


@lru_cache(None)
def compile_library(lib):
    paths, edges = search(lib, 3)
    selections = [None]*256
    for function,program in sorted(paths.items(), key=lambda item:(len(item[1]),item[1])):
        key = projection(function)
        if selections[key] is None:
            selections[key] = program
    return dict(library=lib, programs=selections, search_edges=edges, functions_projected=len(paths))


def build():
    compile_library.cache_clear()
    training = read(HERE.parent/"distinction_006a"/"evidence"/"train.json")
    checkpoints = []
    work = dict(source_training_edges=0, source_library_scores=0, source_observations=0,
                control_words_screened=0, unique_compile_edges=0, unique_functions_projected=0)
    seen = set()
    for i,ep in enumerate(training):
        lib = ep["waves"][-1]["library"]
        work["source_observations"] += sum(map(len,ep["replies"]))
        for w in ep["waves"]:
            work["source_training_edges"] += w["search_edges"]
            work["source_library_scores"] += w["libraries_scored"]
        variants = [[],lib]+[control(i+8*j,lib) for j in range(4)]
        work["control_words_screened"] += 4*sum(10**len(body) for body in lib)
        arms = {}
        for name,definitions in zip(ARMS,variants,strict=True):
            key = tuple(map(tuple,definitions))
            arms[name] = entry = compile_library(key)
            if key not in seen:
                work["unique_compile_edges"] += entry["search_edges"]
                work["unique_functions_projected"] += entry["functions_projected"]
                seen.add(key)
        checkpoints.append(arms)
    witnesses = []
    for bits in range(256):
        pair = next(([PROBES[a],PROBES[b]] for a,b in combinations(range(8),2)
                     if (PROBES[a]^PROBES[b])%2==0 and (bits>>a ^ bits>>b)&1),None)
        witnesses.append(pair)
    return dict(checkpoints=checkpoints,witnesses=witnesses,work=work,probes=PROBES)


if __name__=="__main__":
    save(Path(sys.argv[1]),build())
