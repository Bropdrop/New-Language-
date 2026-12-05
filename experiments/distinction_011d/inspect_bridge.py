"""Inspect a contingent certificate or supply exact readings from the named interface."""
import argparse
import json
from .wire import HERE, need, read, stamp


def inspect(folder,request,access,depth,anchor,replies):
    need(stamp(folder)==read(folder,"freeze.json"),"freeze mismatch")
    m=read(folder,"model.json")
    plans=read(folder,f"plans{depth}.json")
    need(anchor is None or (type(anchor) is int and anchor in (0,1)),"unsupported anchor")
    state="cold" if anchor is None else f"anchor{anchor}"
    node=plans[f"{request}/{access}/{state}"]["tree"]
    live=[i for i in range(len(m["worlds"])) if anchor is None or m["probes"][0]["answers"][i]==anchor]
    spent=0
    for y in replies:
        need(node["action"]=="observe" and type(y) is int,"no further observation authorized")
        p=m["probes"][node["query"]]
        live=[h for h in live if p["answers"][h]==y]
        need(live and str(y) in node["branches"],"reading inconsistent with every remaining interpretation")
        node=node["branches"][str(y)]
        spent+=p["price"]
    need(node["live"]==format(sum(1<<h for h in live),"x"),"incomplete posterior")
    result=dict(action=node["action"],remaining_joint_interpretations=[m["worlds"][i] for i in live],
                extra_price_paid=spent,anchor_price_paid=0 if anchor is None else 6,
                remaining_guaranteed_cost=node["bound"])
    if node["action"]=="observe":
        p=m["probes"][node["query"]]
        result.update(fixture=p["stream"] or "source port on zero",posted_price=p["price"])
    elif node["action"]=="refuse":
        a,b,j,y,z=node["witness"]
        result.update(reason=node["reason"],counterexample=dict(interpretations=[m["worlds"][a],m["worlds"][b]],
                      address=j,answers=[y,z]))
    else:
        t=m["targets"][request]
        cs={t["labels"][h] for h in live}
        need(len(cs)==1,"unsupported transfer")
        result.update(target_bits_hex=t["values"][cs.pop()],representative=m["worlds"][node["representative"]])
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("request",choices=["bridge","dispatch","zero","order"])
    p.add_argument("--access",choices=["open","masked"],default="open")
    p.add_argument("--depth",choices=[1,3],type=int,default=3)
    p.add_argument("--anchor",type=int)
    p.add_argument("--replies",type=int,nargs="*",default=[])
    args=p.parse_args()
    try:
        result=inspect(HERE/"evidence",args.request,args.access,args.depth,args.anchor,args.replies)
    except ValueError as e:
        p.error(str(e))
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
