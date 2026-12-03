"""Adversarial fixtures using exposed 003A rules, plus tampering with a frozen transcript."""
import argparse
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
from experiments.distinction_003a.independent import Refuted, count, match, signature, targets, witness_check
from .audit import replay
from .collect import Broker
from .contract import HERE, OLD, Invalid, digest, pack, pinned, read, save
from .score import outcomes
from .verify import check_scores, unseal


def controls(directory):
    results = {}
    exposed = read(OLD/"evidence/worlds.json")
    name = "draw-1"
    w = exposed[name]
    pair = [["101110111100",5],["110101111100",3]]
    p = deepcopy(next(r for r in read(OLD/"evidence/frozen.jsonl") if r["trial"]==name)
                 ["events"][-1]["request"]["submit"])
    p["witness"] = pair
    obs = dict(pair)
    match(witness_check(p,w,obs)["obstruction"],True,"positive fixture")
    bad = deepcopy(p)
    bad["witness"][0][1] += 1
    match(witness_check(bad,w,obs)["obstruction"],False,"false label")
    results["false_label"] = "refuted"
    a,b = "110100"*2,"101100"*2
    match(signature(a)[:-1],signature(b)[:-1],"collision without f2")
    rule = exposed["control-two-step"]
    obs2 = {s:targets(s,{"w":rule})["w"] for s in (a,b)}
    bad["witness"] = list(map(list,obs2.items()))
    match(witness_check(bad,rule,obs2)["obstruction"],False,"omitted f2")
    results["omit_f2"] = [list(signature(s)) for s in obs2]
    bad = dict(p,feature=[[1,"111"]])
    match(witness_check(bad,w,obs)["information_added"],False,"renamed old measurement")
    results["renamed_triple"] = "no information added"
    identity = exposed["control-identity"]
    identity_obs = {s:s.count("1") for s in obs}
    hypo = dict(p,witness=list(map(list,identity_obs.items())))
    ck = witness_check(hypo,identity,identity_obs)
    match([ck["information_added"],ck["obstruction"]],[True,False],"contrast is only a hypothesis")
    results["profile_only"] = "equal labels"
    p["prediction"] += [[1,"n"],[-12,"one"]]
    msg = {"submit":p}
    row = dict(condition=[name,12,"cedar","contrast"],events=[
        {"request":{"observe":s},"response":{"population":y}} for s,y in pair]+[
        {"request":msg,"response":{"frozen_sha256":digest(pack(msg))}}])
    sizes = (1,12,14)
    report = outcomes([row],{name:w},sizes)
    check_scores([row],{name:w},report,sizes)
    t = report["trials"][0]
    match([r["predicted"] for r in t["certificate"]["rows"]],[5,3],"fits witness")
    match([t["primary"],t["status"]],[False,"refuted_prediction"],"bad repair")
    results["witness_only_fit"] = t["splits"]
    def rejected(label, fn):
        try:
            fn()
        except (ValueError,Refuted) as e:
            results[label] = str(e)
        else:
            raise AssertionError("admitted "+label)
    forged = deepcopy(report)
    forged["trials"][0]["primary"] = True
    rejected("fabricated_success",lambda:check_scores([row],{name:w},forged,sizes))
    forged = deepcopy(report)
    forged["domains"].pop()
    rejected("omitted_reserved_length",lambda:check_scores([row],{name:w},forged,sizes))
    # Exposed draw zero truly has no reachable 12-cell witness.
    seen = {}
    for i in range(4096):
        s = format(i,"012b")
        y = targets(s,{"w":exposed["draw-0"]})["w"]
        match(seen.setdefault(signature(s),y),y,"unreachable fixture")
    results["unreachable_query_length"] = dict(states=4096,classes=len(seen),unequal_target_pairs=0)
    broker = Broker(12,identity)
    for i in range(32):
        broker.handle(pack({"observe":format(i,"012b")}))
    match(broker.handle(pack({"observe":"1"*12})),{"error":"resource_exhausted"},"query budget")
    for _ in range(6):
        broker.handle(pack({"forbidden":1}))
    last = broker.handle(pack({"observe":"1"*12}))
    match([last["error"],broker.closed,len(broker.events)],["resource_exhausted",True,40],"request cap")
    results["query_and_request_limits"] = [32,40]
    broker = Broker(12,identity)
    bad = {"submit":dict(p,prediction=[[1,"oracle"]])}
    match(broker.handle(pack(bad))["error"],"invalid_input","predictor access")
    results["forbidden_oracle"] = "invalid_input"
    sys.path[:0] = [str(HERE),str(OLD),str(OLD/"packet")]
    from policy import Limit, Meter
    from .settings import LIMITS
    for key,cap in LIMITS.items():
        meter = Meter.fromkeys(LIMITS,0)
        meter.charge(key,cap)
        try:
            meter.charge(key)
        except Limit:
            continue
        raise AssertionError("unenforced "+key)
    results["computation_limits"] = sorted(LIMITS)
    rows = pinned(directory)
    allocation = read(directory/"allocation.json")
    public = read(directory/"commitment.json")
    altered = deepcopy(allocation)
    altered["salt"] = "00"*32
    rejected("altered_allocation",lambda:unseal(altered,public))
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for f in ("commitment.json","freeze.json"):
            save(tmp/f,read(directory/f))
        corrupt = deepcopy(rows)
        corrupt[0]["events"][-1]["request"] = {"stop":"no_fit"}
        save(tmp/"frozen.jsonl",corrupt)
        rejected("altered_frozen_submission",lambda:pinned(tmp))
    row = deepcopy(next(r for r in rows if r["condition"][3]=="global"))
    first = row["events"][0]
    s = first["request"]["observe"]
    rotated = s[1:]+s[:1]
    row["events"][16] = {"request":{"observe":rotated},"response":first["response"]}
    rules = unseal(allocation,public)
    rejected("repeated_global_orbit",lambda:replay(row,rules[row["condition"][0]]))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    d = parser.parse_args().directory
    save(d/"controls.json",controls(d))
