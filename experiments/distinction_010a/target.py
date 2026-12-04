"""Staged target worker. Its JSON-lines interface accepts only public board data and assigned memory."""
from collections import Counter
from functools import lru_cache
import json
import sys
import contract as c
import distribution as dist
import policy
import wire


@lru_cache(None)
def topology():
    result={}
    for kind,edges in (("route",5),("assignment",9)):
        accepted=sum(dist.combine(kind,[(mask>>j)&1 for j in range(edges)]) for mask in range(1<<edges))
        result[kind]=int(accepted>(1<<(edges-1)))
    return result


def memory_mask(arm,m,work):
    if arm in c.RAW:
        values=[tuple(m["raw"][i:i+3]) for i in range(0,24,3)]
        work["raw_read_bits"]+=24
    else:
        values,steps=wire.decode(m["encoder"])
        work["wire_read_bits"]+=len(m["encoder"])
        work["encoder_decisions"]+=steps
        if arm.startswith("matched"):
            perm=m["remap"]
            values=[values[t] for t in perm]
            work["remap_lookups"]+=8
    work["memory_equality_tests"]+=28
    return wire.relation(values)


def compile_arm(arm,m,kind,boards,hist,shared_work,overlap):
    work=Counter()
    if arm in c.LABEL_FREE and m is not None:
        raise ValueError("source-free policy received memory")
    if arm=="topology_only":
        # These two modal bits are computed from all independent-edge configurations at deployment.
        v=255*topology()[kind]
        work["topology_readout"]=1
    elif arm in ("overlap_direct","source_free","free_probe_map"):
        v=overlap
    else:
        v=dist.point(kind,boards,memory_mask(arm,m,work),work)
    if arm in c.DIRECT:
        return dict(tree={"guess":v},work=dict(work))
    work.update(shared_work)
    factor=3 if arm in c.LABEL_FREE else 1
    mass={s:w*factor for s,w in hist.items()}
    work["mixture_entries"]+=len(mass)+1
    mass[overlap]=mass.get(overlap,0)+dist.TOTAL
    if arm not in c.LABEL_FREE:
        mass[v]=mass.get(v,0)+2*dist.TOTAL
        work["mixture_entries"]+=1
    report=policy.plan(mass,0 if arm=="free_probe_map" else 36)
    work.update(report["work"])
    report["work"]=dict(work)
    return report


if __name__=="__main__":
    arm=sys.argv[1]
    if arm not in c.ARMS:
        raise SystemExit("invalid arm")
    for line in sys.stdin:
        m,kind,boards,hist,shared,overlap=json.loads(line)
        result=compile_arm(arm,m,kind,boards,dict(hist),shared,overlap)
        print(json.dumps(result,sort_keys=True,separators=(",",":")),flush=True)
