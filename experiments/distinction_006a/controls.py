"""Refutations and exhausted searches stay visible. Work on copies only."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

from .independent import bounded, labels, replay_allocation, require, validate_lib
from .verify import check_freezes, check_replies, check_witness, evaluate, read, tree_check


def controls(folder):
    cases = {}
    def refute(name,fn):
        try:
            fn()
        except ValueError as err:
            cases[name] = str(err)
        else:
            raise AssertionError(name+" incorrectly accepted")
    opening = deepcopy(read(folder,"opening.json"))
    episode = opening["episodes"][0]
    episode["targets"][0] = episode["source"][0]
    refute("reuse_training_table",lambda:replay_allocation(opening))
    with TemporaryDirectory() as tmp:
        copy = Path(tmp)
        for f in ["opening","commitment","source_freeze","submission_freeze","transfer","train"]:
            shutil.copyfile(folder/(f+".json"),copy/(f+".json"))
        with (copy/"train.json").open("ab") as f:
            f.write(b" ")
        refute("changed_library_freeze",lambda:check_freezes(copy))
    refute("identity_macro",lambda:validate_lib(((0,0),)))
    refute("incorrect_target_bit",lambda:check_replies([42],[[0]*8]))
    refute("unequal_starting_measurements",lambda:check_witness(labels(42),[0,1]))
    refute("wrong_local_predictor",lambda:tree_check(42,()))
    # Both evaluation orders agree on leaves and one-node trees if reversal starts at depth two.
    def left(a,b,c):
        return a
    def wrong(tree):
        if isinstance(tree,int):
            return tree
        a,b,c = tree
        return evaluate(b,left) if isinstance(a,tuple) else evaluate(a,left)
    counterexample = ((0,0,0),1,0)
    refute("incorrect_deeper_recurrence",lambda:require(evaluate(counterexample,left)==wrong(counterexample),
                                                         "recursive counterexample"))
    reached,n,finished = bounded((),1)
    require(not finished and n==1 and labels(85) not in reached and labels(85) in bounded(())[0],
            "truncation control failed")
    cases["truncated_search"] = "unresolved after 1 candidate; omitted table 85 is representable"
    return cases


if __name__=="__main__":
    print(json.dumps(controls(Path(sys.argv[1])),sort_keys=True,separators=(",",":")))
