"""Verify every purchased reply, exact posterior and output against the certified public model."""
from .wire import need


def check(model,panels,entry,depth):
    actual,request,permission,anchored,receipt=entry
    probes=model["probes"]
    worlds=model["worlds"]
    ids=set(range(len(worlds)))
    work=len(ids)
    anchor=receipt["anchor"]
    if anchored:
        need(anchor==probes[0]["answers"][actual],"wrong anchor")
        ids={h for h in ids if probes[0]["answers"][h]==anchor}
        work+=len(worlds)
    else:
        need(anchor is None,"unbought anchor")
    key=f"{request}/{permission}/"+("cold" if anchor is None else f"anchor{anchor}")
    node=panels[key]["tree"]
    spent=0
    need(len(receipt["path"])<=depth,"too many observations")
    for q,y,price in receipt["path"]:
        need(node["action"]=="observe" and q==node["query"] and type(y) is int,"unplanned observation")
        probe=probes[q]
        need(permission=="open" or 3 not in probe["stream"],"forbidden fixture")
        need(y==probe["answers"][actual] and price==probe["price"],"false observation or price")
        spent+=price
        work+=len(ids)+1
        ids.intersection_update(h for h in list(ids) if probe["answers"][h]==y)
        need(ids and str(y) in node["branches"] and spent<=24,"inconsistent reply or budget")
        node=node["branches"][str(y)]
    encoded=format(sum(1<<h for h in ids),"x")
    need(actual in ids and encoded==receipt["live"]==node["live"],"dropped interpretation")
    bridges=sorted({worlds[h][1] for h in ids})
    need(bridges==receipt["bridges"],"false bridge identification")
    classes=model["targets"][request]
    distinct={classes["labels"][h] for h in ids}
    output=receipt["outcome"]
    work+=4*len(ids)+1
    if node["action"]=="release":
        need(len(distinct)==1 and output==dict(status="certified",value=classes["values"][distinct.pop()],
                        executable=worlds[node["representative"]]),"false certified target")
    else:
        need(node["action"]=="refuse" and len(distinct)>1 and
             output==dict(status="refused",witness=node["witness"],reason=node["reason"]),"false refusal")
    return work
