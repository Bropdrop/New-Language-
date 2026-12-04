"""Executable controls for certification, reliance on experience and integrity."""
from copy import deepcopy
from .audit import Invalid, audit_tree, check, hull, inspect_session, inspect_training, paired
from .learner import certificate, collect
from .world import PositiveProgram, restricted_session, raw_session


def run(design, selection, targets, setup):
    out = {}

    def reject(name, fn, error, reason):
        try:
            fn()
        except error as e:
            check(str(e) == reason, name + ": unexpected rejection")
            out[name] = {"status":"rejected", "reason":reason}
            return
        raise Invalid(name + ": control accepted")

    tree = design["policies"]["minimax"]["tree"]
    program = PositiveProgram((1, 2, 4, 8))
    callback = program.observe
    reject("membership_claim_on_external_oracle", lambda: restricted_session(callback, tree),
           ValueError, "restricted broker requires a validated positive program")
    reject("invalid_program_literal", lambda: PositiveProgram((-1,)), ValueError,
           "invalid positive conjunction")
    reject("observed_order_reversal", lambda: certificate([(1,1),(3,0)], monotone=True),
           ValueError, "contradictory transcript")
    reject("over_budget", lambda: collect(callback, tree, 17), ValueError, "invalid budget")
    log, good = restricted_session(program, tree)
    missing = next(q for q in range(16) if q not in dict(log))
    bad = good["table"] ^ (1 << missing)
    check(all(y == (bad >> q & 1) for q,y in log), "flip should agree with every label")
    check(any((bad >> a & 1) > (bad >> b & 1) for a in range(16) for b in range(16)
              if a & b == a), "flip should violate the restricted contract")
    raw = certificate(log, monotone=False)
    check(raw["status"] == "provisional", "unconditional overclaim")
    out["indistinguishable_outside_contract"] = {"observations":log, "monotone_table":good["table"],
                                                 "alternative":bad, "flipped_input":missing,
                                                 "raw_status":raw["status"]}
    for budget in (0, 8, 15, 16):
        _, result = raw_session(lambda q: bad >> q & 1, budget)
        check(result["status"] == ("exact_unrestricted" if budget == 16 else "provisional"),
              "unrestricted release gate")
        if budget == 16:
            check(result["table"] == bad, "unrestricted exactness")
        else:
            lo,hi = result["completions"]
            check(lo != hi and (lo ^ hi).bit_count() == 16-budget, "raw uncertainty")
    out["unrestricted_budget_0_8_15_16"] = ["provisional"]*3 + ["exact_unrestricted"]
    hard = PositiveProgram((3,5,6,9,10,12))  # threshold of two
    partial, answer = restricted_session(hard, tree, 8)
    check(answer["status"] == "provisional" and
          tuple(answer["completions"]) == hull([2*q+y for q,y in partial]), "unresolved threshold")
    out["eight_query_threshold"] = {"observations":partial, **answer}
    completed, _ = restricted_session(hard, tree)
    for i in (3,5,6,9,10,12,1,2,4,8):
        short = [item for item in completed if item[0] != i]
        check(certificate(short, monotone=True)["status"] == "provisional", "missing boundary")
    out["deleted_boundary"] = {"unresolved":10}
    zero_prior_table = design["source"][0]
    path = setup[-1]["uniform"][zero_prior_table]
    check(hull(path) == (zero_prior_table,zero_prior_table), "zero prior silently pruned")
    out["zero_target_weight"] = {"exact_release":zero_prior_table,"observations":path}
    s = selection["episodes"][0]["sessions"][0]
    changed = deepcopy(s)
    changed["observed"][0] ^= 1
    reject("corrupt_response",lambda: inspect_session(changed,s["release"],s["observed"]),
           Invalid,"false label or query schedule")
    wrong = deepcopy(selection)
    wrong["episodes"][0]["memory"] ^= 1
    reject("unearned_source_memory",lambda: inspect_training(setup,wrong), Invalid,"unearned memory")
    wrong_eval = deepcopy(targets)
    wrong_eval["episodes"][0]["arms"]["mixture"].pop()
    reject("missing_comparator_task",lambda: paired(setup,selection,wrong_eval),
           Invalid,"target session coverage")
    wrong_eval["episodes"][0]["arms"]["mixture"] = targets["episodes"][0]["arms"]["mixture"]
    wrong_eval["episodes"][0]["arms"]["learned"][0]["release"] ^= 1
    reject("fabricated_release",lambda: paired(setup,selection,wrong_eval),Invalid,"uncertified release")
    wrong_tree = dict(design["policies"]["minimax"],tree=".")
    reject("premature_leaf",lambda: audit_tree(wrong_tree,dict.fromkeys(setup[-1]["minimax"],1),True),
           Invalid,"frozen query policy")
    return out
