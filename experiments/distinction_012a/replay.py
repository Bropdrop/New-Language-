from pathlib import Path
from tempfile import TemporaryDirectory
from .controls import controls
from .cost import invoices
from .experiment import freeze,run
from .verify import audit
from .wire import EVIDENCE,HERE,ROOT,digest,need,read,save


def results(folder):
    checked = audit(folder)
    bills = invoices(folder)
    save(folder,"audit.json",checked)
    save(folder,"invoices.json",bills)
    save(folder,"controls.json",controls(folder))
    sessions = read(folder,"sessions.json")
    win = loss = tie = savings = skipped = lookups = 0
    for s in sessions:
        for (_,a),(_,b) in zip(s["arms"]["original"],s["arms"]["learned"]):
            u = a["index"]-b["index"]
            delta = sum(a.values())-sum(b.values())
            need(u>=0 and delta==7*u-b["filter"],"search difference identity")
            skipped += u
            lookups += b["filter"]
            savings += delta
            win += delta>0
            loss += delta<0
            tie += delta==0
    return {"development_apparatuses":4,"requests":144,"equations":sum(x["valid_rules"][0] for x in checked),
            "solved":sum(x["solved"] for x in checked),"excluded":sum(x["excluded"] for x in checked),
            "distinct_new_device_concepts":sum(x["distinct_new_concepts"] for x in checked),
            "avoided_candidates":skipped,"filter_lookups":lookups,"cold_search_work_saved":savings,
            "cold_work_reduced_tied_increased":[win,tie,loss],"fleet_ticks":{a:b["total"] for a,b in bills["bills"].items()},
            "independent_family_evaluation":"NOT_RUN","experimental_model_calls":0,"paid_inference_calls":0}


def check(base,manifest):
    paths=set()
    for line in (HERE/manifest).read_text().splitlines():
        h,name=line.split("  ",1)
        need(name not in paths and h==digest((base/name).read_bytes()),"manifest mismatch "+name)
        paths.add(name)
    return paths


def replay():
    prior=check(ROOT,"BASELINE.sha256")
    inventory=read(HERE,"preservation.json")
    need(len(prior)==inventory["unchanged"] and len(prior)+len(inventory["updated"])==inventory["total"],"inventory")
    check(HERE,"DESIGN.sha256")
    check(HERE,"SOURCE.sha256")
    names=check(HERE,"EVIDENCE.sha256")
    need(names=={"evidence/"+p.name for p in EVIDENCE.iterdir()},"evidence scope")
    with TemporaryDirectory() as temp:
        folder=Path(temp)
        freeze(folder)
        need((folder/"freeze.json").read_bytes()==(EVIDENCE/"freeze.json").read_bytes(),"changed learning")
        run(folder)
        need((folder/"seal.json").read_bytes()==(EVIDENCE/"seal.json").read_bytes(),"changed submissions")
        need(results(folder)==read(HERE,"claim_ledger.json"),"claim ledger")
        need(set(p.name for p in folder.iterdir())==set(p.name for p in EVIDENCE.iterdir()),"file scope")
        for p in folder.iterdir():
            need(p.read_bytes()==(EVIDENCE/p.name).read_bytes(),"replay mismatch "+p.name)
    print("012A verified learned search identities, 144 requests, least solutions, exclusions and costs.")


if __name__=="__main__":
    replay()
