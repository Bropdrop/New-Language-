"""Separable source learning, target generator execution and evaluator-owned opening."""
from collections import defaultdict
from .kernel import groups,histogram
from .market import SOURCE_CAP,TARGET_CAP,Wallet,Services,Denied,prepare,scores
from .reference import inspect_table
from .wire import HERE,EVID,digest,enc,read,save,need

ARMS=("carry","reset","order_only","fixed_literal","fixed_batch","fixed_opt")
PAIRED=ARMS[:3]


def inputs(folder):
    cohort=read(folder,"cohort.json")
    need(read(folder,"allocation.json")=={"devices":[8,12],"sha256":digest(enc(cohort))},"allocation lock")
    return cohort


def lookup(store,receipt,goals):
    blob=(store/receipt["table"]).read_bytes()
    need(digest(blob)==receipt["table"],"broken evaluator index")
    times,miss=inspect_table(blob)
    return scores(times,miss,goals)


def train(folder,store):
    cohort=inputs(folder)
    records=[]
    summary=defaultdict(lambda:[0,0,0])
    for dev in cohort["source"]:
        svc=Services(dev["rows"],store)
        p=prepare(dev,svc,SOURCE_CAP)
        w=Wallet(SOURCE_CAP,p["common_bill"])
        base=lookup(store,p["root"],dev["train"]["goals"])
        tried=[]
        pending=None
        stop="complete"
        try:
            _,long=svc.indexed(w,4)
            for name,group in groups(long)[:6]:
                pending=name
                w.reserve(512,"generate")
                candidate=svc.certified(w,p["root"]["rules"]+group[:6],dev["train"]["goals"],p["empty"])
                gain=base-candidate["work"]
                v=summary[name]
                v[0]+=100*gain>=base and gain>0
                v[1]+=gain
                v[2]+=1
                tried.append(dict(pattern=name,certificate=candidate,gain=gain))
        except Denied as err:
            stop="insufficient_"+str(err)
        records.append(dict(parent=p,base=base,trials=tried,stop=stop,
                            denied_pattern=pending if stop!="complete" else None,bill=dict(w.bill),spent=w.spent))
    library=sorted((t for t,v in summary.items() if v[1]>0),key=lambda t:(-summary[t][0],-summary[t][1],t))[:4]
    source_art=dict(devices=records,scores=dict(summary),library=library,spent=sum(r["spent"] for r in records))
    save(folder,"source.json",source_art)
    parents=[]
    for rec in cohort["target"]:
        parents.append(prepare(rec,Services(rec["rows"],store),TARGET_CAP))
    save(folder,"parents.json",parents)
    save(folder,"inheritance.json",{n:digest((folder/n).read_bytes()) for n in
         ("allocation.json","parents.json","source.json")}|{"design":digest((HERE/"DESIGN.sha256").read_bytes())})


def discover(arm,p,source_share,library,svc,store,goals):
    wallet=Wallet(TARGET_CAP,p["common_bill"])
    if arm in PAIRED:
        wallet.reserve(source_share,"source_history")
    parent=p["root"]["rules"]
    baseline=lookup(store,p["root"],goals)
    start=wallet.spent
    trials=[]
    events=[]
    incumbent=[]
    best=baseline
    seen={()}
    def attempt(batch,origin):
        nonlocal incumbent,best
        wallet.reserve(256,"proposal")
        added={a:b for a,b in incumbent}
        for a,b in batch:
            if len(added)<6:
                added.setdefault(a,b)
        policy=sorted([a,b] for a,b in added.items())
        key=tuple(x[0] for x in policy)
        if key in seen:
            events.append([origin,"duplicate",wallet.spent])
            return
        seen.add(key)
        try:
            receipt=svc.certified(wallet,parent+policy,goals,p["empty"])
        except Denied:
            events.append([origin,"unfunded_certificate",policy,wallet.spent])
            raise
        trials.append(dict(origin=origin,from_lhs=[x[0] for x in incumbent],added=policy,
                           receipt=receipt,time=wallet.spent))
        if receipt["work"]<best:
            best=receipt["work"]
            incumbent=policy
        if len(trials)==32:
            raise Denied("trial_cap")
    stop="complete"
    try:
        if arm in ("carry","order_only"):
            for tmpl in library:
                batch,checks=svc.instance(wallet,p["short"],tmpl)
                events.append([tmpl,checks,wallet.spent])
                if arm=="carry":
                    attempt(batch,tmpl)
                else:
                    for rule in batch:
                        attempt([rule],tmpl)
        _,long=svc.indexed(wallet,4)
        if arm=="fixed_opt":
            valcost=lookup(store,p["empty"],goals)
            wallet.reserve(256+4*valcost+2*len(long),"validation_profile")
            freq=histogram(svc.rows,goals)
            ordered=sorted(long,key=lambda pair:(-freq[pair[0]],pair))
            attempt([pair for pair in ordered if freq[pair[0]]][:6],"exact_validation_optimum")
        else:
            if arm=="fixed_batch":
                for tmpl,batch in groups(long):
                    attempt(batch,tmpl)
            for rule in long:
                attempt([rule],"literal")
    except Denied as err:
        stop=str(err)
    return dict(root=p["root"]["table"],root_val=baseline,start=start,events=events,trials=trials,
                winner=incumbent,val_work=best,spent=wallet.spent,bill=dict(wallet.bill),
                unspent=TARGET_CAP-wallet.spent,stop=stop)


def select(folder,store):
    cohort=inputs(folder)
    memory=read(folder,"source.json")
    seal=read(folder,"inheritance.json")
    need(all(digest((folder/n).read_bytes())==seal[n] for n in ("parents.json","source.json","allocation.json"))
         and seal["design"]==digest((HERE/"DESIGN.sha256").read_bytes()),"inheritance freeze")
    selected=[]
    q,rem=divmod(memory["spent"],12)
    for rec,p in zip(cohort["target"],read(folder,"parents.json"),strict=True):
        svc=Services(rec["rows"],store)
        selected.append({arm:discover(arm,p,q+int(rec["id"]<rem),memory["library"],svc,store,rec["val"]["goals"])
                         for arm in ARMS})
    save(folder,"selections.json",selected)
    save(folder,"selection-seal.json",{n:digest((folder/n).read_bytes()) for n in ("inheritance.json","selections.json")})


def assess(folder,store):
    cohort=inputs(folder)
    need(read(folder,"selection-seal.json")=={n:digest((folder/n).read_bytes()) for n in
         ("inheritance.json","selections.json")},"selection freeze")
    out=[]
    for rec,p,arms in zip(cohort["target"],read(folder,"parents.json"),read(folder,"selections.json"),strict=True):
        goals=rec["test"]["goals"]
        base=lookup(store,p["root"],goals)
        scored={}
        for arm,x in arms.items():
            stream=[]
            champion=base
            for t in x["trials"]:
                current=lookup(store,t["receipt"],goals)
                vg=x["root_val"]-t["receipt"]["work"]
                gain=base-current
                material=vg>0 and gain>0 and 100*vg>=x["root_val"] and 100*gain>=base
                stream.append(dict(work=current,gain=gain,material=material,positive=gain>0 and vg>0))
                if t["added"]==x["winner"]:
                    champion=current
            scored[arm]=dict(parent=base,stream=stream,selected_work=champion)
        out.append(scored)
    save(folder,"assessment.json",out)
