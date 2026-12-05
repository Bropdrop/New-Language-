"""Bounded meta-edit interpreter. Its entire mutable state is rules and rank instructions."""
from itertools import product
from ..distinction_012a.install import install
from ..distinction_012a.search import synthesize
from .public import check, goals, source

ARMS = ("archive","fixed_meta","latest")
METRICS = ("freq","length","cheap")
EDITS = ("take0","take1",*METRICS)
CAP = 32


def metrics(pool):
    words = ["".join(w) for k in range(4) for w in product("0123",repeat=k)]
    return [{"freq":-sum(x in w for w in words),"length":-len(x),"cheap":len(x)+len(y)} for x,y in pool]


def patch(rules,meta,edit,features):
    if edit in METRICS:
        return rules,([edit]+[x for x in meta if x!=edit])[:2]
    ranked = sorted((i for i in range(len(features)) if i not in rules),
                    key=lambda i:tuple(features[i][m] for m in meta)+(i,))
    pos = int(edit[-1])
    if len(rules)==4 or pos>=len(ranked):
        return None
    return sorted([*rules,ranked[pos]]),meta


def evaluate(rows,pool,rules,requests):
    artifact = install(rows,[pool[i] for i in rules])
    check(len(artifact["rules"])==len(rules),"uncertified edit")
    solutions = [synthesize(rows,tuple(g),artifact["allowed"]) for g in requests]
    return {"answers":[w for w,_ in solutions],"fitness":sum(sum(work.values()) for _,work in solutions),
            "proof_work":sum(artifact["work"].values())}


def lineage(rows,pool,requests,arm):
    features = metrics(pool)
    root = evaluate(rows,pool,[],requests)
    archive = [dict(rules=[],meta=[],parent=None,depth=0,**root)]
    used = [0]
    attempts = []
    edits = EDITS[:2] if arm=="fixed_meta" else EDITS
    while len(attempts)<CAP:
        candidates = [i for i in range(len(archive)) if used[i]<len(edits)]
        if arm=="latest":
            candidates = [i for i in candidates if i==len(archive)-1]
        if not candidates:
            break
        i = min(candidates,key=lambda i:(used[i]+archive[i]["depth"],archive[i]["fitness"],i))
        p = archive[i]
        edit = edits[used[i]]
        used[i] += 1
        child = patch(p["rules"],p["meta"],edit,features)
        event = {"parent":i,"edit":edit,"child":None,"meta_changed_proposal":False}
        if child is None:
            event["status"] = "unavailable"
        else:
            rules,meta = child
            if edit.startswith("take"):
                blank = patch(p["rules"],[],edit,features)
                event["meta_changed_proposal"] = blank[0]!=rules
            if any(n["rules"]==rules and n["meta"]==meta for n in archive):
                event["status"] = "duplicate"
            else:
                checked = evaluate(rows,pool,rules,requests)
                event.update(child=len(archive),status="admitted")
                archive.append(dict(parent=i,depth=p["depth"]+1,rules=rules,meta=meta,**checked))
                used.append(0)
        attempts.append(event)
    champ = min(range(len(archive)),key=lambda i:(archive[i]["fitness"],len(archive[i]["rules"]),
                                                  len(archive[i]["meta"]),i))
    return dict(nodes=archive,attempts=attempts,champion=champ)


def evolve():
    out = []
    for i,s in enumerate(source()):
        rows = s["observations"]
        pool = s["discovery"]["proposals"]
        requests = goals(rows,"val",i)
        out.append({arm:lineage(rows,pool,requests,arm) for arm in ARMS})
    return out
