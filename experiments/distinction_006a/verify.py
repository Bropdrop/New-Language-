"""Replay all scientific claims from the private opening and public transcripts."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
import sys

from .independent import (alphabet, bits, bounded, canonical, check_wave, inputs,
                          labels, replay_allocation, require, run, storage, truth, validate_lib)

HERE = Path(__file__).resolve().parent


def read(folder,name):
    return json.loads((folder/name).read_bytes())


def filehash(path):
    return sha256(path.read_bytes()).hexdigest()


def check_freezes(folder):
    expected = {"commitment.json":{"allocation_sha256":filehash(folder/"opening.json"),
                                    "source_manifest_sha256":filehash(HERE/"SOURCE.sha256")}}
    for name,parts in [("source_freeze.json",("commitment.json","train.json")),
                       ("submission_freeze.json",("source_freeze.json","transfer.json"))]:
        expected[name] = {p:filehash(folder/p) for p in parts}
    for name,value in expected.items():
        require(value==read(folder,name),"broken freeze "+name)


def arms(one,two):
    def swap(t):
        return {2:3,3:2,5:6,6:5,8:9,9:8}.get(t,t)
    out = dict(restart=(),wave1=one,wave2=two,sham=tuple(tuple(map(swap,p)) for p in two))
    return out|{f"remove{i}":two[:i]+two[i+1:] for i in range(len(two))}


def check_replies(ids,replies):
    require([list(labels(t)) for t in ids]==replies,"wrong observation")


def check_witness(seq,pair):
    expected = next(([i,j] for i,j in combinations(range(8),2)
                     if inputs[i][0]==inputs[j][0] and seq[i]!=seq[j]),None)
    require(pair==expected,"false or missing diagnostic")


def expanded(program,lib):
    return sum((alphabet(lib)[i] for i in program),())


@lru_cache(None)
def trees(n):
    if n==0:
        return (0,1)
    return tuple((l,r,c) for k in range(n) for l in trees(k) for r in trees(n-1-k) for c in (0,1))


def evaluate(tree,local):
    if isinstance(tree,int):
        return tree
    l,r,c = tree
    return local(evaluate(l,local),evaluate(r,local),c)


@lru_cache(None)
def tree_check(t,body):
    seq = labels(t)
    require(truth(body)==seq,"local prediction mismatch")
    def actual(a,b,c):
        return seq[a+2*b+4*c]
    def candidate(a,b,c):
        return run(body,a,(a,b,c))
    nodes = cases = 0
    for n in range(4):
        for shape in trees(n):
            require(evaluate(shape,actual)==evaluate(shape,candidate),"recursive prediction mismatch")
            nodes += n
            cases += 1
    return cases,nodes


def word_check(t,body):
    seq = labels(t)
    cases = 0
    for k in range(4):
        for letters in product(range(4),repeat=k):
            for start in (0,1):
                s = z = start
                for letter in letters:
                    b,c = letter%2,letter//2
                    s = seq[s+2*b+4*c]
                    z = run(body,z,(z,b,c))
                require(s==z,"source recurrence mismatch")
                cases += 1
    return cases


def replay(folder):
    tree_check.cache_clear()
    check_freezes(folder)
    private = read(folder,"opening.json")
    replay_allocation(private)
    train,test = read(folder,"train.json"),read(folder,"transfer.json")
    rows = []
    totals = Counter()
    unique_source,unique_target = set(),set()
    for ep,src,target in zip(private["episodes"],train,test,strict=True):
        source,targets = ep["source"],ep["targets"]
        unique_source.update(source)
        unique_target.update(targets)
        check_replies(source,src["replies"])
        check_replies(targets,target["replies"])
        first,last = [check_wave(source[:n],w) for n,w in zip((8,16),src["waves"],strict=True)]
        for t,p in zip(source,src["waves"][-1]["source_programs"],strict=True):
            totals["source_word_case_checks"] += word_check(t,tuple(p))
        totals["source_queries"] += 8*len(source)
        totals["target_queries_shared_by_arms"] += 8*len(targets)
        for wave in src["waves"]:
            totals["induction_library_scores"] += wave["libraries_scored"]
            totals["induction_search_edges"] += wave["search_edges"]
        totals["dictionary_history_bits"] += storage(first)+storage(last)
        totals["retired_definitions"] += len(set(first)-set(last))
        totals["added_at_second_checkpoint"] += len(set(last)-set(first))
        totals["source_bits_wave2"] += src["waves"][-1]["training_bits"]
        totals["source_bits_restart"] += src["waves"][-1]["restart_bits"]
        libs = arms(first,last)
        require(libs.keys()==target["arms"].keys(),"arm coverage")
        episode = {}
        for name,lib in libs.items():
            rec = target["arms"][name]
            require(rec["library"]==[list(b) for b in lib],"wrong dictionary")
            validate_lib(lib)
            paths = canonical(lib)
            possible,examined,complete = bounded(lib)
            require(complete and set(paths)==set(canonical(())),"incomplete closure")
            require(rec["edges"]==len(paths)*len(alphabet(lib)) and rec["closure"]==len(paths),"search work")
            totals["transfer_search_edges"] += rec["edges"]
            stats = Counter(dict(hard=0,easy=0,control=0,outside_closure=0,longer=0,
                                 transfer_bits=storage(lib),related_bits=storage(lib),effective_reuse=0,
                                 bounded_expressions=examined,primitive_steps_on_probes=0))
            for j,(t,proposal) in enumerate(zip(targets,rec["tasks"],strict=True)):
                y = labels(t)
                check_witness(y,proposal["witness"])
                if name=="wave2" and proposal["witness"] is not None:
                    totals["diagnosed_target_episodes"] += 1
                path = paths.get(y)
                state = "outside_closure" if path is None else "exact_at_cap" if y in possible else "requires_longer_program"
                require(proposal==dict(status=state,program=None if path is None else list(path),
                                       witness=proposal["witness"]),"incorrect submission")
                if path is None:
                    stats["outside_closure"] += 1
                    continue
                body = expanded(path,lib)
                cases,_ = tree_check(t,body)
                totals["target_tree_cases_by_arm_with_multiplicity"] += cases
                cost = bits(len(path))
                stats["transfer_bits"] += cost
                if j<12:
                    stats["related_bits"] += cost
                stats["primitive_steps_on_probes"] += 8*len(body)
                if state=="exact_at_cap":
                    stats["hard" if j<8 else "easy" if j<12 else "control"] += 1
                    if y not in bounded(())[0]:
                        require(any(i>=10 for i in path),"new fit without effective call")
                        stats["effective_reuse"] += 1
                else:
                    stats["longer"] += 1
            episode[name] = dict(stats)
        rows.append(episode)
    require(not unique_source&unique_target,"source/target overlap")
    totals["unique_source_tables"] = len(unique_source)
    totals["unique_target_tables"] = len(unique_target)
    totals["unique_target_table_expansions_executed"] = tree_check.cache_info().misses
    totals["tree_cases_actually_replayed"] = tree_check.cache_info().misses*sum(len(trees(n)) for n in range(4))
    totals["experimental_model_calls"] = totals["paid_inference_calls"] = 0
    aggregate = {}
    for name in sorted({key for row in rows for key in row}):
        combined = Counter()
        panel = [row[name] for row in rows if name in row]
        for stats in panel:
            combined.update(stats)
        aggregate[name] = dict(combined,episodes=len(panel))
    return dict(episodes=rows,aggregate=aggregate,totals=dict(totals))


if __name__=="__main__":
    folder = Path(sys.argv[1])
    print(json.dumps(replay(folder),sort_keys=True,separators=(",",":")))
