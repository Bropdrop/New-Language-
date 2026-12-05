"""Independently reconstruct ancestry, proof obligations, search work, and reserved outputs."""
from itertools import product
from hashlib import sha256
from ..distinction_012a.verify import behavior,language,account,allocation
from .public import check, source


def fixtures(rows,split,d):
    words = 8 if split=="val" else 24
    result=[]
    for slot in range(10 if split=="val" else 28):
        raw = slot>=words
        index = slot-words if raw else slot
        kind = "raw" if raw else "word"
        values = [int(sha256(f"012B-v1/{split}/{d}/{kind}/{index}/{j}".encode()).hexdigest(),16)
                  for j in range(6)]
        result.append(tuple(v%6 for v in values) if raw else behavior(rows,"".join(str(v%4) for v in values)))
    return result


def certify(rows,equations):
    check(all(isinstance(x,str) and len(x)<=3 and set(x)<=set("0123") for pair in equations for x in pair),
          "bad equation syntax")
    lhs = []
    steps = 0
    for x,y in equations:
        check((len(x),x)>(len(y),y) and behavior(rows,x)==behavior(rows,y),"failed equation proof")
        lhs.append(x)
        steps += 6*(1+len(x)+len(y))
    allowed = {}
    for w in language(2):
        digits = ""
        for c in "0123":
            hits=[i for i,x in enumerate(lhs,1) if (w+c).endswith(x)]
            steps+=min(hits) if hits else len(lhs)
            if not hits:
                digits+=c
        allowed[w]=digits
    return allowed if lhs else None,steps


def expected_edit(rules,meta,action,pool):
    if not action.startswith("take"):
        return rules, ([action]+[m for m in meta if m!=action])[:2]
    scored=[]
    for i,(a,b) in enumerate(pool):
        if i in rules:
            continue
        score={"length":-len(a),"cheap":len(a+b),"freq":-sum(a in w for w in language(3))}
        scored.append(([score[m] for m in meta],i))
    ordered=[i for _,i in sorted(scored)]
    k=0 if action=="take0" else 1
    return None if k>=len(ordered) or len(rules)==4 else (sorted(rules+[ordered[k]]),meta)


def inspect_lineage(line,arm,pool,score):
    nodes=line["nodes"]
    empty_answers,empty_cost,proof=score([],False)
    good=[dict(rules=[],meta=[],depth=0,parent=None,fitness=empty_cost,answers=empty_answers,proof_work=proof)]
    edits=["take0","take1"]+([] if arm=="fixed_meta" else ["freq","length","cheap"])
    tried = [0]
    steps=[]
    while len(steps)<32:
        available=[(n["depth"]+tried[i],n["fitness"],i) for i,n in enumerate(good)
                   if tried[i]<len(edits) and (arm!="latest" or i==len(good)-1)]
        if not available:
            break
        _,_,i=min(available)
        parent=good[i]
        action=edits[tried[i]]
        tried[i]+=1
        proposal=expected_edit(parent["rules"],parent["meta"],action,pool)
        event=dict(parent=i,edit=action,child=None,meta_changed_proposal=False)
        if proposal is None:
            event["status"]="unavailable"
        else:
            rules,meta=proposal
            if action in edits[:2]:
                event["meta_changed_proposal"]=rules!=expected_edit(parent["rules"],[],action,pool)[0]
            existing=[n for n in good if (n["rules"],n["meta"])==(rules,meta)]
            if existing:
                event["status"]="duplicate"
            else:
                answers,cost,proof=score(rules,False)
                event.update(status="admitted",child=len(good))
                good.append(dict(rules=rules,meta=meta,depth=parent["depth"]+1,parent=i,
                                 fitness=cost,answers=answers,proof_work=proof))
                tried.append(0)
        steps.append(event)
    check(nodes==good and line["attempts"]==steps,"lineage, counterfactual or fitness mismatch")
    best=min((n["fitness"],len(n["rules"]),len(n["meta"]),i) for i,n in enumerate(good))[-1]
    check(line["champion"]==best,"champion mismatch")
    return good[best]


def assess(archive):
    output=[]
    sources=source()
    check(len(archive)==len(sources)==4,"incomplete fleet")
    for d,(arms,s) in enumerate(zip(archive,sources)):
        rows=allocation(d)
        check(rows==s["observations"] and set(arms)=={"archive","latest","fixed_meta"},"device or arms")
        pool=s["discovery"]["proposals"]
        profiles={w:behavior(rows,w) for w in language(6)}
        least={}
        for w,g in profiles.items():
            least.setdefault(g,w)
        requests=[fixtures(rows,split,d) for split in ("val","reserved")]
        cache={}
        def score(ids,reserved):
            key=tuple(ids)
            if key not in cache:
                allowed,proof=certify(rows,[pool[i] for i in ids])
                snapshots,final=account(least,profiles,allowed)
                cache[key]=snapshots,final,proof
            snapshots,final,proof=cache[key]
            answers=[least.get(g) for g in requests[int(reserved)]]
            work=sum(sum(snapshots.get(w,final).values()) for w in answers)
            return answers,work,proof
        base=score([],True)[1]
        result={}
        for arm,line in arms.items():
            winner=inspect_lineage(line,arm,pool,score)
            answers,count,_=score(winner["rules"],True)
            result[arm]=dict(winner=winner["rules"],meta=winner["meta"],answers=answers,work=count,baseline=base,
                attempts=len(line["attempts"]),admitted=len(line["nodes"])-1,
                meta_changes=sum(n["meta_changed_proposal"] for n in line["attempts"] if n["status"]=="admitted"),
                validation_search=sum(n["fitness"] for n in line["nodes"]),
                proof_work=sum(n["proof_work"] for n in line["nodes"]))
        output.append(result)
    return output
