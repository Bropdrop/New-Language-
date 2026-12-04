"""Independent reconstruction of diagnoses, schedules, releases and economic outcomes."""
import argparse
from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path

from . import independent as v, contract as c, invoice

HERE=Path(__file__).resolve().parent


def read(folder,file):
    return json.loads((folder/file).read_text())


def check_hashes(folder,manifest):
    for line in (folder/manifest).read_text().splitlines():
        digest,name=line.split("  ")
        v.eq(sha256((folder/name).read_bytes()).hexdigest(),digest,"digest "+name)


def wire_costs(arm,src):
    if arm in c.RAW:
        return {"raw_read_bits":24,"memory_equality_tests":28}
    if arm in c.LABEL_FREE:
        return {}
    out=dict(wire_read_bits=len(src["encoder"]),encoder_decisions=src["decisions_on_domain"],memory_equality_tests=28)
    if arm.startswith("matched"):
        out["remap_lookups"]=8
    return out


def search_work(hist):
    # Count every ordered feasible prefix, including paths reached in multiple orders.
    work=Counter()
    front=[(set(),hist)]
    for depth in range(3):
        nxt=[]
        for used,bag in front:
            work["posterior_states"]+=1
            work["leaf_vector_visits"]+=len(bag)
            if depth==2 or len(bag)==1:
                continue
            for i in set(range(8))-used:
                work["probe_vector_visits"]+=len(bag)
                one={y for y in bag if y&(1<<i)}
                if 0<len(one)<len(bag):
                    nxt.extend([(used|{i},one),(used|{i},set(bag)-one)])
        front=nxt
    return work


def check_batch(batch,truth_rel,condition,src,perms):
    kind,boards=batch["kind"],batch["boards"]
    base=v.histogram(kind,boards)
    out=v.output(kind,boards,truth_rel)
    near=v.output(kind,boards,v.NEAR)
    public=Counter()
    edges,ops=(5,6) if kind=="route" else (9,18)
    for j in range(8):
        n=len({i%2**j for i in base})
        public["hypothesis_word_ops"]+=65*(edges+ops+1+2*n)
    public["mass_word_ops"]=4*65*len(base)
    point={"point_edge_tests":edges*8,"point_gate_ops":ops*8}
    receipts={}
    cache={}
    v.eq(set(batch["arms"]),set(c.ARMS),"arm coverage")
    for arm in c.ARMS:
        plan=batch["arms"][arm]
        work=Counter(wire_costs(arm,src))
        if arm=="topology_only":
            values=v.topology(kind)
            pred=255*int(2*sum(values)>len(values))
            work["topology_readout"]+=1
        elif arm in c.LABEL_FREE:
            pred=near
            work.update(point)
        else:
            classes=src["classes"]
            if arm.startswith("matched"):
                classes=[classes[j] for j in perms[int(arm[-1])]]
            pred=v.output(kind,boards,v.relation(classes))
            work.update(point)
        if arm in c.BAYES:
            if arm not in c.LABEL_FREE:
                work.update(point)
            work.update(public)
            mass=Counter({y:w*(3 if arm in c.LABEL_FREE else 1) for y,w in base.items()})
            mass[near]+=115920
            if arm not in c.LABEL_FREE:
                mass[pred]+=231840
            work["mixture_entries"]+=len(base)+1+int(arm not in c.LABEL_FREE)
            price=0 if arm=="free_probe_map" else 36
            key=(price,tuple(sorted(mass.items())))
            if key not in cache:
                loss,tree=v.optimal(mass,price)
                cache[key]=loss,tree,search_work(mass)
            loss,tree,bill=cache[key]
            work.update(bill)
            v.eq((plan["risk_numerator"],plan["mass"],plan["fee"]),(loss,463680,price),"expected risk")
        else:
            tree={"guess":pred}
        v.eq(plan["tree"],tree,"precommitted decision schedule or memory")
        v.eq(plan["work"],dict(work),"planning invoice")
        guess,asked=v.observe(tree,out)
        wrong=[i for i in range(8) if ((guess^out)>>i)&1]
        receipts[arm]=dict(prediction=guess,queries=asked,exact=not wrong,refuted_indices=wrong,
                           certified_release=out)
    return dict(block=batch["block"],kind=kind,condition=condition,truth=out,arms=receipts)


