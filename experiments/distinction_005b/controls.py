"""Adversarial controls for the charged grammar, measurements, operator test and certificates."""
from copy import deepcopy
import json
from pathlib import Path
import sys

from experiments.distinction_005a.audit import check, observations, windows
from .execute import compile_expr, run
from .learner import ticket as encode_ticket, unit
from .lower_bound import certify as lower_certificate, geometry
from .semantics import certify, instrument, meter, provenance, ticket
from .verify import PLAN, archive, read


def controls(d):
    outcomes = {}
    def rejects(name,fn):
        try:
            fn()
        except ValueError as e:
            outcomes[name] = str(e)
        else:
            raise ValueError("control unexpectedly accepted: "+name)

    _,records = archive(d)
    batches = read(PLAN)["batches"]
    t = 1<<31
    # Fixed development fixtures independent of empirical investigator success.
    raw = unit("SA"*4,8)
    submission = encode_ticket(raw)
    ticket(submission,"extended",40)
    rejects("operator_in_base",lambda:ticket(submission,"base",40))
    rejects("omitting_declaration_bits_from_price",lambda:ticket(submission,"extended",34))
    fake = deepcopy(submission)
    fake["expression"]["operator_table"] = 6
    rejects("forged_operator_definition",lambda:ticket(fake,"extended",40))
    fake = deepcopy(submission)
    fake["expression"]["divisor"] = True
    rejects("noninteger_alias",lambda:ticket(fake,"extended",40))
    for label,wire in (("truncated",submission["wire"][:-1]),("trailing",submission["wire"]+"0"),
                       ("forbidden_opcode",submission["wire"][:-2]+"11")):
        rejects(label,lambda:ticket(dict(wire=wire,expression=raw),"extended",None))
    rejects("metadata_only",lambda:ticket({"status":"verified"},"extended",40))

    log = deepcopy(records[0])
    log[0]["labels"][0] += 1
    rejects("false_population",lambda:observations(t,batches,log))
    log = deepcopy(records[0])
    log[1]["request"]["witness"] = None
    rejects("missing_observed_collision",lambda:observations(t,batches,log))
    w = observations(t,batches,records[0])
    # The added scalar vanishes at both length-15 witness endpoints.
    wrong = deepcopy(raw)
    n,weight = w["key"][:2]
    wrong["inherited"] = [[-weight,"n"],[n,"W"]]
    report,nums = certify(t,wrong,w)
    check(report["separates"] and not report["all_length_exact"] and
          [sum(nums[j] for j in windows(s)) for s in w["states"]]==w["populations"],"wrong repair fixture")
    check(nums[0]!=0,"zero ring should refute altered predictor")
    outcomes["separating_wrong_repair"] = dict(witness_predictions=w["populations"],counterexample="0",
                                               prediction=nums[0],actual=0)
    pairs,ordered,_ = geometry(batches[0])
    for i,name in ((1,"inherited_only"),(2,"one_base_direction")):
        result = lower_certificate(records[2*i][0]["labels"],pairs,ordered)
        check(result["status"]=="inconclusive","lower-bound false positive")
        outcomes[name] = result
    alias,ineffective = provenance(unit("SA",6)),provenance(unit("A",8))
    check(not alias["registered_new"] and not alias["effective_nonbase"],"alias")
    check(ineffective["registered_new"] and not ineffective["effective_nonbase"],"ineffective call")
    outcomes["xor_rename"] = alias
    outcomes["and_self"] = ineffective
    # Exercise mixed calls, operand order, small rings and exact work for every possible declaration.
    count = 0
    for table in range(16):
        p = unit("SXASAX",table)
        compiled = compile_expr(p)
        for n in range(1,5):
            for i in range(1<<n):
                s = format(i,f"0{n}b")
                actual,cost = instrument(p,s,{})
                check(actual==(run(compiled,i,n,[]),0) and cost==meter(p,n),"mixed interpreter")
                count += 1
    outcomes["mixed_interpreter_cases"] = count
    return outcomes


if __name__=="__main__":
    print(json.dumps(controls(Path(sys.argv[1])),indent=2))
