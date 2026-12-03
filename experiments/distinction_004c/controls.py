"""Focused mutations of the census, diagnosis, submission, forecasts and allocation freeze."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

from .learner import ExactSystem, fit
from .verify import (archive, audit_plan, certify, coverage, direct, disclosed, grammar,
                     read, require)


def controls(d):
    p = read(d/"plan.json")
    costs = audit_plan(p)
    tables,records = archive(d)
    results = {}

    def reject(label,reason,fn):
        try:
            fn()
        except ValueError as exc:
            require(str(exc)==reason,"unexpected control disposition: "+str(exc))
            results[label] = reason
        else:
            raise ValueError("accepted invalid claim: "+label)

    r = deepcopy(records[0])
    r[0]["labels"][0] = (r[0]["labels"][0]+1)%15
    reject("false_disclosure","corrupted population",lambda:disclosed(tables[0],p["states"],r))
    missing = deepcopy(p)
    missing["states"].pop()
    reject("truncated_schedule","incomplete schedule or false candidate record",lambda:audit_plan(missing))
    missing = deepcopy(p)
    missing["prefix_rank"] -= 1
    reject("false_rank","false prefix rank",lambda:audit_plan(missing))
    reject("dependent_columns","singular public design",lambda:ExactSystem([[1,1],[2,2]]))

    # 004A's known partial-key fixture. Even the two true labels cannot certify a full-K collision.
    from experiments.distinction_004b.verify import check_complete_pairs
    pairs = read(Path(__file__).resolve().parent.parent/"distinction_004b/evidence/basis.json")["pairs"]
    a,b = "00000000111011","00000000110111"
    ka,kb = direct(a)[0],direct(b)[0]
    require(ka!=kb and ka[:-4]+ka[-3:]==kb[:-4]+kb[-3:],"f2 control fixture")
    pairs[0].update(a=a,b=b,key=list(ka[:-4]+ka[-3:]))
    reject("omitted_f2","unequal or truncated full key",lambda:check_complete_pairs(pairs))

    t,record = tables[-1],records[-1]  # predeclared five-input AND control
    w = disclosed(t,p["states"],record)
    good = record[2]["submission"]
    bad = deepcopy(good)
    bad["coefficients"][-1] *= -1
    reject("wrong_sign","incorrect canonical vector",lambda:certify(t,bad,w,p,costs))
    bad = deepcopy(good)
    bad["feature"] = [[1,"oracle(state)"]]
    reject("forbidden_feature","invalid grammar",lambda:grammar(bad,True))
    bad = deepcopy(good)
    # 5W−3n vanishes at both weight-nine length-15 witness endpoints.
    bad["predictor"] += [[5,"W"],[-3,"n"]]
    require(all(5*s.count("1")==3*len(s) for s in w["states"]),"witness-only fit fixture")
    reject("separating_feature_wrong_predictor","incorrect executable polynomial",lambda:certify(t,bad,w,p,costs))
    results["witness_only_fit_counterexample"] = dict(state="0",submitted=-3,true=0)
    reject("omitted_reserved_length","incomplete finite domain",lambda:coverage([1<<i for i in range(1,16)],[0]*15))
    labels = record[0]["labels"]+record[1]["labels"]
    labels[12] += 1
    result = fit(p["states"],labels,w)
    require(result["status"]=="out_of_contract","nonintegral repair silently accepted")
    results["nonintegral_fit"] = result
    with TemporaryDirectory() as tmp:
        shadow = Path(tmp)
        for name in ("allocation.json","commitment.json","transcripts.jsonl","freeze.json","plan.json"):
            shutil.copyfile(d/name,shadow/name)
        obj = read(shadow/"freeze.json")
        obj["submissions"][0] = "0"*64
        (shadow/"freeze.json").write_text(json.dumps(obj))
        reject("changed_submission_hash","changed joint freeze",lambda:archive(shadow))
    return results


if __name__=="__main__":
    print(json.dumps(controls(Path(sys.argv[1])),indent=2))
