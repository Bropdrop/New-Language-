"""Contract, training chronology, numerical bound and independent accounting controls."""
from math import isqrt
from . import audit
from .adaptive import Adaptive, fit


def checks(data, result):
    out = {}
    design,pool,weights,paths,lens,fees = audit.public()
    spread = max(max(x)-min(x) for x in fees.values())
    source = data["streams"][0]
    _,truth = audit.allocation(data["seed"],source["profile"],source["i"],pool,weights)

    def inspect():
        audit.audit_stream(source,truth,paths,lens,fees,spread)

    def reject(label, operation, reason):
        try:
            operation()
        except ValueError as error:
            if str(error) != reason:
                raise
            out[label] = reason
            return
        raise AssertionError(label + " accepted")

    def alter(label, obj, i, replacement, reason):
        old = obj[i]
        try:
            obj[i] = replacement
            reject(label,inspect,reason)
        finally:
            obj[i] = old

    row = source["tasks"][0][0]
    alter("future_action",row,0,0,"noncausal dispatch")
    alter("fabricated_release",row,1,row[1]^1,"incorrect release")
    alter("short_witness",row,2,row[2][:-1],"corrupt observation or wrong query")
    h = source["blocks"][5][0]
    alter("changed_hurdle",h,0,h[0]+1,"unearned threshold or plan")
    alter("missing_comparator",source["tasks"],2,source["tasks"][2][:-1],"missing comparator")
    model = Adaptive(lens,fees)
    reject("feedback_without_decision",lambda:model.finish({}),"completed certified action required")
    model.choose()
    reject("overlapping_query",model.choose,"action unavailable")
    reject("provisional_feedback",lambda:model.finish({"status":"provisional","table":truth[0]}),
           "completed certified action required")

    # Positive delta makes switching wasteful; negative delta makes it profitable.
    examples = [(2,159),(3,95),(9,-28),(15,-180)]
    audit.require(fit(examples)==audit.best_threshold(examples)==4, "empirical threshold")
    audit.require(fit([(3,-5),(9,-10)])==1 and fit([(2,0),(8,0)])==1, "threshold tie rule")
    out["signed_training"] = {"optimal_hurdle":4,"zero_feedback_hurdle":1}

    # Exhaust the one-step change in the bridge potential for every public fee row
    # and old/new pair of incumbents, independent of the behavior of the trained policy.
    largest_agree = largest_any = -10**9
    for old_a in range(9):
        for old_e in range(9):
            bridge = 141*(old_a!=old_e)
            for new_a in range(9):
                for new_e in range(9):
                    delta = 141*((new_a!=old_a)-(new_e!=old_e)+(new_a!=new_e)) - bridge
                    worst = delta + max(f[new_a]-f[new_e] for f in fees.values())
                    largest_any = max(largest_any,worst)
                    if new_a==new_e:
                        largest_agree = max(largest_agree,worst)
    audit.require(largest_agree==0 and largest_any<=spread+282,"transition potential violated")
    out["one_step_lemma"] = {"cases":9**4*len(fees),"max_on_agreement":largest_agree,
                            "max_on_arbitrary_move":largest_any,"proved_ceiling":spread+282,
                            "resync_without_bridge_can_add":141}

    # Recompute bills from wire data; check primary and stress separately at each prefix.
    verified = 0
    for cohort, records in (("primary",data["streams"][:32]),("stress",data["streams"][32:])):
        for horizon in audit.HORIZONS:
            final = result["cohorts"][cohort]["prefixes"][str(horizon)]
            for j,arm in enumerate(audit.ARMS):
                q = installs = 0
                for stream in records:
                    prior = None
                    for task in stream["tasks"][:horizon]:
                        action, _, trace = task[j]
                        installs += action!=prior
                        q += len(trace)
                        prior = action
                bill = final["bills"][arm]
                audit.require((q,installs)==(bill["queries"],bill["installs"]),"unbilled wire activity")
                total = 128*(q+installs) + sum(bill["bits"].values())+sum(bill["work"].values())
                audit.require(total==bill["total_ticks"],"tariff mismatch")
                verified += 1
            independent_limit = len(records)*(spread+282+141*(1+isqrt(horizon-1)))
            audit.require(independent_limit==final["operating_bound"],"wrong comparator bound")
    out["independent_wire_invoices"] = verified
    return out
