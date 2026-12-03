"""Independent negative and classification controls. These synthetic submissions are outside the pilot."""
from copy import deepcopy
import json
from pathlib import Path
import sys

from .audit import check, provenance, same_key, site, valid, windows
from .investigator import count_program
from .verify import HERE, certificate, check_counts, observations, open_archive, read, visibility


def controls(d):
    tables,records = open_archive(d)
    batches = read(d/"plan.json")["batches"]
    result = {}

    def reject(name,reason,fn):
        try:
            fn()
        except ValueError as e:
            check(str(e)==reason,"unexpected rejection")
            result[name] = reason
        else:
            raise ValueError("negative control accepted: "+name)

    def proposal(path,table):
        return dict(status="submitted",feature=[[1,path]],inherited=[],divisor=1,operator_table=table)

    # Exercise every admissible binary operator on independent neighbouring bits.
    for t in range(16):
        p = proposal("SA",t)
        score = provenance(p)
        simple = t in (0,6,10,12)
        check(score["new_field_operators"]==int(not simple) and score["outside_base_programs"]==int(not simple),
              "binary-map closure classification")
        for s in ("00","01","10","11"):
            check(count_program(s,"SA",t)==sum(site("SA",t,[int(s[i]),int(s[1-i])]) for i in (0,1)),
                  "declared-operator semantics")
    result["operator_interface"] = dict(all_binary_definitions=16,base_equivalent=4,additional_at_field_type=12,
        alias_XOR=provenance(proposal("SA",6)),new_AND=provenance(proposal("SA",8)),
        AND_applied_to_same_signal=provenance(proposal("A",8)))
    reject("unimplemented_opcode","unsupported field expression",lambda:valid(proposal("ORACLE",None)))
    reject("unused_declaration","unused operator declaration",lambda:valid(proposal("S",8)))
    fake = dict(proposal("SXX",None),new_operator=True)
    reject("self_asserted_novelty","invalid submission schema",lambda:valid(fake))
    reject("injected_basis_import","undeclared investigator import",
           lambda:visibility((HERE/"investigator.py").read_text()+"\nimport solved_basis\n"))
    reject("withheld_literal","withheld motif literal",
           lambda:visibility((HERE/"investigator.py").read_text()+"\nexample='11??1'\n"))
    reject("partial_key_collision","false full-K collision",lambda:same_key("00000000111011","00000000110111"))
    r = deepcopy(records[0])
    r[0]["labels"][0] = (r[0]["labels"][0]+1)%16
    reject("falsified_observation","false observation",lambda:observations(tables[0],batches,r))
    reject("missing_size","incomplete reserved coverage",lambda:check_counts([1<<n for n in range(1,16)]))

    # An authored refutation independent of which pilot searches succeeded.
    t = tables[-2]
    w = observations(t,batches,records[-2])
    check(w is not None,"parity control witness")
    bad = proposal("SSSXSX",None)
    k = w["states"][0].count("1")
    bad["inherited"] = [[15,"W"],[-k,"n"]]
    details,nums,_ = certificate(t,bad,w)
    check(details["separates"] and not details["all_length_identity"] and
          [sum(nums[j] for j in windows(s)) for s in w["states"]]==w["populations"],"witness-only fit")
    result["separating_wrong_predictor"] = dict(witness=w,counterexample=["0",nums[0],0])
    return result


if __name__=="__main__":
    print(json.dumps(controls(Path(sys.argv[1])),indent=2))
