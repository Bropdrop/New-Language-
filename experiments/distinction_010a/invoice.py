"""Standalone deployment invoices under the published logical tariff."""
from collections import Counter
from . import contract as c


def bills(sources, schedules, results, sizes):
    ledger={}
    for arm in c.ARMS:
        costs=Counter()
        costs["implementation_bytes"]=sum(sizes[name] for name in c.modules(arm))
        if arm in c.BAYES:
            costs["public_prior_setup"]=sum(schedules["prior_build"].values())
        if arm in (*c.BAYES,"overlap_direct"):
            costs["overlap_setup"]=56  # 28 tests and 28 installed bits
        if arm=="topology_only":
            costs["topology_setup"]=32*6+512*18+2
        if arm not in c.LABEL_FREE:
            for row in sources[:12]:
                costs["source_acquisition"]+=24*38
                if arm in c.RAW:
                    costs["source_construction"]+=24
                    costs["source_installation"]+=24
                    costs["source_verification"]+=24
                else:
                    sub=row["submission"]
                    costs["source_construction"]+=sum(sub["work"].values())
                    costs["source_installation"]+=len(sub["encoder"])
                    costs["source_proof_bits"]+=3*len(sub["readout"])+8*len(sub["distinctions"])+8*int(sub["witness"] is not None)
                    costs["source_verification"]+=24+28*3+12*8*3+len(sub["encoder"])
                if arm.startswith("matched"):
                    costs["permutation_setup"]+=8*3+8
        for batch,res in zip(schedules["batches"],results,strict=True):
            edges=5 if batch["kind"]=="route" else 9
            ops=6 if edges==5 else 18
            plan=batch["arms"][arm]
            receipt=res["arms"][arm]
            costs["public_packet_bits"]+=1+8*edges*6
            costs["construction_and_planning"]+=sum(plan["work"].values())
            costs["schedule_installation"]+=tree_bits(plan["tree"])
            costs["observation_service"]+=36*len(receipt["queries"])
            costs["policy_dispatch"]+=1+len(receipt["queries"])
            costs["provisional_output"]+=9
            costs["target_verification"]+=8*(edges+ops+1)
            costs["corrections"]+=256*int(not receipt["exact"])
        ledger[arm]={"items":dict(costs),"total":sum(costs.values())}
    return ledger


def tree_bits(node):
    if "guess" in node:
        return 9
    return 4+sum(tree_bits(child) for child in node["branches"])