def reconstruct(folder):
    check_hashes(folder,"source.sha256")
    check_hashes(folder,"target.sha256")
    seed=(folder/"seed.txt").read_text().strip()
    v.eq(sha256(bytes.fromhex(seed)).hexdigest(),(folder/"commitment.txt").read_text().strip(),"allocation commitment")
    sources=read(folder,"sources.json")
    memory=read(folder,"memory.json")
    schedules=read(folder,"schedules.json")
    worlds=v.sources(seed)
    summaries=[]
    for world,row in zip(worlds,sources,strict=True):
        v.eq(row["labels"],[(x//2**j)%2 for x in world for j in range(3)],"source receipt")
        summaries.append(v.audit_source(row["labels"],row["submission"]))
    v.eq(len(memory),12,"memory count")
    v.eq(schedules["prior_build"],dict(catalogue_class_cells=4154*8,catalogue_pair_tests=4154*28,
                                       catalogue_installed_bits=4154*28),"public prior construction")
    actual=iter(schedules["batches"])
    results=[]
    for b,m in enumerate(memory):
        sub=sources[b]["submission"]
        perms=[v.Stream(seed,f"control/{b}/{j}").order(8) for j in range(4)]
        v.eq(m,dict(raw=sources[b]["labels"],encoder=sub["encoder"],permutations=perms),"retained memory")
        for kind,boards,condition,rel in v.tasks(seed,b,worlds[b]):
            batch=next(actual,None)
            if batch is None:
                raise ValueError("missing target batch")
            v.eq((batch["block"],batch["kind"],batch["boards"]),(b,kind,boards),"public batch identity")
            results.append(check_batch(batch,rel,condition,sub,perms))
    v.eq(next(actual,None),None,"extra batches")
    v.eq(read(folder,"opening.json"),results,"decision receipt mismatch")
    sizes={name:(HERE/name).stat().st_size for a in c.ARMS for name in c.modules(a)}
    ledger=invoice.bills(sources,schedules,results,sizes)
    stats={}
    for arm in c.ARMS:
        counts=defaultdict(lambda:[0,0,0])
        for r in results:
            item=r["arms"][arm]
            for group in ("all",r["kind"],r["condition"],r["kind"]+"/"+r["condition"],"block/"+str(r["block"])):
                entry=counts[group]
                entry[0]+=item["exact"]
                entry[1]+=1
                entry[2]+=len(item["queries"])
        stats[arm]=dict(counts)
        v.eq(ledger[arm]["items"]["corrections"],256*(96-counts["all"][0]),"correction price")
        v.eq(ledger[arm]["items"]["observation_service"],36*counts["all"][2],"observation price")
    return dict(source=summaries,results=results,counts_exact_assigned_probes=stats,tariff=ledger,
                module_bytes=sizes,audit=dict(source_worlds=16,source_context_answers=384,source_tree_templates=192,
                target_batches=96,decisions_per_arm=768,scored_policies=1152,prior_partition_batch_pairs=96*4140,
                graph_truth_table_entries=544,verified_releases=1152,experimental_model_calls=0,paid_inference_calls=0))


def encoded(data):
    return (json.dumps(data,sort_keys=True,separators=(",",":"))+"\n").encode()


def verify(folder,*,write=False):
    report=reconstruct(folder)
    dest=folder/"report.json"
    if write:
        dest.write_bytes(encoded(report))
    else:
        v.eq(dest.read_bytes(),encoded(report),"scored receipts, scope or invoice")
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    print(verify(args.folder,write=args.write)["audit"])
