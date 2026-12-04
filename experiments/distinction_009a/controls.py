"""Falsification tests and resource cutoffs, outside prospective trial denominators."""
import ast
from copy import deepcopy
from . import investigator, prior, verify as v


def controls(folder):
    source=v.read(folder,"source.json")
    seed=(folder/"seed.txt").read_text().strip()
    worlds=v.sources(seed)
    i=next(i for i,row in enumerate(source) if row["submission"]["status"]=="constructed")
    original=source[i]
    rejected=[]
    def mutate(name,fn):
        record=deepcopy(original)
        fn(record)
        try:
            v.check_source(record,worlds[i])
        except ValueError:
            rejected.append(name)
            return
        raise AssertionError("accepted "+name)
    mutate("false observation",lambda r:r["observed"][0].__setitem__(1,1-r["observed"][0][1]))
    mutate("unequal counts",lambda r:r["submission"].update(witness=["","0"]))
    mutate("private rule metadata",lambda r:r["submission"].update(answer_table=[1,0]))
    mutate("missing residual pair",lambda r:r["submission"]["distinguishers"].pop())
    mutate("incorrect executable body",lambda r:r["submission"]["table"][0].reverse()
           if r["submission"]["table"][0][0]!=r["submission"]["table"][0][1]
           else r["submission"]["table"][0].__setitem__(0,(r["submission"]["table"][0][0]+1)%3))
    mutate("truncated wire",lambda r:r["submission"].update(wire=r["submission"]["wire"][:-1]))
    mutate("fabricated exhaustion",lambda r:r.update(submission=dict(status="resource_exhausted",
           wire=None,witness=r["submission"]["witness"],work={})))
    mutate("source observations reordered",lambda r:r["observed"].reverse())
    mem=v.read(folder,"memory.json")
    damaged=deepcopy(mem)
    damaged[i]["arms"]["learned"]=None
    try:
        v.expected_memories(seed,source,damaged)
    except ValueError:
        rejected.append("substituted memory")
    else:
        raise AssertionError("unfrozen graph")
    # Two predictors agree on the order-sensitive pair but disagree on another word.
    truth=(((1,1),(1,2),(0,1)),2)
    fake=(((1,0),(1,0)),2)
    pair=["01","10"]
    v.check([v.output(truth,w) for w in pair]==[v.output(fake,w) for w in pair]==[0,1],"control pair")
    refutation=v.compare(truth,fake)["counterexample"]
    v.check(v.output(truth,refutation)!=v.output(fake,refutation),"false repair accepted")
    seen=[]
    def query(word):
        seen.append(word)
        return v.output(truth,word)
    partial=investigator.source(query,cap=2)
    v.check(partial["status"]=="resource_exhausted" and partial["wire"] is None and len(seen)==2,"cutoff mislabeled")
    v.check_source(dict(observed=[[w,v.output(truth,w)] for w in seen],submission=partial),truth,cap=2)
    try:
        prior.compile_prior(cap=1)
    except RuntimeError as err:
        v.check("exhausted" in str(err),"wrong cutoff")
    else:
        raise AssertionError("prior cap")
    # Exchanging register names leaves the right language invariant.
    perm=(0,2,1)
    renamed=tuple(tuple(perm[t] for t in truth[0][perm[q]]) for q in range(3)),4
    v.check("closed_relation" in v.compare(truth,renamed),"state alias")
    tree=ast.parse((v.HERE/"investigator.py").read_text())
    dependencies=sorted({n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)}|
                        {a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names})
    v.check(dependencies==["collections","itertools","json","sys"],"unexpected investigator imports")
    return dict(rejected=rejected,separating_incorrect_predictor=dict(pair=pair,elsewhere=refutation),
                observed_source_cutoff=partial,prior_cutoff="resource exhausted",state_renaming="equivalent",
                investigator_imports=dependencies)
