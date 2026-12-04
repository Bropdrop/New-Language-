"""Fleet invoice for complete receipts, released definitions and a common cached workload."""
from collections import Counter
from . import gate,enumerator,baselines,broker

ARMS=("proof","exhaustive","raw","catalogue")


def fleet(folder):
    receipts=broker.load(folder,"receipts.json")
    submissions=broker.load(folder,"submissions.json")
    refs=broker.load(folder,"comparators.json")
    index,setup,scopes=enumerator.compile_index()
    alt=enumerator.checker(index)
    invoices={}
    for arm in ARMS:
        # Source byte price uses deployable module bundles, including unused parts of a module.
        names=["broker.py","world.py","baselines.py","price.py"]
        if arm in ("proof","exhaustive"):
            names+=["learner.py","gate.py"]
        if arm=="exhaustive":
            names.append("enumerator.py")
        costs=Counter(code_bytes=sum((broker.HERE/n).stat().st_size for n in names))
        if arm=="exhaustive":
            costs.update(index_build=sum(setup.values()),index_storage_bits=8*len(index))
        tasks=[]
        for i in range(16):
            pos=3*i+2
            rec=receipts[pos]
            sub=submissions[pos]
            rows=rec["rows"]
            costs["observations"]+=37*len(rows)
            work=Counter()
            if arm in ("proof","exhaustive"):
                payload=sub["payload"]
                d=payload["decision"]
                costs["discovery_and_proof_construction"]+=sum(payload["work"].values())
                prefix=Counter()
                gate.nine_check(rows,payload["nine"],prefix)
                costs["prefix_certificate"]+=sum(prefix.values())
                # Binding and parsing of the final release record are explicitly priced.
                bundle=d if arm=="proof" else {"program":d["program"],"status":d["status"]}
                costs["release_payload_bits"]+=8*len(broker.encode(bundle))
                pg=gate.release(rec,sub,f"{i}/16",work,alt if arm=="exhaustive" else None)
                if pg is None:
                    raise ValueError("fresh task not released")
                costs["definition_bits"]+=gate.wire_bits(pg)
                t=sum(y<<x for x,y in rows)
            else:
                ref=refs[i][arm]
                costs["discovery_and_proof_construction"]+=sum(ref["work"].values())
                pg=ref["program"]
                costs["release_payload_bits"]+=8*len(broker.encode(pg))
                t=baselines.certify(rows,arm,pg,work)
                if t is None:
                    raise ValueError("baseline failed")
                costs["definition_bits"]+=16 if arm=="raw" else 2+sum(max(1,x.bit_length()) for x in pg[1])+3*len(pg[1])
            costs["release_check"]+=sum(work.values())
            # All successful arms materialize the same dispatch table. Raw already holds it.
            costs["dispatch_build_and_store"]+=0 if arm=="raw" else 32
            outputs=[(t>>x)&1 for _ in range(4) for x in range(16)]
            costs["dispatch_and_output"]+=2*len(outputs)
            tasks.append(dict(receipt_id=rec["id"],release_check=dict(work),table=t,output_sum=sum(outputs)))
        invoices[arm]=dict(items=dict(costs),total=sum(costs.values()),tasks=tasks)
    return dict(invoices=invoices,enumeration_build=setup,description_counts=scopes)
