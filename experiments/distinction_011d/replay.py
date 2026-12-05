"""Reproduce pre-observation seals, execute brokers, audit costs and compare committed bytes."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from .controls import controls
from .deployment import execute
from .planning import freeze
from .verify import audit
from .wire import HERE, need, put, read


def check_hashes(folder,manifest):
    found=set()
    for line in manifest.read_text().splitlines():
        h,name=line.split("  ",1)
        need(name not in found and sha256((folder/name).read_bytes()).hexdigest()==h,"manifest mismatch: "+name)
        found.add(name)
    return found


def ledger(folder):
    m=read(folder,"model.json")
    bills=read(folder,"invoices.json")
    summary=read(folder,"audit.json")
    result={}
    for d in (1,3):
        plans=read(folder,f"plans{d}.json")
        result[str(d)]=dict(**summary[str(d)],cold_open_table_bound=plans["bridge/open/cold"]["tree"]["bound"],
            anchored_open_table_bound=plans["bridge/open/anchor0"]["tree"]["bound"],
            all_fleet_ticks=bills[f"{d}/all/1"]["total"],matched_fleet_ticks=bills[f"{d}/matched/1"]["total"],
            matched_extra_price=bills[f"{d}/matched/1"]["per_fleet"]["extra_observations"])
    return dict(source_hypotheses=len(m["survivors"]),joint_interpretations=len(m["worlds"]),
                environment_relationships=16,constructed_fixtures=len(m["probes"])-1,results=result,
                optimality="Minimum worst-case instrument price within bounded grammar, depth, authority and spend",
                independent_family_evaluation="NOT_RUN",external_families=0,experimental_model_calls=0,
                paid_inference_calls=0)


def replay():
    for manifest in ("SOURCE","EVIDENCE","DESIGN"):
        check_hashes(HERE,HERE/(manifest+".sha256"))
    baseline=check_hashes(HERE.parents[1],HERE/"BASELINE.sha256")
    inventory=read(HERE,"preservation.json")
    need(len(baseline)==inventory["unchanged"] and len(baseline)+len(inventory["updated"])==inventory["total"],
         "incomplete baseline")
    orig=HERE/"evidence"
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        freeze(folder)
        need((folder/"freeze.json").read_bytes()==(orig/"freeze.json").read_bytes(),"replanned trees differ before probes")
        execute(folder)
        put(folder,"audit.json",audit(folder))
        put(folder,"controls.json",controls(folder))
        need({p.name for p in folder.iterdir()}=={p.name for p in orig.iterdir()},"missing evidence")
        for p in folder.iterdir():
            need(p.read_bytes()==(orig/p.name).read_bytes(),"regeneration mismatch: "+p.name)
        need(ledger(folder)==read(HERE,"claim_ledger.json"),"claim ledger mismatch")
    print("011D verified adaptive relationship identification, unsupported-transfer refusals and fully charged policy comparisons.")


if __name__=="__main__":
    replay()
