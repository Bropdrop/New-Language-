"""Test the boundaries of the diagnostic and of the numerical certificate."""
from copy import deepcopy
import json
from pathlib import Path
import sys

from .diagnose import diagnose
from .verify import audit_tables, check_complete_pairs, direct, read, require, table_value


def controls(directory):
    plan = read(directory/"basis.json")
    report = read(directory/"family.json")
    pairs = plan["pairs"]
    results = {}

    def reject(name,reason,fn):
        try:
            fn()
        except ValueError as e:
            require(str(e)==reason,"unexpected rejection: "+str(e))
            results[name] = reason
        else:
            raise ValueError("negative control accepted: "+name)

    reject("only_length_14","incomplete basis",lambda:check_complete_pairs(pairs[:3]))
    reject("repeated_direction","dependent basis",lambda:check_complete_pairs(pairs[:5]+[pairs[0]]))
    bad = deepcopy(pairs)
    bad[0]["contrast"][2] += 1
    reject("false_contrast","incorrect contrast",lambda:check_complete_pairs(bad))

    # These 004A control endpoints agree if f2 alone is removed from the full key.
    a,b = "00000000111011","00000000110111"
    ka,_ = direct(a)
    kb,_ = direct(b)
    require(ka!=kb and ka[:-4]+ka[-3:]==kb[:-4]+kb[-3:],"partial-key fixture")
    bad[0].update(a=a,b=b,key=list(ka[:-4]+ka[-3:]))
    reject("omitted_f2","unequal or truncated full key",lambda:check_complete_pairs(bad))

    and_labels = [table_value(1<<31,s) for s in plan["endpoints"]]
    for k in range(12):
        outcome = diagnose(plan,and_labels[:k])
        require(outcome==dict(status="incomplete",sufficient_at_14=k>=6,
                              next_state=plan["endpoints"][k]),"premature all-length conclusion")
    witness = diagnose(plan,and_labels)
    require(witness==dict(status="witness",endpoints=plan["endpoints"][-2:],populations=[1,0]),"missing real witness")
    results["five_way_AND"] = witness
    require(diagnose(plan,[0]*12)==dict(status="K_sufficient_at_every_positive_length"),"null diagnostic")
    results["zero_table"] = "completed null diagnostic"
    invalid = [0]*11+[16]
    reject("impossible_population","invalid population transcript",lambda:diagnose(plan,invalid))

    bad_report = deepcopy(report)
    bad_report["sufficient_at_every_length"] += 1
    reject("fabricated_table_count","incorrect table partition",lambda:audit_tables(plan,bad_report))
    return results


if __name__ == "__main__":
    print(json.dumps(controls(Path(sys.argv[1])),indent=2))
