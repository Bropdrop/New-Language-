"""Focused attacks on the distinction between unsuccessful search and impossibility."""
from copy import deepcopy
import json
from pathlib import Path
import sys

from experiments.distinction_005a.audit import check, observations
from experiments.distinction_005b.learner import ticket as encode, unit
from experiments.distinction_005b.semantics import certify, provenance, ticket
from .audit import build, verify_coverage
from .investigator import coverage, select
from .verify import PLAN, archive, outcome, read


def run(d):
    results = {}
    def rejects(name,f):
        try:
            f()
        except ValueError as err:
            results[name] = str(err)
        else:
            raise ValueError("accepted adversarial control "+name)

    tables,logs = archive(d)
    diag,cal = read(PLAN)["batches"]
    geom = build(diag)
    # Known control outside the sampled worlds. Deliberately withhold the trivial W submission.
    labels = [s.count("1") for s,_ in diag]
    proof = json.loads(json.dumps(coverage(diag,labels)))
    check(verify_coverage(geom,labels,proof)==(False,False),"identity excluded")
    check(outcome(None,False)=="unresolved_search","missing fit credited as proof")
    results["withheld_identity_solution"] = outcome(None,False)
    partial = coverage(diag,labels,limit=0)
    check(partial["status"]=="coverage_exhausted" and verify_coverage(geom,labels,partial)==(False,False),
          "partial coverage credited")
    results["zero_work_budget"] = partial["status"]
    broken = deepcopy(proof)
    broken["tables"].pop()
    rejects("omitted_operator",lambda:verify_coverage(geom,labels,broken))
    broken = deepcopy(proof)
    broken["tables"][8]["digest"] = "0"*64
    rejects("forged_coverage_set",lambda:verify_coverage(geom,labels,broken))
    broken = deepcopy(proof)
    broken["tables"][0]["excluded"] = True
    rejects("forged_base_impossibility",lambda:verify_coverage(geom,labels,broken))
    broken = deepcopy(proof)
    broken["pairs"][0].reverse()
    rejects("wrong_contrast_projection",lambda:verify_coverage(geom,labels,broken))
    rejects("impossibility_with_exact_fit",lambda:outcome(dict(exact=True),True))
    false = deepcopy(logs[0])
    false[0]["labels"][0] += 1
    rejects("fabricated_observation",lambda:observations(tables[0],[diag,cal],false))
    p = encode(unit("SASASASA",8))
    rejects("free_operator_declaration",lambda:ticket(p,"extended",34))
    rejects("operator_in_raised_base",lambda:ticket(p,"base",256))
    # XOR is a rename; AND applied to a field and itself is also ineffective.
    for code,t in (("SA",6),("A",8)):
        term = encode(unit(code,t))
        check(not provenance(term["expression"])["effective_nonbase"] and
              select(None,term,None,True,dict(status="covered",tables=[{"excluded":True}]))=="unresolved",
              "false registration")
    results["alias_and_ineffective_call"] = "both withheld"
    check(select(None,p,None,True,proof)=="unresolved","necessity without proof")
    results["unproved_advantage"] = "registration withheld"
    wrong = certify(0,p["expression"],None)[0]
    check(not wrong["all_length_exact"],"incorrect target certified")
    results["wrong_world_repair"] = "refuted by polynomial"
    return results


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),indent=2))
