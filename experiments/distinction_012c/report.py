"""Aggregate paired trajectories without treating forks, goals or generations as new devices."""
from collections import Counter,defaultdict
from .cost import planning,service
from .wire import encode,require


def timing(arm,sel,pool):
    trials=sel["trials"]
    running=service(trials[0])
    best=running if sel["winning_trial"]==0 else None
    first=None
    nodes=1
    for e in sel["events"]:
        running+=planning(pool,1 if arm=="unchanged" else nodes)
        if e["status"] in ("certified","cached"):
            t=e["trial"]
            running+=2 if e["status"]=="cached" else service(trials[t])
            nodes+=1
            if best is None and t==sel["winning_trial"]:
                best=running
            if first is None and trials[t]["work"]<trials[0]["work"]:
                first=running
    require(best is not None and running<=sel["spent"],"invalid timing")
    return {"first_validation_gain":first,"first_selected_task":best}


def summarize(selections,assessments,sources):
    by_stage=defaultdict(Counter)
    paired=[]
    chronology=[]
    for s,a in zip(selections,assessments,strict=True):
        d,r,g=s["key"]
        if g==1:
            ancestry={k:[0,0] for k in ("unchanged","fixed_archive","mutable")}
            previous_gain=None
        history={}
        for name,sel in s["arms"].items():
            out=a["arms"][name]
            parent_spent,parent_cap=ancestry.get(name,ancestry["mutable"])
            history[name]={"from_genesis_spent":parent_spent+out["spent"],
                           "from_genesis_budget":parent_cap+out["budget"],
                           **timing(name,sel,sources[d]["discovery"]["proposals"])}
            key=f"{g}/{name}"
            c=by_stage[key]
            gain=out["gain"]
            c.update({"lineages":1,"wins":int(gain>0),"ties":int(gain==0),"losses":int(gain<0),
                      "parent_work":out["parent"]["work"],"child_work":out["child"]["work"],"gain":gain,
                      "complete_budget":out["budget"],"complete_spent":out["spent"],"unspent":out["unspent"],
                      "common":sum(s["funds"]["common"].values()),"learning":sel["spent"],
                      "reserved_assessment":out["assessment"],"attempts":len(sel["events"]),
                      "validated_rulesets":len(sel["trials"]),"cache_hits":sel["cache_hits"],
                      "proposal_ticks":sel["plan_ticks"],"validation_certificate_ticks":sum(
                          service(t) for t in [s["base"],*sel["trials"]]),
                      "validation_search_and_check":2*sum(t["work"] for t in [s["base"],*sel["trials"]]),
                      "validation_proof_and_check":2*sum(t["proof"] for t in [s["base"],*sel["trials"]]),
                      "resolved":sum(v is not None for v in out["child"]["words"]),
                      "excluded":out["child"]["words"].count(None),"stop_"+sel["stop"]:1})
        chronology.append({"key":s["key"],"history":history})
        if g>1:
            m=a["arms"]["mutable"]
            reset=a["arms"]["reset_meta"]
            delta=m["gain"]-reset["gain"]
            h=s["arms"]["mutable"]["root"][1]
            paired.append(dict(key=s["key"],previous_gain=previous_gain,inherited_generator=h,
                actual_gain=m["gain"],reset_meta_gain=reset["gain"],difference=delta,
                qualifies=previous_gain>0 and m["gain"]>0 and delta>0,
                complete_saving=reset["spent"]-m["spent"],
                time_to_winner_saving=history["reset_meta"]["first_selected_task"]-history["mutable"]["first_selected_task"],
                task_reset_gain=a["arms"]["reset_task"]["gain"],both_reset_gain=a["arms"]["reset_both"]["gain"]))
        previous_gain=a["arms"]["mutable"]["gain"]
        ancestry={a:[history[a]["from_genesis_spent"],history[a]["from_genesis_budget"]] for a in ancestry}
    return {"stages":dict(by_stage),"paired":paired,"history":chronology}


def ledger(report):
    groups={}
    for g in (2,3):
        pair=[p for p in report["paired"] if p["key"][2]==g]
        groups[str(g)]={"trajectories":len(pair),"positive_previous_gain":sum(p["previous_gain"]>0 for p in pair),
              "nonempty_inherited_generator":sum(bool(p["inherited_generator"]) for p in pair),
              "positive_new_gain":sum(p["actual_gain"]>0 for p in pair),
              "strict_joint_success":sum(p["qualifies"] for p in pair),
              "generator_better_tied_worse":[sum(p["difference"]>0 for p in pair),
                    sum(p["difference"]==0 for p in pair),sum(p["difference"]<0 for p in pair)],
              "less_same_more_complete_cost":[sum(p["complete_saving"]>0 for p in pair),
                    sum(p["complete_saving"]==0 for p in pair),sum(p["complete_saving"]<0 for p in pair)],
              "complete_saving_vs_reset_meta":sum(p["complete_saving"] for p in pair)}
    methods={}
    for arm in ("unchanged","fixed_archive","mutable"):
        c=Counter()
        for g in (1,2,3):
            c.update(report["stages"][f"{g}/{arm}"])
        methods[arm]=dict(c)
    return {"development_devices":4,"replicates_per_device":3,"generations":3,"distinct_device_workloads":36,
            "validation_goals":144,"reserved_goals":288,"comparators":methods,"paired":groups,
            "primary_outcome":"G1 positive reserved gain; G2 positive reserved gain and strict benefit over matched generator reset",
            "independent_family_CEI":"NOT_RUN","external_governance_deployment":"NOT_RUN",
            "experimental_model_calls":0,"paid_inference_calls":0}
