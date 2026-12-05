"""Inspect a frozen request or evaluate an individual address against the same version space."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from .investigator import AUTHORITIES, TASKS, classify, quotient
from ..distinction_011b.machine import fold
from .pilot import finish


def point(body,task,n,x):
    def s(width,raw):
        return fold(body,width,raw)
    if task=="brackets":
        for k in range(1,n+1):
            v=s(k,x%2**k)
            if 2*v<k:
                return 0
        return int(2*v==n)
    h=n//2
    left,right=s(h,x%2**h),s(h,x>>h)
    return int(left<=right if task=="relative" else max(left,right)<=n//4)


def inspect(plan,task,width,authority,word=None,reply=None):
    req=next((r for r in plan["requests"] if
              (r["task"],r["width"],r["scope"])==(task,width,"whole")),None)
    if req is None:
        raise ValueError("outside the lane's target domain")
    programs=dict(plan["programs"])
    if word is not None:
        if type(word) is not int or not 0<=word<2**width:
            raise ValueError("invalid raw address")
        vectors={h:bytes([point(body,task,width,word)]) for h,(body,_) in programs.items()}
        work=Counter()
        classes,_,witness=quotient(vectors,"zero",work)
        if witness:
            witness["word"]=word
        _,policies=classify(classes,plan["queries"],work)
        req=dict(classes=classes,witness=witness,decisions=policies)
    policy=req["decisions"][authority]
    result=dict(initial_status=policy["status"],compatible=len(programs),target_classes=len(req["classes"]),
                target=task,width=width,word=word,authority=authority,release=None)
    if req["witness"]:
        witness=req["witness"]
        result["counterexample"]=dict(**witness,programs=[programs[h] for h in witness["ids"]])
    release=policy.get("release")
    if policy["status"]=="RESOLVABLE":
        q=policy["query"]
        spec=plan["queries"][q]
        result["query"]=dict(id=q,**{k:spec[k] for k in ("kind","width","word","price")})
        if reply is not None:
            release=finish(req,plan["queries"],q,reply)
            result["conditioned_on_reply"]=reply
            result["remaining"]=len(next(ids for y,ids in spec["branches"] if y==reply))
    elif reply is not None:
        raise ValueError("no observation authorized for this decision")
    if "reason" in policy:
        result["reason"]=policy["reason"]
    if release is not None:
        c=next(c for c in req["classes"] if release in c["members"])
        result["release"]=dict(program_id=release,fold=programs[release][0],answer=c["answer"],
                               sha256=c["sha256"])
    result["status"]="CERTIFIED" if release is not None else policy["status"]
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("lane",choices=("full","sparse"))
    p.add_argument("task",choices=TASKS)
    p.add_argument("width",type=int)
    p.add_argument("authority",choices=AUTHORITIES)
    p.add_argument("--word",type=int)
    p.add_argument("--reply",type=int,help="actual permitted response, for conditional replay")
    a=p.parse_args()
    folder=Path(__file__).resolve().parent/"evidence"
    data=(folder/"plans.json").read_bytes()
    if sha256(data).hexdigest()!=(folder/"freeze.txt").read_text().strip():
        p.error("changed frozen plans")
    try:
        result=inspect(json.loads(data)[a.lane],a.task,a.width,a.authority,a.word,a.reply)
    except ValueError as e:
        p.error(str(e))
    print(json.dumps(result,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
