"""Adversarial controls and a second calculation of the headline resource charges."""
from copy import deepcopy
from .governor import Governor
from .verify import ARMS, HORIZONS, check_report, independent


def controls(data, report):
    outcomes = {}

    def reject(name, operation, reason):
        try:
            operation()
        except ValueError as error:
            if str(error) != reason:
                raise
            outcomes[name] = {"rejected":reason}
            return
        raise AssertionError(name + " was accepted")

    def alter(name, record, key, value, operation, reason):
        old = record[key]
        try:
            record[key] = value
            reject(name, operation, reason)
        finally:
            record[key] = old

    def audit():
        independent(data)

    s = data["streams"][0]
    entry = s["tasks"][0][4]  # Governed starts on the public mixture.
    alter("clairvoyant_choice",entry,0,s["initial"],audit,"action inconsistent with prior observations")
    alter("forged_table",entry,1,entry[1]^1,audit,"incorrect release")
    alter("incomplete_oracle_trace",entry,2,entry[2][:-1],audit,"corrupt observation or wrong query")
    alter("missing_source_batch",s,"batches",s["batches"][:-1],audit,"incomplete stream")
    batch = s["batches"][0]
    alter("false_source_choice",batch,"memory",batch["memory"]^1,audit,"unearned source choice")

    changed = deepcopy(report)
    del changed["prefixes"]["all"]["129"]
    reject("missing_129_prefix",lambda:check_report(report,changed),"accounting or coverage mismatch")
    for arm,field in (("refresh","source_queries"),("governed","installs")):
        changed = deepcopy(report)
        changed["prefixes"]["all"]["512"][arm]["meters"][field] -= 1
        reject("unbilled_"+field,lambda:check_report(report,changed),"accounting or coverage mismatch")

    prices = {0:[3]*9, 1:[2]+[3]*8}
    g = Governor(prices)
    reject("feedback_before_action",lambda:g.finish({}),"no pending action")
    if g.choose() != 8:
        raise AssertionError("missing initial mixture")
    reject("overlapping_action",g.choose,"awaiting a certified result")
    reject("uncertified_feedback",lambda:g.finish({"status":"provisional"}),
           "source of feedback must be a certified task")

    def decision(gain, hurdle):
        learner = Governor(prices, hurdle=hurdle)
        for j in range(16):
            if learner.choose() != 8:
                raise AssertionError("early use of a partial block")
            learner.finish({"status":"exact_given_monotonicity","table":int(j<gain)})
        return learner.choose()

    observed = [decision(gain,hurdle) for gain,hurdle in ((0,1),(1,1),(5,6),(6,6))]
    if observed != [8,0,8,0]:
        raise AssertionError("incorrect switching threshold")
    outcomes["ties_and_margins"] = observed

    # Count actual actions directly from the wire at each prefix. No simulator prices or
    # episode metadata about which rule will come next are used to reconstruct consumption.
    for h in HORIZONS:
        for j,arm in enumerate(ARMS):
            installs = target = source = releases = 0
            for i,s in enumerate(data["streams"]):
                history = [step[j] for step in s["tasks"][:h]]
                installs += 1 + sum(a[0] != b[0] for a,b in zip(history,history[1:]))
                target += sum(len(row[2]) for row in history)
                source_stream = i
                nb = 0
                if arm == "matched":
                    source_stream = (i//8)*8 + (i+1)%8
                if arm in ("always","matched"):
                    nb = 1
                elif arm == "refresh":
                    nb = (h+127)//128
                for batch in data["streams"][source_stream]["batches"][:nb]:
                    releases += len(batch["sessions"])
                    source += sum(len(entry[1]) for entry in batch["sessions"])
            bill = report["prefixes"]["all"][str(h)][arm]
            m = bill["meters"]
            if (installs,target,source,releases) != (m["installs"],m["target_queries"],
                                                      m.get("source_queries",0),m.get("source_releases",0)):
                raise AssertionError("raw event meters disagree")
            q = source + target
            if bill["bits"]["observations"] != 5*q or bill["bits"]["install_log"] != 13*installs:
                raise AssertionError("storage price")
            ticks = 128*(q+installs) + sum(bill["work"].values()) + sum(bill["bits"].values())
            if ticks != bill["total_ticks"]:
                raise AssertionError("net resource charge")
    outcomes["second_meter_pass"] = {"arm_prefix_invoices":len(HORIZONS)*len(ARMS)}
    return outcomes
