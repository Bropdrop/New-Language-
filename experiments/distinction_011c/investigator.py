"""Observation-only planning over the complete 011B description language."""
from collections import Counter
from hashlib import sha256
from itertools import combinations
from ..distinction_011b import machine, execution

AUTHORITIES = {"graph-only": (("graph",), 12), "budget-three": (("graph","threshold","meter"), 3),
               "all": (("graph","threshold","meter"), 12), "meter-access": (("graph","meter"), 12)}
TASKS = ("relative","deadline","brackets")


def root_mask(x):
    connected = {0}
    for _ in range(3):
        for bit,(a,b) in enumerate(combinations(range(4),2)):
            if (x>>bit)&1 and (a in connected or b in connected):
                connected.update((a,b))
    return sum(1<<v for v in connected)


def compatible(rows,work):
    observed = {}
    for x,mask,y in rows:
        if (type(x) is not int or x not in range(64) or mask!=root_mask(x)
                or type(y) is not int or y not in (0,1)):
            raise ValueError("invalid observation")
        if mask in observed and observed[mask]!=y:
            return {}
        observed[mask]=y
    survivors={}
    for b,body in enumerate(machine.bodies()):
        vals = {m:machine.fold(body,4,m) for m in observed}
        work["source_fold_steps"] += 4*len(vals)
        for rel in range(3):
            for k in range(8):
                work["source_descriptions"] += 1
                work["source_class_comparisons"] += len(vals)
                answers = {m:int(machine.accepts((rel,k),v)) for m,v in vals.items()}
                if answers==observed:
                    survivors[24*b+8*rel+k] = [body,[rel,k]]
    return survivors


def menu(rows,programs,work):
    old = {x for x,_,_ in rows}
    specs = [("graph",6,x,1 if x in old else 2) for x in range(64)]
    for kind in ("threshold","meter"):
        for w in range(1,5):
            for x in range(1<<w):
                specs.append((kind,w,x,2+w+x.bit_count() if kind=="threshold" else 5+w))
    probes=[]
    for kind,width,x,price in specs:
        groups={}
        for h,(body,head) in programs.items():
            work["query_predictions"] += 1
            if kind=="graph":
                answer=int(machine.accepts(head,machine.fold(body,4,root_mask(x))))
            else:
                v=machine.fold(body,width,x)
                answer=int(v<=1) if kind=="threshold" else v
            groups.setdefault(answer,[]).append(h)
        probes.append(dict(kind=kind,width=width,word=x,price=price,
                           branches=[[y,hs] for y,hs in sorted(groups.items())]))
    return probes


def profile(body,task,n):
    if task!="relative":
        return execution.profile(["fold",body],"queues" if task=="deadline" else task,n)
    half=n//2
    bank=[machine.fold(body,half,v) for v in range(1<<half)]
    # Block j contains every low bank paired with the same high bank j.
    blocks={hi:bytes(lo<=hi for lo in bank) for hi in set(bank)}
    return b"".join(blocks[hi] for hi in bank),len(bank)*(half+len(blocks))+(1<<n)


def quotient(predictions,scope,work):
    groups={}
    for h,pred in predictions.items():
        answer=pred if scope=="whole" else pred[:1]
        groups.setdefault(answer,[]).append(h)
        work["target_bits_classified"] += len(answer)
    vectors=list(groups)
    size=len(vectors[0])
    agree=size if len(groups)==1 else sum(len(set(column))==1 for column in zip(*vectors))
    classes=[dict(members=ids,representative=ids[0],sha256=sha256(v).hexdigest(),
                  answer=v[0] if scope=="zero" else None) for v,ids in groups.items()]
    witness=None
    if len(groups)>1:
        index=next(i for i,col in enumerate(zip(*vectors)) if len(set(col))>1)
        other=next(v for v in vectors if v[index]!=vectors[0][index])
        witness=dict(word=index,ids=[groups[vectors[0]][0],groups[other][0]],
                     answers=[vectors[0][index],other[index]])
    return classes,agree,witness


def classify(classes,probes,work):
    by_id={h:i for i,c in enumerate(classes) for h in c["members"]}
    sufficient=[]
    if len(classes)>1:
        for q,p in enumerate(probes):
            work["resolution_queries_tested"] += 1
            sufficient_here=True
            for _,members in p["branches"]:
                work["resolution_members_checked"] += len(members)
                if len({by_id[h] for h in members})!=1:
                    sufficient_here=False
            if sufficient_here:
                sufficient.append(q)
    decisions={}
    for name,(kinds,budget) in AUTHORITIES.items():
        if len(classes)==1:
            decisions[name]=dict(status="CERTIFIED",release=classes[0]["representative"])
            continue
        allowed=[q for q in sufficient if probes[q]["kind"] in kinds]
        affordable=[q for q in allowed if probes[q]["price"]<=budget]
        if not affordable:
            decisions[name]=dict(status="AMBIGUOUS",reason="over budget" if allowed else "no single permitted resolver")
            continue
        q=min(affordable,key=lambda i:(probes[i]["price"],i))
        decisions[name]=dict(status="RESOLVABLE",query=q,price=probes[q]["price"],
            releases=[[a,hs[0]] for a,hs in probes[q]["branches"]])
    return sufficient,decisions


def plan(rows,widths):
    work=Counter()
    programs=compatible(rows,work)
    if not programs:
        return {"status":"INCONSISTENT","release":None}
    probes=menu(rows,programs,work)
    requests=[]
    for n in widths:
        for task in TASKS:
            by_body={}
            predictions={}
            for h,(body,_) in programs.items():
                key=tuple(body)
                if key not in by_body:
                    vector,units=profile(body,task,n)
                    by_body[key]=vector
                    work["profile_batch_units"]+=units
                predictions[h]=by_body[key]
            for scope in ("whole","zero"):
                classes,agree,witness=quotient(predictions,scope,work)
                good,decisions=classify(classes,probes,work)
                requests.append(dict(width=n,task=task,scope=scope,classes=classes,agree=agree,witness=witness,
                                     single_resolvers=good,decisions=decisions))
    return dict(rows=rows,programs=[[h,p] for h,p in programs.items()],queries=probes,requests=requests,work=dict(work))


if __name__=="__main__":
    import json
    payload=json.loads(input())
    print(json.dumps(plan(payload["rows"],payload["widths"]),separators=(",",":")))
