"""Deterministic cold deployment tariff. All charges are positive proxy units."""
from collections import Counter
from .wire import HERE, encode

SOURCES=("model.py","planner.py","planning.py","wire.py","instrument.py","service.py","gate.py",
         "certify.py","pricing.py","deployment.py","../distinction_011b/machine.py",
         "../distinction_011c/independent.py")


def invoice(model,panels,model_checks,plan_checks,records,depth,repeats,matched):
    keys=[k for k in panels if not matched or k.startswith("bridge/open/anchor")]
    fixed=Counter()
    fixed["deployed_source_bytes"]=sum((HERE/n).stat().st_size for n in SOURCES)
    fixed["source_observations"]=43*len(model["source"])
    fixed["model_construction"]=sum(model["work"].values())
    fixed["independent_model_certification"]=sum(model_checks.values())
    fixed["installed_model_bits"]=8*len(encode(model))
    package={k:panels[k] for k in keys}
    fixed["plan_search"]=sum(sum(p["work"].values()) for p in package.values())
    fixed["independent_plan_certification"]=sum(sum(plan_checks[k].values()) for k in keys)
    fixed["search_memo_allocation"]=sum(96*p["work"]["subproblems"] for p in package.values())
    fixed["checker_scratch_allocation"]=sum(96*plan_checks[k].get("feasibility_calls",0)
            + 8*plan_checks[k].get("partition_checks",0) for k in keys)
    certificate={"model":model_checks,"plans":{k:plan_checks[k] for k in keys}}
    fixed["certificate_storage_and_delivery"]=9*len(encode(certificate))
    fixed["installed_plan_bits"]=8*len(encode(package))
    fixed["seal_and_distribution"]=len(encode(model))+len(encode(package))+2*32
    variable=Counter()
    metrics=Counter()
    for entry,verification in records:
        actual,req,perm,anchored,receipt=entry
        if matched and (req,perm,anchored)!=("bridge","open",True):
            continue
        outcome=receipt["outcome"]
        metrics["sessions"]+=1
        metrics[outcome["status"]]+=1
        metrics["anchors"]+=int(anchored)
        metrics["probes"]+=len(receipt["path"])
        metrics["source_port_probes"]+=sum(q==0 for q,_,_ in receipt["path"])
        metrics["unique_bridge"]+=int(len(receipt["bridges"])==1)
        variable["anchors"]+=6*anchored
        variable["extra_observations"]+=sum(price for _,_,price in receipt["path"])
        variable["session_setup"]+=1
        variable["posterior_and_decision"]+=receipt["work"]
        variable["independent_receipt_check"]+=verification
        size=len(encode(receipt))
        variable["receipt_distribution_bytes"]+=size
        variable["receipt_storage_bits"]+=8*size
        variable["installed_answer_or_refusal_bits"]+=8*len(encode(outcome))
    return dict(depth=depth,repeats=repeats,metrics_per_fleet=dict(metrics),
                fixed=dict(fixed),per_fleet=dict(variable),total=sum(fixed.values())+repeats*sum(variable.values()))
