"""Mutate claims, public expressions and archived evidence. Each expected failure is checked."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

from .verify import (check, check_freeze, collision, direct, disclosures, dot, expression, load,
                     target, truth_polynomial, validate, verify_counts, weights)


def main(d):
    tables,records = check_freeze(d)
    plan = load(d,"plan.json")
    results = {}
    def reject(label, expected, fn):
        try:
            fn()
        except ValueError as exc:
            check(str(exc)==expected,"unexpected control failure: "+str(exc))
            results[label] = str(exc)
        else:
            raise ValueError("accepted negative control: "+label)

    changed = deepcopy(records[0])
    changed[0]["reply"][0] = (changed[0]["reply"][0]+1)%15
    reject("false_label","false population disclosure",lambda:disclosures(tables[0],plan,changed))
    # Fixed local table for controls, independent of pilot success. Probe omitted f2.
    table = tables[-1]
    first = {}
    for i in range(1<<14):
        s = f"{i:014b}"
        key,_ = direct(s)
        shortened = key[:-4]+key[-3:]
        t,old = first.setdefault(shortened,(s,key[-4]))
        if old!=key[-4] and target(table,s)!=target(table,t):
            break
    else:
        raise ValueError("missing partial-key control fixture")
    witness = [[s,target(table,s)],[t,target(table,t)]]
    reject("omitted_f2","false full-key collision",lambda:collision(witness,table))
    results["partial_key_fixture"] = witness
    forbidden = dict(status="submitted",witness=None,feature=[[1,"f2"]],prediction=[[1,"g"]])
    reject("renamed_inherited_feature","forbidden expression",lambda:validate(forbidden))
    forbidden["feature"] = [[1,"target(state)"]]
    reject("oracle_feature","forbidden expression",lambda:validate(forbidden))

    # Five-input monomial 11??1. The false predictor adds 14W-3n, zero at both weight-3 endpoints.
    table = sum(1<<mask for mask in range(32) if mask & 19 == 19)
    a,b = plan["diagnostic"][:2]
    w = [[s,target(table,s)] for s in (a,b)]
    _,r1,r2 = collision(w,table)
    bad = dict(status="submitted",witness=w,feature=[[1,"11??1"]],prediction=[[1,"g"],[14,"W"],[-3,"n"]])
    g,p = weights(bad)
    check(dot(g,r1)!=dot(g,r2) and [dot(p,r1),dot(p,r2)]==[v for _,v in w],"control fits witness")
    state = "0"
    check(dot(p,direct(state)[1])!=target(table,state) and expression(bad)!=truth_polynomial(table),
          "false predictor accepted")
    results["separating_feature_witness_only_fit"] = dict(witness=w,counterexample=[state,dot(p,direct(state)[1]),target(table,state)])
    reject("missing_reserved_size","missing evaluation cases",
           lambda:verify_counts([{"cases":32766},{"cases":32768}]))
    with TemporaryDirectory() as tmp:
        sandbox = Path(tmp)
        for name in ("freeze.json","plan.json","commitment.json","allocation.json","transcripts.jsonl"):
            shutil.copyfile(d/name,sandbox/name)
        path = sandbox/"transcripts.jsonl"
        lines = path.read_text().splitlines()
        item = json.loads(lines[2])
        item["terminal"]["prediction"] = [[1,"n"]]
        lines[2] = json.dumps(item)
        path.write_text("\n".join(lines)+"\n")
        reject("altered_submission","changed freeze",lambda:check_freeze(sandbox))
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    main(Path(sys.argv[1]))
