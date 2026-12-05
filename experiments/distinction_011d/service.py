"""Execute only a sealed plan; label disagreement is an explicit refusal."""
from .wire import need


def serve(model,panels,request,permission,anchored,instrument):
    probes=model["probes"]
    live=list(range(len(model["worlds"])))
    anchor=instrument.anchor() if anchored else None
    operations=len(live)
    if anchored:
        live=[h for h in live if probes[0]["answers"][h]==anchor]
        operations+=len(model["worlds"])
    need(live,"inconsistent anchor")
    key="/".join((request,permission,"cold" if anchor is None else "anchor"+str(anchor)))
    node=panels[key]["tree"]
    path=[]
    labels=model["targets"][request]["labels"]
    while True:
        live_mask=sum(1<<i for i in live)
        need(node["live"]==format(live_mask,"x"),"posterior mismatch")
        remaining={labels[h] for h in live}
        operations+=2*len(live)+1
        if node["action"]!="observe":
            break
        need(len(remaining)>1,"unnecessary observation")
        q=node["query"]
        probe=probes[q]
        reply=instrument.observe(probe["stream"])
        path.append([q,reply,probe["price"]])
        operations+=len(live)
        live=[h for h in live if probe["answers"][h]==reply]
        need(live and str(reply) in node["branches"],"inconsistent instrument response")
        node=node["branches"][str(reply)]
    if node["action"]=="release":
        need(len(remaining)==1 and node["target_class"]==labels[live[0]] and
             node["representative"] in live,"unsupported release")
        value=model["targets"][request]["values"][labels[live[0]]]
        result={"status":"certified","value":value,"executable":model["worlds"][node["representative"]]}
    else:
        need(node["action"]=="refuse" and len(remaining)>1,"invalid refusal")
        a,b,pos,ya,yb=node["witness"]
        need(a in live and b in live and ya!=yb,"false witness membership")
        values=model["targets"][request]["values"]
        need([int(values[labels[h]],16)>>pos & 1 for h in (a,b)]==[ya,yb],"false witness bits")
        result={"status":"refused","reason":node["reason"],"witness":node["witness"]}
    operations+=len(live)+1
    return dict(anchor=anchor,path=path,live=format(live_mask,"x"),bridges=sorted({model["worlds"][h][1] for h in live}),
                outcome=result,work=operations)
