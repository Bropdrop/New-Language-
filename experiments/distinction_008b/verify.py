"""Independent byte-level binding, economic certificate, workload and release replay."""
import hashlib
import json
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from experiments.distinction_007d import audit as prior, economics
from experiments.distinction_008a import verify as old
from . import accounts

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
require = prior.require
encode = old.encode


def public(folder):
    design,pool,weights,paths,lengths,fees = prior.public()
    image = (folder/"image.sha256").read_bytes()
    pins = {}
    for line in image.decode().splitlines():
        digest,file = line.split("  ")
        require(file not in pins and hashlib.sha256((ROOT/file).read_bytes()).hexdigest()==digest,"image integrity")
        pins[file] = digest
    expected = {f"experiments/distinction_{part}/{f}" for part,files in {
        "007b":("learner.py","world.py","evidence/design.json"),"007c":("governor.py","prices.py"),
        "007d":("adaptive.py","economics.py"),"007e":("price_only.py",),
        "008a":("THEOREM.md","bounds.py","permit.py","evidence/permit.json"),
        "008b":("wire.py","host.py","edge.py","issuer.py","authority.py","registry.py","PROTOCOL.md")}.items() for f in files}
    require(set(pins)==expected and list(pins)==sorted(expected),"incomplete runtime identity")
    identity = hashlib.sha256(image).digest()
    groups = defaultdict(list)
    for t in sorted(pool):
        row = lengths[t]
        groups[tuple(i for i,v in enumerate(row) if v==min(row))].append(t)
    permitted = groups[min(groups,key=lambda k:(-len(groups[k]),k))]
    tree_bytes = sum(len(design["policies"][k]["tree"]) for k in (*map(str,range(8)),"mixture"))
    params = (prior.DESIGN.stat().st_size,tree_bytes,sum(sum(lengths[t]) for t in pool),len(pool))
    plan = json.loads((folder/"schedule.json").read_bytes())
    require(len(plan["visits"])==256 and len(plan["packages"])==8,"schedule scope")
    items = []
    for i,(pin,published,active) in enumerate(plan["visits"]):
        epoch = 1+i//128
        locked = i%4 in (1,2)
        tariff = 8192 if i%4 in (1,3) else 128
        support = (permitted if epoch==1 else permitted[:-1]) if locked else sorted(pool)
        expected_live = (b"VCB1"+epoch.to_bytes(2,"big")+b"\x01"+(96).to_bytes(2,"big")
                         +tariff.to_bytes(2,"big")+bytes([int(locked)])+identity+bytes([len(support)])
                         +b"".join(t.to_bytes(2,"big") for t in support))
        blob = plan["packages"][pin]
        live,packet = bytes.fromhex(blob["contract"]),bytes.fromhex(blob["proof"])
        require(live==expected_live,"live contract mismatch")
        key = hashlib.sha256(live).digest()
        require(bytes.fromhex(pin)==key+hashlib.sha256(packet).digest(),"unearned pin")
        upper = old.interval(1,96,tariff,locked)["high"]
        rows = bytes(v for t in support for v in lengths[t]) if locked else b""
        require(packet==b"PCB1"+key+upper.to_bytes(4,"big",signed=True)+rows,"false economic or depth proof")
        require(blob["checked_steps"]==sum(rows) and published==(i%128<4),"admission steps or miss")
        require(active==(upper>0 and tariff==8192),"wrong frozen action")
        items.append(dict(key=key.hex(),pin=pin,descriptor=len(live),packet=len(packet),tables=len(support),
                          steps=sum(rows),locked=locked,tariff=tariff,active=active,support=support))
    return (design,pool,weights,paths,lengths,fees),items,params,image


