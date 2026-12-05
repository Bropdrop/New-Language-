"""Research replay of scope, independent certificates, controller work and complete invoices."""
from collections import Counter
from itertools import product
from .certify import check_panel, rebuild
from .gate import check
from .wire import HERE, encode, need, read, stamp

REQUESTS=("bridge","dispatch","zero","order")
FILES=("model planner planning wire instrument service gate certify pricing deployment").split()


def model_work(m):
    n=len(m["worlds"])
    fixture=0
    for k in range(1,5):
        from math import comb
        for factors in product((1,2),repeat=k):
            a=1
            length=0
            for f in factors:
                a*=f
                length+=a
            fixture+=comb(4,k)*(1+length)
    # All four bodies and all maps occur. Rebuild the keys of the fold memo.
    keys=set()
    for p in m["probes"]:
        stream=p["stream"]
        for g in range(16):
            x=sum(int(bool(g&(1<<j)))<<i for i,j in enumerate(stream))
            keys.add((len(stream) or 1,x))
    keys.update((6,x) for x in range(64))
    keys.update((4,x) for x in range(16))
    return dict(source_fold_steps=168*4*8,source_tests=4032*(64+8+1),fixture_construction=fixture,
                probe_symbols=n*sum(len(p["stream"]) for p in m["probes"]),
                scalar_lookups=n*(4096+2+len(m["probes"])),
                scalar_steps=4*sum(k for k,_ in keys),target_construction=n*(8*4096+12))


def checked_work(model,entry):
    _,_,_,anchored,r=entry
    probes=model["probes"]
    live=set(range(len(model["worlds"])))
    work=len(live)*(1+anchored)
    if anchored:
        live={i for i in live if probes[0]["answers"][i]==r["anchor"]}
    for q,y,_ in r["path"]:
        work+=3*len(live)+1
        live={i for i in live if probes[q]["answers"][i]==y}
    return work+3*len(live)+2


def reprice(m,plans,proofs,checked,records,matched,depth,count):
    panels={k:v for k,v in plans.items() if not matched or k.startswith("bridge/open/anchor")}
    tally=lambda o:len(encode(o))
    bundle=sum((HERE/(name+".py")).stat().st_size for name in FILES)
    bundle+=sum((HERE.parent/n).stat().st_size for n in ("distinction_011b/machine.py","distinction_011c/independent.py"))
    sources=sum(sum(p["work"].values()) for p in panels.values())
    audits=sum(sum(checked[k].values()) for k in panels)
    fixed=dict(deployed_source_bytes=bundle,source_observations=2752,model_construction=sum(model_work(m).values()),
               independent_model_certification=sum(proofs.values()),installed_model_bits=8*tally(m),
               plan_search=sources,independent_plan_certification=audits,
               search_memo_allocation=96*sum(p["work"]["subproblems"] for p in panels.values()),
               checker_scratch_allocation=sum(96*checked[k].get("feasibility_calls",0)+8*checked[k].get("partition_checks",0)
                                              for k in panels),
               certificate_storage_and_delivery=9*tally({"model":proofs,"plans":{k:checked[k] for k in panels}}),
               installed_plan_bits=8*tally(panels),seal_and_distribution=tally(m)+tally(panels)+64)
    variable=Counter()
    metrics=Counter()
    for e,verification in records:
        _,req,perm,anchored,r=e
        if matched and not (anchored and req=="bridge" and perm=="open"):
            continue
        metrics.update(["sessions",r["outcome"]["status"]])
        metrics["probes"]+=len(r["path"])
        metrics["anchors"]+=int(anchored)
        metrics["source_port_probes"]+=sum(1 for q,_,_ in r["path"] if q==0)
        metrics["unique_bridge"]+=len(r["bridges"])==1
        variable["anchors"]+=6*int(anchored)
        variable["extra_observations"]+=sum(m["probes"][q]["price"] for q,_,_ in r["path"])
        variable["session_setup"]+=1
        variable["posterior_and_decision"]+=r["work"]
        variable["independent_receipt_check"]+=verification
        variable["receipt_distribution_bytes"]+=tally(r)
        variable["receipt_storage_bits"]+=8*tally(r)
        variable["installed_answer_or_refusal_bits"]+=8*tally(r["outcome"])
    return dict(depth=depth,repeats=count,metrics_per_fleet=dict(metrics),fixed=fixed,per_fleet=dict(variable),
                total=sum(fixed.values())+count*sum(variable.values()))


def audit(folder):
    need(stamp(folder)==read(folder,"freeze.json"),"freeze mismatch")
    m=read(folder,"model.json")
    model_checks=rebuild(m)
    need(model_work(m)==m["work"],"model work")
    certificates=read(folder,"proof_work.json")
    need(certificates["model"]==model_checks,"unpriced model verification")
    bills=read(folder,"invoices.json")
    invoice_keys=set()
    summary={}
    for depth in (1,3):
        plans=read(folder,f"plans{depth}.json")
        checked={k:check_panel(m,k,plans[k],depth) for fields in product(REQUESTS,("open","masked"),("cold","anchor0","anchor1"))
                 for k in ["/".join(fields)]}
        need(set(plans)==set(checked) and checked==certificates["plans"][str(depth)],"plan or check scope")
        roster=list(product(range(len(m["worlds"])),REQUESTS,("open","masked"),(False,True)))
        records=read(folder,f"sessions{depth}.json")
        need(len(records)==len(roster),"missing session")
        result=Counter()
        refusal=Counter()
        paths=Counter()
        for expected,(entry,units) in zip(roster,records,strict=True):
            need(tuple(entry[:4])==expected,"changed hidden roster")
            need(check(m,plans,entry,depth)==units and checked_work(m,entry)==entry[-1]["work"],"execution or gate cost")
            h,req,perm,anchored,r=entry
            correct=m["targets"][req]["values"][m["targets"][req]["labels"][h]]
            if r["outcome"]["status"]=="certified":
                need(r["outcome"]["value"]==correct,"incorrect actual target")
                result["correct"]+=1
            else:
                result["refused"]+=1
                refusal[r["outcome"]["reason"]]+=1
            paths[len(r["path"])]+=1
        for matched,repeats in product((False,True),(1,100)):
            k=f"{depth}/"+("matched" if matched else "all")+f"/{repeats}"
            invoice_keys.add(k)
            need(reprice(m,plans,model_checks,checked,records,matched,depth,repeats)==bills[k],"incomplete invoices")
        summary[str(depth)]=dict(correct=result["correct"],wrong=0,refused=result["refused"],
                                 refusals=dict(refusal),extra_queries={str(k):v for k,v in paths.items()})
    need(invoice_keys==set(bills),"invoice scope")
    return summary
