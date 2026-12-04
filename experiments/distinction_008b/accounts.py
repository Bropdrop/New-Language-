"""Frozen lifecycle tariff. Bytes, SHA-256 compression and work are explicit proxies."""
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def hashed(size):
    return size + 64*((size+9+63)//64)


def image_cost(inventory):
    names = [line.split("  ",1)[1] for line in inventory.decode().splitlines()]
    return sum(hashed((ROOT/name).stat().st_size) for name in names)+hashed(len(inventory))


def activation(inventory):
    files = [HERE/(s+".py") for s in ("issuer","authority","registry")]
    files += [HERE.parent/"distinction_008a"/s for s in ("permit.py","bounds.py","THEOREM.md","evidence/permit.json")]
    files += [HERE.parent/"distinction_007b/evidence/design.json"]
    return Counter(fleet_code_and_evidence=8*sum(f.stat().st_size for f in files),
                   measure_image=image_cost(inventory),inventory_storage=8*(len(inventory)+32),
                   registry_state=512,load_public_scope=2*sum(f.stat().st_size for f in files[-2:]))


def insertion(item, params):
    d,p,steps,locked,table_count = (item[k] for k in ("descriptor","packet","steps","locked","tables"))
    db,symbols,all_steps,candidates = params
    search = 256+2*(d+p)+hashed(d)
    check = 256+hashed(d)
    if locked:
        search += 2*db+symbols+all_steps+27*candidates
        check += 2*db+symbols+steps+18*table_count
    # Publication rekeys the contract and hashes the actual packet; resolve again after insertion.
    return Counter(generation=search,semantic_verification=check,publication=2*hashed(d)+hashed(p)+64,
                   registry_storage=8*(d+p+64))


def delivery(item,edge_bytes):
    d,p = item["descriptor"],item["packet"]
    return Counter(client_code=8*edge_bytes,lookup=hashed(d)+64,distribution=8*(p+64),
                   client_buffers=8*(d+p+64),client_verification=hashed(d)+hashed(p)+256,
                   client_decision=129)


def retired(residents):
    return sum(576+v for v in residents.values())


def lifecycle(items,params,inventory,*,lifetime=128,uncached=False):
    if lifetime not in (1,4,16,64,128):
        raise ValueError("unsupported lifetime")
    costs = activation(inventory)
    edge_bytes = (HERE/"edge.py").stat().st_size
    residents = {}
    checkpoints = []
    generations = misses = evictions = 0
    for i,item in enumerate(items):
        rollover = i%lifetime==0
        if rollover or uncached:
            costs["invalidation"] += retired(residents)
            evictions += len(residents)
            residents.clear()
        if rollover:
            costs["version_activation"] += 256
            generations += 1
        key = item["key"]
        if key not in residents:
            residents[key] = item["descriptor"]+item["packet"]+64
            costs.update(insertion(item,params))
            misses += 1
        costs.update(delivery(item,edge_bytes))
        costs["retention"] += sum(residents.values())
        checkpoints.append(costs.total()+retired(residents))
    costs["invalidation"] += retired(residents)
    return {"ticks":dict(costs),"total":costs.total(),"prefix":checkpoints,"issued":misses,
            "evicted":evictions+len(residents),"generations":generations}