def audit(folder):
    (design,_,weights,paths,lengths,fees),items,params,image = public(folder)
    seed = (folder/"seed.txt").read_text().strip()
    require(len(bytes.fromhex(seed))==32,"seed length")
    records = old.read_gzip(folder/"sessions.json.gz")
    require(len(records)==256,"missing deployment")
    setups = {a:economics.setup(a,design,paths,fees) for a in ("eager","adaptive")}
    require(setups["adaptive"]["extra_setup_ticks"]==96295,"changed backend setup price")
    host_bits = 8*sum((HERE/s).stat().st_size for s in ("host.py","wire.py"))
    price_fee = 8*(HERE.parent/"distinction_007e/price_only.py").stat().st_size+129
    shared = accounts.lifecycle(items,params,image)
    fresh = accounts.lifecycle(items,params,image,uncached=True)
    require((shared["issued"],fresh["issued"])==(8,256),"cache coverage")
    totals = Counter()
    evidence = []
    groups = defaultdict(Counter)
    resident = {}
    last_size = 0
    for i,(item,rec) in enumerate(zip(items,records,strict=True)):
        profile = prior.PROFILES[(i//4)%6]
        truth = next(old.truths(seed,i,dict(profile=profile,n=1,h=96),item["support"],weights))
        per_site = {}
        invalidated = [0,0]
        if i%128==0:
            invalidated = [len(resident),sum(resident.values())]
            resident.clear()
        require(rec["retired"]==[invalidated,[int(i>0),last_size]],"unearned invalidation")
        require(rec["delivered_bytes"]==64+item["packet"],"unpriced distribution")
        last_size = item["descriptor"]+item["packet"]+64
        resident[item["key"]] = last_size
        miss = i%128<4
        require(rec["published"]==[miss,True] and rec["semantic_steps"]==[item["steps"]*miss,item["steps"]]
                and rec["pin"]==item["pin"],"unearned admission/reuse")
        for mode in ("price","shared"):
            launch,stream = rec[mode]
            take = item["active"] if mode=="shared" else item["tariff"]==8192
            require(launch==dict(adaptive=take,accepted=mode=="shared",optional_loaded=take,derivation_loaded=False),
                    "incorrect launch")
            meters = old.stream_invoice(stream,truth,take,paths,lengths,fees)
            name = "adaptive" if take else "eager"
            bill = economics.bill(name,meters,setups[name],1,96)
            cost = (bill["total_ticks"]+(item["tariff"]-128)*bill["installs"]+
                    host_bits+8*item["descriptor"]+price_fee+len(truth))
            per_site[mode] = cost
            totals[mode+"_backend"] += cost
            totals[mode+"_queries"] += bill["queries"]
            totals[mode+"_releases"] += len(truth)
        saving = per_site["price"]-per_site["shared"]
        require(saving==(99000 if i%4==1 else 0),"economic identity violated")
        totals["backend_savings"] += saving
        delta = shared["prefix"][i]-totals["backend_savings"]
        label = ("restricted" if item["locked"] else "general")+"/"+str(item["tariff"])
        groups[label].update(sites=1,gross_savings=saving,backend_shared=per_site["shared"],backend_price=per_site["price"])
        # Attribute lifecycle charges by change in the terminally closed prefix invoice.
        groups[label]["allocated_lifecycle"] += shared["prefix"][i]-(shared["prefix"][i-1] if i else 0)
        evidence.append(dict(site=i+1,profile=profile,contract=label,backend=per_site,
                             price_total=totals["price_backend"],shared_total=totals["shared_backend"]+shared["prefix"][i],
                             uncached_total=totals["shared_backend"]+fresh["prefix"][i],shared_minus_price=delta))
    require(json.loads((folder/"shutdown.json").read_bytes())==[[len(resident),sum(resident.values())],[1,last_size]],
            "incomplete final eviction")
    deltas = [v["shared_minus_price"] for v in evidence]
    stress = {}
    for k in (1,4,16,64,128):
        life = accounts.lifecycle(items,params,image,lifetime=k)
        stress[k] = {"issues":life["issued"],"invalidation":life["ticks"]["invalidation"],
                     "shared_minus_price":life["total"]-totals["backend_savings"]}
    transferred = sum(it["packet"]+64 for it in items)
    rate = Fraction(8,1)-Fraction(deltas[-1],transferred)
    return {"primary":evidence[-1],"prefixes":evidence,"groups":groups,"counts":totals,
            "shared_lifecycle":{k:v for k,v in shared.items() if k!="prefix"},
            "uncached_lifecycle":{k:v for k,v in fresh.items() if k!="prefix"},
            "first_cheaper":next((i for i,v in enumerate(deltas,1) if v<0),None),
            "lasting_cheaper_through_256":next((i+1 for i in range(256) if max(deltas[i:])<0),None),
            "lifetime_sensitivity":stress,"distribution_bytes":transferred,
            "distribution_tie_ticks_per_byte":[rate.numerator,rate.denominator],
            "remeasure_every_site_minus_price":deltas[-1]+255*accounts.image_cost(image),
            "common_cold_extra_per_site":setups["eager"]["cold_extra_work"],
            "experimental_model_calls":0,"paid_inference_calls":0,"independently_custodied_families":0}


if __name__=="__main__":
    folder = HERE/"evidence"
    require(encode(audit(folder))==(folder/"report.json").read_bytes(),"incorrect lifecycle or backend invoice")
    print("Verified scope, publications, releases and paired lifecycle invoices.")
