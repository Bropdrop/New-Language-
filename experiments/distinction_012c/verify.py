"""Replay from the pinned allocation, raw program census and canonical-parent intervals.
No planner, budget, allocation, service, or current numerical implementation imports.
"""
from itertools import combinations,product
from ..distinction_012a.verify import allocation,behavior,language,account,verify_source
from ..distinction_012b.checker import certify as prove_filter
from .wire import HERE,ROOT,digest,encode,read,require,source

ARMS=("unchanged","fixed_archive","mutable")
RESETS=("reset_meta","reset_task","reset_both")


def check_blocks(blocks):
    require(len(blocks)==36,"missing workload")
    for j,(d,r,g) in enumerate(product(range(4),range(3),(1,2,3))):
        b=blocks[j]
        require((b["device"],b["rep"],b["g"])==(d,r,g),"workload order")
        if r==0 and g==1:
            used=set()
            rows=allocation(d)
        for split,n in (("val",3),("test",6)):
            targets=[]
            counts=[]
            for kind,size in [("word",n),("raw",n//3)]:
                for slot in range(size):
                    for attempt in range(1024):
                        def component(k):
                            fields=("012C-v1",d,r,g,split,kind,slot,attempt,k)
                            return int(digest("/".join(map(str,fields)).encode("ascii")),16)
                        if kind=="raw":
                            v=tuple(component(k)%6 for k in range(6))
                        else:
                            v=behavior(rows,"".join(str(component(k)%4) for k in range(6)))
                        if v not in used:
                            used.add(v)
                            targets.append(list(v))
                            counts.append(attempt+1)
                            break
                    else:
                        raise ValueError("allocation incomplete")
            require(b[split]==dict(goals=targets,draws=counts,sha256=digest(encode(targets))),"changed workload")


def quoted(rec):
    return 512+len(rec["words"])+2*(rec["work"]+rec["proof"])


def verify_funds(funds,s,b,base):
    manifest=(HERE/"DESIGN.sha256").read_text().splitlines()
    source_size=(HERE.parent/"distinction_012a/evidence/source.json").stat().st_size
    cost=0
    for k,n in (("val",3),("test",6)):
        for i,attempts in enumerate(b[k]["draws"]):
            cost+=attempts*(43 if i<n else 7)
    common=dict(image=sum(len((ROOT/l[66:]).read_bytes()) for l in manifest),
                archive_and_workload_bytes=source_size+(HERE/"evidence/workloads.json").stat().st_size,
                source_bytes=len(encode(s)),administration=4096,source_observations=72,goal_observations=216,
                source_trace_and_check=2*sum(s["discovery"]["work"].values()),allocation=cost,
                rank_features=87*len(s["discovery"]["proposals"]),
                independent_census=sum((6*k+1)*4**k for k in range(7)),base_certificate=quoted(base))
    reserve=516+2*(base["work"]+base["retained"]+756)
    cap=8*(reserve+2048)
    assessment=4096+3*(520+2*(8*(7*5460+2*5461+1365)+756))
    require(funds==dict(common=common,learning=cap,reservation=reserve,assessment=assessment),"unequal capital")


def inspect_arm(arm,root,trace,pool,features,score,funds):
    simple=arm=="unchanged"
    edits=[(k,o) for k in (0,1) for o in (["keep"] if arm=="fixed_archive" else ["keep","freq","length","cheap"])]
    root_ids,root_gen=root
    unused=sorted(set(range(len(pool)))-set(root_ids))
    pairs=[sorted(root_ids+list(t)) for n in (1,2) for t in combinations(unused,n) if len(root_ids)+n<=6]
    certs=trace["trials"]
    require(trace["root"]==root and certs and certs[0]==score(root_ids),"wrong inherited root")
    cache={tuple(root_ids):0}
    nodes=[(root_ids,root_gen,0)]
    tried=[0]
    best=0
    cash=funds["learning"]-quoted(certs[0])
    reserve=funds["reservation"]
    require(quoted(certs[0])<=reserve,"underfunded root")
    planning=hits=index=0
    while True:
        fee=256+2*(1+(1 if simple else len(nodes))+8*(len(pool)+1))
        if cash<fee:
            stop="planner_budget"
            break
        cash-=fee
        planning+=fee
        if index==64:
            stop="attempt_cap"
            break
        if simple:
            if index==len(pairs):
                stop="frontier_exhausted"
                break
            parent,op,rank,h,ids=0,"sequence",0,[],pairs[index]
        else:
            opts=[(tried[i]+len(s)-len(root_ids),certs[t]["work"],i) for i,(s,h,t) in enumerate(nodes)
                  if len(s)<min(len(pool),6,len(root_ids)+2) and tried[i]<len(edits)]
            if not opts:
                stop="frontier_exhausted"
                break
            parent=min(opts)[2]
            s,h,_=nodes[parent]
            rank,op=edits[tried[parent]]
            tried[parent]+=1
            h=h if op=="keep" else list(dict.fromkeys([op,*h]))[:2]
            ranking=sorted(([features[i][k] for k in h],i) for i in unused if i not in s)
            ids=sorted([*s,ranking[rank][1]]) if len(ranking)>rank else None
        event=dict(parent=parent,op=op,rank=rank,state=[ids,h])
        if ids is None:
            event["status"]="unavailable"
        elif any(s==ids and m==h for s,m,_ in nodes):
            event["status"]="duplicate"
        elif cash<(2 if tuple(ids) in cache else reserve):
            event["status"]="escrow_denied"
        else:
            if tuple(ids) in cache:
                ix=cache[tuple(ids)]
                cash-=2
                hits+=1
                status="cached"
            else:
                ix=len(cache)
                require(ix<len(certs) and certs[ix]==score(ids),"false validation certificate")
                require(quoted(certs[ix])<=reserve and len(encode(certs[ix]))<=512,"certificate exceeded reservation")
                cash-=quoted(certs[ix])
                cache[tuple(ids)]=ix
                status="certified"
            event.update(status=status,trial=ix)
            nodes.append((ids,h,ix))
            tried.append(0)
            if certs[ix]["work"]<certs[nodes[best][2]]["work"]:
                best=len(nodes)-1
        require(index<len(trace["events"]) and trace["events"][index]==event,"unauthorized edit, budget or event")
        index+=1
        if event["status"]=="escrow_denied":
            stop="validation_budget"
            break
    s,h,ix=nodes[best]
    require(len(certs)==len(cache) and index==len(trace["events"]) and trace["winner"]==[s,h] and
            trace["winning_trial"]==ix and trace["stop"]==stop,"fabricated winner or missing attempts")
    expected=planning+sum(quoted(t) for t in certs)+2*hits
    require(trace["plan_ticks"]==planning and trace["cache_hits"]==hits and trace["remaining"]==cash and
            trace["spent"]==expected==funds["learning"]-cash and cash>=0,"hidden validation cost")


def audit(folder):
    blocks=read(folder,"workloads.json")
    check_blocks(blocks)
    require(read(folder,"workload-commitment.json")=={"blocks":36,"sha256":digest(encode(blocks))},"workload seal")
    seals={n:digest((folder/n).read_bytes()) for n in ("workload-commitment.json","selections.json")}
    require(read(folder,"selection-seal.json")==dict(seals,design=digest((HERE/"DESIGN.sha256").read_bytes())),
            "changed selections after freeze")
    ss=read(folder,"selections.json")
    aa=read(folder,"assessments.json")
    src=source()
    for b,record,out in zip(blocks,ss,aa,strict=True):
        d,r,g=(b[k] for k in ("device","rep","g"))
        if r==0 and g==1:
            lab=src[d]
            rows=allocation(d)
            require(rows==lab["observations"],"source readings")
            verify_source(rows,lab)
            pool=lab["discovery"]["proposals"]
            features=[dict(freq=-sum(x in w for w in language(3)),length=-len(x),cheap=len(x+y)) for x,y in pool]
            profiles={w:behavior(rows,w) for w in language(6)}
            least={}
            for w,v in profiles.items():
                least.setdefault(v,w)
            tables={}
        def score(ids,split):
            key=tuple(ids)
            if key not in tables:
                allowed,proof=prove_filter(rows,[pool[i] for i in ids])
                snaps,final=account(least,profiles,allowed)
                tables[key]=(snaps,final,proof)
            snaps,final,proof=tables[key]
            ws=[least.get(tuple(goal)) for goal in b[split]["goals"]]
            costs=[snaps.get(w,final) for w in ws]
            return dict(ids=ids,words=ws,work=sum(sum(c.values()) for c in costs),
                        retained=sum(c["retained"] for c in costs),proof=proof)
        require(record["key"]==out["key"]==[d,r,g] and record["validation"]==b["val"]["sha256"] and
                out["reserved"]==b["test"]["sha256"],"wrong generation")
        require(record["base"]==score([],"val"),"fabricated public bound")
        funds=record["funds"]
        verify_funds(funds,lab,b,record["base"])
        if g==1:
            roots={a:[[],[]] for a in ARMS}
        else:
            p,m=roots["mutable"]
            roots.update(reset_meta=[p,[]],reset_task=[[],m],reset_both=[[],[]])
        require(set(roots)==set(record["arms"])==set(out["arms"]),"missing comparator")
        for arm,root in roots.items():
            s=record["arms"][arm]
            inspect_arm(arm,root,s,pool,features,lambda ids:score(ids,"val"),funds)
            baseline,parent,winner=[score(ids,"test") for ids in ([],root[0],s["winner"][0])]
            charge=4096+sum(map(quoted,(baseline,parent,winner)))
            ceiling=sum(funds["common"].values())+funds["learning"]+funds["assessment"]
            spent=sum(funds["common"].values())+s["spent"]+charge
            require(charge<=funds["assessment"] and out["arms"][arm]==dict(empty=baseline,parent=parent,child=winner,
                    gain=parent["work"]-winner["work"],assessment=charge,budget=ceiling,spent=spent,unspent=ceiling-spent),
                    "false reserved score or incomplete invoice")
        roots={a:record["arms"][a]["winner"] for a in ARMS}
    return ss,aa
