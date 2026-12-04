"""Target-free policy compiler and content freeze."""
from functools import lru_cache
from pathlib import Path
import sys

from experiments.distinction_006b.grid_learner import control
from experiments.distinction_006c.wire import ARMS, digest, read, save
from .learner import Hypotheses, STRATEGIES, compile_tree

HERE = Path(__file__).resolve().parent


@lru_cache(None)
def library(i, name):
    if not 0<=i<8 or name not in ARMS:
        raise ValueError("unknown checkpoint or memory")
    source = read(HERE.parent/"distinction_006a"/"evidence"/"train.json")
    learned = source[i]["waves"][-1]["library"]
    if name=="restart":
        return ()
    if name=="learned":
        return tuple(map(tuple,learned))
    return tuple(control(i+8*int(name[-1]),learned))


@lru_cache(maxsize=8)
def hypotheses(lib):
    return Hypotheses(lib)


def artifact(lib,strategy):
    return dict(version=1,library=lib,policy=compile_tree(hypotheses(lib),strategy))


def freeze():
    seen = {}
    assignments = []
    for i in range(8):
        row = {}
        for arm in ARMS:
            lib = library(i,arm)
            if lib not in seen:
                seen[lib] = {s:digest(artifact(lib,s)) for s in STRATEGIES}
            row[arm] = seen[lib]
        assignments.append(row)
    return dict(checkpoints=assignments,distinct_libraries=len(seen),distinct_trees=len(seen)*len(STRATEGIES))


if __name__=="__main__":
    save(Path(sys.argv[1]), freeze())
