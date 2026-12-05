"""Selection sees only its inherited state, current-stage credit and paid validation port."""
from itertools import combinations,product
from .cost import planning,service
from .wire import encode,require

METRICS=("freq","length","cheap")
PRIMARY=("unchanged","fixed_archive","mutable")
FORKS=("reset_meta","reset_task","reset_both")


def columns(pool):
    short=["".join(w) for k in range(4) for w in product("0123",repeat=k)]
    return [{"freq":-sum(x in w for w in short),"length":-len(x),"cheap":len(x+y)} for x,y in pool]


def search(arm,root,pool,features,credit,reserve,evaluate):
    original=arm=="unchanged"
    mutable=arm not in ("unchanged","fixed_archive")
    edits=[(rank,op) for rank in range(2) for op in (("keep",*METRICS) if mutable else ("keep",))]
    s,h=root
    left=[i for i in range(len(pool)) if i not in s]
    sequential=(sorted(s+list(p)) for n in range(1,min(2,6-len(s))+1) for p in combinations(left,n))
    remaining=credit
    receipts=[]
    cache={}
    def buy(ids):
        nonlocal remaining
        # Debit the maximum before invoking either evaluator. Return the unused part on completion.
        require(remaining>=reserve,"insufficient validation escrow")
        remaining-=reserve
        result=evaluate(ids)
        price=service(result)
        require(price<=reserve,"validation exceeded reservation")
        remaining+=reserve-price
        cache[tuple(ids)]=len(receipts)
        receipts.append(result)
        return len(receipts)-1
    initial=buy(s)
    nodes=[{"state":root,"depth":0,"trial":initial,"used":0}]
    states={(tuple(s),tuple(h))}
    best=0
    log=[]
    planner_spend=hits=0
    while True:
        fee=planning(pool,1 if original else len(nodes))
        if remaining<fee:
            stop="planner_budget"
            break
        remaining-=fee
        planner_spend+=fee
        if len(log)==64:
            stop="attempt_cap"
            break
        if original:
            proposal=next(sequential,None)
            if proposal is None:
                stop="frontier_exhausted"
                break
            parent=0
            rank=0
            op="sequence"
            generator=[]
        else:
            candidates=[i for i,n in enumerate(nodes) if n["used"]<len(edits) and n["depth"]<2
                        and len(n["state"][0])<min(6,len(pool))]
            if not candidates:
                stop="frontier_exhausted"
                break
            parent=min(candidates,key=lambda i:(nodes[i]["used"]+nodes[i]["depth"],
                       receipts[nodes[i]["trial"]]["work"],i))
            n=nodes[parent]
            rank,op=edits[n["used"]]
            n["used"]+=1
            current,generator=n["state"]
            if op!="keep":
                generator=([op]+[m for m in generator if m!=op])[:2]
            ranked=sorted((i for i in left if i not in current),
                          key=lambda i:tuple(features[i][m] for m in generator)+(i,))
            proposal=sorted(current+[ranked[rank]]) if rank<len(ranked) else None
        event={"parent":parent,"rank":rank,"op":op,"state":[proposal,generator]}
        log.append(event)
        if proposal is None:
            event["status"]="unavailable"
            continue
        state=(tuple(proposal),tuple(generator))
        if state in states:
            event["status"]="duplicate"
            continue
        key=state[0]
        cached=key in cache
        if remaining < (2 if cached else reserve):
            event["status"]="escrow_denied"
            stop="validation_budget"
            break
        if cached:
            remaining-=2
            hits+=1
            ix=cache[key]
        else:
            ix=buy(proposal)
        node={"state":[proposal,generator],"depth":len(proposal)-len(s),"trial":ix,"used":0}
        event.update(status="cached" if cached else "certified",trial=ix)
        states.add(state)
        nodes.append(node)
        if receipts[ix]["work"]<receipts[nodes[best]["trial"]]["work"]:
            best=len(nodes)-1
    require(all(len(encode(e))<=256 for e in log),"planner record capacity")
    return {"root":root,"winner":nodes[best]["state"],"winning_trial":nodes[best]["trial"],
            "trials":receipts,"events":log,"stop":stop,"remaining":remaining,"plan_ticks":planner_spend,
            "cache_hits":hits,"spent":credit-remaining}
