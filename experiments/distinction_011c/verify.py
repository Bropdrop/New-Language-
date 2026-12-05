"""Recompute plans, both observations and terminals on every hypothetical hidden world."""
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from .independent import census, mask, observation, probe_specs, target

HERE=Path(__file__).resolve().parent
ACCESS={"graph-only":(64,12), "budget-three":(124,3), "all":(124,12), "meter-access":(124,12)}
ARMS=("investigator","first-fit","abstain","meter-first")


def same(actual,expected,what):
    if json.dumps(actual,sort_keys=True)!=json.dumps(expected,sort_keys=True):
        raise ValueError(what)


def classes_of(outputs,scope):
    vectors={}
    for h,v in outputs.items():
        v=v[:1] if scope=="zero" else v
        vectors.setdefault(v,[]).append(h)
    records=[]
    for v,ids in vectors.items():
        records.append(dict(members=ids,representative=ids[0],answer=v[0] if scope=="zero" else None,
                            sha256=sha256(v).hexdigest()))
    numbers={h:i for i,ids in enumerate(vectors.values()) for h in ids}
    baseline=next(iter(vectors))
    # A bit differs from the baseline iff at least one agreeing pair certificate is impossible there.
    base=int.from_bytes(baseline,"little")
    changed=0
    for v in vectors:
        changed |= base^int.from_bytes(v,"little")
    witness=None
    if changed:
        word=((changed & -changed).bit_length()-1)//8
        h=next(i for i in numbers if outputs[i][word]!=baseline[word])
        witness=dict(word=word,ids=[min(numbers),h],answers=[baseline[word],outputs[h][word]])
    return records,numbers,len(baseline)-changed.bit_count(),witness


def admissible(authority,q):
    return q<ACCESS[authority][0] and not (authority=="meter-access" and 64<=q<94)


def decision(classes,good,specs,answers,auth):
    ids=sorted(classes)
    if len(set(classes.values()))==1:
        return dict(status="CERTIFIED",release=ids[0])
    allowed=sorted((specs[q][3],q) for q in good if admissible(auth,q))
    if not allowed or allowed[0][0]>ACCESS[auth][1]:
        return dict(status="AMBIGUOUS",reason="over budget" if allowed else "no single permitted resolver")
    cost,q=allowed[0]
    branches=[[y,min(h for h in ids if answers[q][h]==y)] for y in sorted(set(answers[q].values()))]
    return dict(status="RESOLVABLE",price=cost,query=q,releases=branches)


def audit_lane(tag,plan,logs,scores):
    count=64 if tag=="full" else 4
    rows=[[x,mask(x),int(mask(x).bit_count()==2)] for x in range(count)]
    same(plan["rows"],rows,"source")
    hypotheses=census(rows)
    ids=list(hypotheses)
    same(plan["programs"],list(hypotheses.items()),"incomplete version space")
    specs=probe_specs(rows)
    answers=[{h:observation(p,k,w,x) for h,p in hypotheses.items()} for k,w,x,_ in specs]
    probes=[]
    for (k,w,x,price),a in zip(specs,answers,strict=True):
        branches=[[y,[h for h in ids if a[h]==y]] for y in sorted(set(a.values()))]
        probes.append(dict(kind=k,width=w,word=x,price=price,branches=branches))
    same(plan["queries"],probes,"query semantics or tariff")
    checks=Counter(source_descriptions=4032,source_class_comparisons=4032*len({m for _,m,_ in rows}),
                   source_fold_steps=672*len({m for _,m,_ in rows}),query_predictions=len(ids)*len(specs))
    stats={}
    results={arm:Counter() for arm in ARMS}
    expected_logs=[]
    request_number=0
    verifier_pairs=0
    for n in ((8,12,16,20) if tag=="full" else (8,)):
        for task in ("relative","deadline","brackets"):
            cache={}
            vectors={}
            for h,(body,_) in hypotheses.items():
                key=tuple(body)
                if key not in cache:
                    cache[key],units=target(body,task,n)
                    checks["profile_batch_units"]+=units
                vectors[h]=cache[key]
            for scope in ("whole","zero"):
                req=plan["requests"][request_number]
                records,classes,agree,witness=classes_of(vectors,scope)
                checks["target_bits_classified"]+=len(ids)*(1<<n if scope=="whole" else 1)
                # A distinct proof criterion: every cross-target pair must have unequal query responses.
                conflicts=[(a,b) for a,b in combinations(ids,2) if classes[a]!=classes[b]]
                resolving=[]
                if conflicts:
                    for q,part in enumerate(answers):
                        verifier_pairs+=len(conflicts)
                        passes=[part[a]!=part[b] for a,b in conflicts]
                        if all(passes):
                            resolving.append(q)
                    checks["resolution_queries_tested"]+=len(specs)
                    checks["resolution_members_checked"]+=len(specs)*len(ids)
                decisions={}
                for auth in ACCESS:
                    d=decision(classes,resolving,specs,answers,auth)
                    decisions[auth]=d
                    stats[d["status"]]=stats.get(d["status"],0)+1
                    meter=next((q for q in resolving if q>=94 and admissible(auth,q)
                                and specs[q][3]<=ACCESS[auth][1]),None)
                    for h in ids:
                        def transact(q):
                            if q is None:
                                return None,ids[0] if not conflicts else None
                            y=answers[q][h]
                            posterior=[i for i in ids if answers[q][i]==y]
                            if len({classes[i] for i in posterior})!=1 or h not in posterior:
                                raise ValueError("wrong posterior release")
                            return [q,y,specs[q][3]],min(posterior)
                        receipt,release=transact(d.get("query"))
                        mr,mp=transact(meter)
                        expected_logs.append([request_number,auth,h,receipt,release,mr,mp])
                        for arm,price,pred in zip(ARMS,(receipt,None,None,mr),(release,ids[0],None,mp),strict=True):
                            c=results[arm]
                            c["sessions"]+=1
                            c["refused" if pred is None else "correct" if classes[h]==classes[pred] else "wrong"]+=1
                            c["queries"]+=int(price is not None)
                            c["observation_price"]+=price[2] if price else 0
                same(req,dict(width=n,task=task,scope=scope,classes=records,agree=agree,witness=witness,
                              single_resolvers=resolving,decisions=decisions),"target certificate, witness or policy")
                request_number+=1
    same(len(plan["requests"]),request_number,"request scope")
    same(logs,expected_logs,"session scope, disclosure or release")
    same(scores,results,"policy scores")
    same(plan["work"],checks,"planning work")
    return dict(source_rows=count,compatible=len(ids),requests=request_number,decisions=stats,
                verifier_pair_tests=verifier_pairs,independent_source_descriptions=4032,
                scores=scores,work=dict(checks))


def audit(folder):
    data=(folder/"plans.json").read_bytes()
    seal=(folder/"freeze.txt").read_text().strip()
    same(sha256(data).hexdigest(),seal,"changed frozen plans")
    plans=json.loads(data)
    report=json.loads((folder/"sessions.json").read_bytes())
    same(report["freeze"],seal,"sessions from a different freeze")
    for obj in (plans,report["scores"],report["logs"]):
        same(sorted(obj),["full","sparse"],"lane scope")
    return {tag:audit_lane(tag,plans[tag],report["logs"][tag],report["scores"][tag]) for tag in plans}
